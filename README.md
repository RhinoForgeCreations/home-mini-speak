# home-mini-speak 🔊

Cast text-to-speech to any **Google Home**, **Nest Mini**, or **Chromecast** device on your local network — directly from your terminal.

Type anything, press Enter, and hear it spoken through your speaker.

---

## Features

- **Auto-discovers** all Google Cast devices on your network — no IP address needed
- **Interactive mode** — type and speak in a live session
- **One-shot mode** — pipe or script a single line of text
- **Multi-language** — supports any language via Google TTS (English, French, Spanish, etc.)
- **Multi-device** — choose from any Cast device on your network
- Works on **macOS**, **Linux**, and **Windows**

---

## Requirements

- Python 3.7+
- A Google Home, Nest Mini, or Chromecast on the same WiFi network
- Internet connection (for Google TTS audio generation)

---

## Installation

**1. Clone the repository**
```bash
git clone https://github.com/RhinoForgeCreations/home-mini-speak.git
cd home-mini-speak
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

That's it. No API keys. No accounts. No configuration files.

---

## Usage

### Interactive mode
Run the script and type anything to speak it through your Google Home:
```bash
python speak.py
```

```
╔═══════════════════════════════════════════╗
║         HOME MINI SPEAK  🔊               ║
║   Cast text-to-speech to Google Home      ║
╚═══════════════════════════════════════════╝

  Scanning for Cast devices on your network...
  Found: Bedroom speaker

  Connected to: Bedroom speaker

  Type anything and press Enter to speak it.
  Press Ctrl+C or type 'quit' to exit.

─────────────────────────────────────────────

  > Hello from my terminal!
  ✓ Spoken on Bedroom speaker

  > quit
```

---

### One-shot mode
Speak a single line and exit — great for scripts and automations:
```bash
python speak.py "Your laundry is done."
```

---

### Target a specific device
If you have multiple Cast devices, specify one by name (partial match):
```bash
python speak.py -d "Living Room"
python speak.py -d "kitchen"
```

---

### List all devices on your network
```bash
python speak.py --list
```
```
  Found 2 device(s):

    • Bedroom speaker              192.168.1.104
    • Living Room TV               192.168.1.112
```

---

### Change language
Use any [BCP-47 language code](https://cloud.google.com/speech-to-text/docs/languages):
```bash
python speak.py --lang fr "Bonjour le monde"
python speak.py --lang es "Hola mundo"
python speak.py --lang de "Guten Morgen"
```

---

## Full Options

```
usage: speak [-h] [-d NAME] [--lang CODE] [--list] [--timeout SECS] [text]

positional arguments:
  text                  Text to speak (omit for interactive mode)

options:
  -d, --device NAME     Target device name (partial match, case-insensitive)
  --lang CODE           TTS language code, e.g. en, fr, es, de (default: en)
  --list                List all discovered Cast devices and exit
  --timeout SECS        Device discovery timeout in seconds (default: 8)
  -h, --help            Show this help message and exit
```

---

## Troubleshooting

**No devices found**
- Make sure your computer and Google Home are on the **same WiFi network**
- Try increasing the scan timeout: `python speak.py --timeout 15`
- Check that your firewall isn't blocking mDNS (port 5353)

**Audio plays but cuts off early**
- This is a timing issue on long strings — the script estimates playback duration
- For very long text, consider breaking it into sentences

**`pip install` fails**
- Make sure you have Python 3.7 or later: `python3 --version`
- Try `pip3 install -r requirements.txt` on macOS/Linux

---

## How It Works

1. Uses `pychromecast` to discover Cast devices via mDNS on your local network
2. Sends your text to Google's TTS API via `gTTS` to generate an MP3
3. Spins up a temporary local HTTP server to serve the audio file
4. Instructs the Cast device to play the audio URL
5. Cleans up once playback is complete

---

## License

MIT License — free to use, modify, and distribute.

---

*Built with [pychromecast](https://github.com/home-assistant-libs/pychromecast) and [gTTS](https://github.com/pndurette/gTTS)*
