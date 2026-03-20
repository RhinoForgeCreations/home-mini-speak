#!/usr/bin/env python3
"""
home-mini-speak — Cast text-to-speech to any Google Cast device on your network.
"""

import argparse
import os
import sys
import socket
import tempfile
import threading
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler

try:
    import pychromecast
except ImportError:
    print("[ERROR] pychromecast not installed. Run: pip install -r requirements.txt")
    sys.exit(1)

try:
    from gtts import gTTS
except ImportError:
    print("[ERROR] gtts not installed. Run: pip install -r requirements.txt")
    sys.exit(1)


BANNER = """
╔═══════════════════════════════════════════╗
║         HOME MINI SPEAK  🔊               ║
║   Cast text-to-speech to Google Home      ║
╚═══════════════════════════════════════════╝
"""


# ─── Networking ───────────────────────────────────────────────────────────────

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()


def find_free_port():
    s = socket.socket()
    s.bind(("", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def serve_file(filepath):
    """Serve a single file over HTTP. Returns (server, url)."""
    directory = os.path.dirname(os.path.abspath(filepath))
    filename = os.path.basename(filepath)
    port = find_free_port()
    local_ip = get_local_ip()

    class SilentHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=directory, **kwargs)
        def log_message(self, *args):
            pass

    server = HTTPServer(("", port), SilentHandler)
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()

    return server, f"http://{local_ip}:{port}/{filename}"


# ─── Device Discovery ──────────────────────────────────────────────────────────

def discover_devices(timeout=8):
    print(f"  Scanning for Cast devices on your network...")
    chromecasts, browser = pychromecast.get_chromecasts(timeout=timeout)
    # Keep browser alive — stopping it breaks active device connections
    return sorted(chromecasts, key=lambda d: d.name), browser


def select_device(devices, device_name=None):
    if not devices:
        print("\n  [!] No Cast devices found.")
        print("      Make sure you're on the same WiFi as your Google Home device.")
        return None

    # Match by name if provided
    if device_name:
        matches = [d for d in devices if device_name.lower() in d.name.lower()]
        if matches:
            return matches[0]
        print(f"\n  [!] Device '{device_name}' not found. Available devices:\n")
        for d in devices:
            print(f"      • {d.name}")
        return None

    # Auto-select if only one device
    if len(devices) == 1:
        print(f"  Found: {devices[0].name}")
        return devices[0]

    # Let user choose
    print(f"\n  Found {len(devices)} device(s):\n")
    for i, d in enumerate(devices, 1):
        print(f"    [{i}] {d.name}  —  {d.host}")

    print()
    while True:
        try:
            choice = input("  Select device [1]: ").strip() or "1"
            idx = int(choice) - 1
            if 0 <= idx < len(devices):
                return devices[idx]
            print("  Invalid choice. Try again.")
        except (ValueError, KeyboardInterrupt):
            return None


# ─── TTS + Cast ───────────────────────────────────────────────────────────────

def speak(text, device, lang="en"):
    """Generate TTS audio and cast it to the device."""
    tmp_path = None
    server = None
    try:
        # Generate TTS mp3
        tts = gTTS(text=text, lang=lang)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp_path = f.name
        tts.save(tmp_path)

        # Serve and cast
        server, url = serve_file(tmp_path)
        device.wait(timeout=10)
        mc = device.media_controller
        mc.play_media(url, "audio/mp3")
        mc.block_until_active(timeout=10)

        # Wait for playback (estimate based on text length + network delay)
        wait_time = max(2.5, len(text) * 0.07)
        time.sleep(wait_time)

    except Exception as e:
        print(f"\n  [!] Error: {e}")
    finally:
        if server:
            server.shutdown()
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


# ─── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="speak",
        description="Cast text-to-speech to any Google Home or Chromecast device.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  python speak.py                            interactive mode, auto-discover device
  python speak.py "Hello world"              speak once and exit
  python speak.py -d "Bedroom speaker"       target a specific device
  python speak.py --list                     list all Cast devices on the network
  python speak.py --lang fr "Bonjour"        use a different language
  python speak.py --timeout 15               increase discovery timeout
        """,
    )
    parser.add_argument(
        "text", nargs="?", help="Text to speak (optional — omit for interactive mode)"
    )
    parser.add_argument(
        "-d", "--device", metavar="NAME",
        help="Target device name (partial match, case-insensitive)"
    )
    parser.add_argument(
        "--lang", default="en", metavar="CODE",
        help="TTS language code, e.g. en, fr, es, de (default: en)"
    )
    parser.add_argument(
        "--list", action="store_true",
        help="List all discovered Cast devices and exit"
    )
    parser.add_argument(
        "--timeout", type=int, default=8, metavar="SECS",
        help="Device discovery timeout in seconds (default: 8)"
    )

    args = parser.parse_args()
    print(BANNER)

    # List mode
    if args.list:
        devices, browser = discover_devices(timeout=args.timeout)
        if devices:
            print(f"\n  Found {len(devices)} device(s):\n")
            for d in devices:
                print(f"    • {d.name:<30} {d.cast_info.host}")
        else:
            print("\n  No Cast devices found on the network.")
        pychromecast.discovery.stop_discovery(browser)
        print()
        return

    # Discover and connect
    devices, browser = discover_devices(timeout=args.timeout)
    device = select_device(devices, args.device)
    if not device:
        pychromecast.discovery.stop_discovery(browser)
        sys.exit(1)

    print(f"\n  Connected to: {device.name}\n")

    try:
        # One-shot mode
        if args.text:
            print(f"  Speaking: \"{args.text}\"")
            speak(args.text, device, args.lang)
            print("  ✓ Done.\n")
            return

        # Interactive mode
        print("  Type anything and press Enter to speak it.")
        print("  Press Ctrl+C or type 'quit' to exit.\n")
        print("─" * 45)

        while True:
            try:
                text = input("\n  > ").strip()
                if not text:
                    continue
                if text.lower() in ("quit", "exit", "q"):
                    break
                speak(text, device, args.lang)
                print(f"  ✓ Spoken on {device.name}")
            except KeyboardInterrupt:
                break

        print("\n  Goodbye.\n")
    finally:
        pychromecast.discovery.stop_discovery(browser)


if __name__ == "__main__":
    main()
