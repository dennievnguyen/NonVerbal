# SilenceCut

A DaVinci Resolve Edit page plugin that detects and ripple-deletes silence regions from your timeline audio.

---

## Requirements

- DaVinci Resolve 18+ (free or Studio)
- Python 3.10+ (bundled with Resolve — no separate install needed)
- FFmpeg installed and available on your system PATH

### Installing FFmpeg

**macOS (Homebrew)**
```bash
brew install ffmpeg
```

**Windows (winget)**
```bash
winget install ffmpeg
```

**Linux (apt)**
```bash
sudo apt install ffmpeg
```

Verify it works:
```bash
ffmpeg -version
```

---

## Installation

1. Copy the `NonVerbal/` folder to your Resolve scripts directory:

   **macOS**
   ```
   /Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Edit/
   ```

   **Windows**
   ```
   C:\ProgramData\Blackmagic Design\DaVinci Resolve\Fusion\Scripts\Edit\
   ```

   **Linux**
   ```
   /opt/resolve/Fusion/Scripts/Edit/
   ```

2. Launch DaVinci Resolve.

3. Open the **Edit** page.

4. Go to **Workspace → Scripts → SilenceCut**.

---

## Usage

1. Open a project and activate a timeline on the Edit page.
2. Launch the plugin via **Workspace → Scripts → NonVerbal**.
3. Adjust the controls:
   - **Silence threshold** — audio below this dB level is considered silence (default: −40 dB)
   - **Minimum silence duration** — gaps shorter than this are ignored (default: 0.5s)
   - **Padding** — frames left intact on either side of each cut (default: 3 frames each)
   - **Preview before applying** — shows detected regions before any edits are made
4. Click **Analyze**.
5. Review the detected regions in the preview list.
6. Click **Apply** to perform the ripple deletes, or **Cancel** to discard.

---

## Project Structure

```
NonVerbal/
├── NonVerbal.py           # Entry point
├── ui/
│   └── panel.py            # PyQt5 panel
├── core/
│   ├── audio_export.py     # Resolve API → WAV export
│   ├── silence_detect.py   # FFmpeg silencedetect parser
│   └── timeline_edit.py    # Ripple delete logic
└── README.md
```

---

## Known Limitations (v1)

- Analyzes mixed-down audio only (all tracks combined)
- Edit page only
- Single active timeline — no batch processing

---

## License

MIT
