# ttvpng

A lightweight desktop GUI tool for preparing Twitch subscriber badges, channel point reward badges, and static, animated, or video emotes with aspect-ratio preservation, transparency support, and file-size optimization.

## Features

- **Twitch-Ready Modes**
  - **Paid Sub Badges:** exports `72×72`, `36×36`, and `18×18` PNGs (up to `25 KB` each).
  - **Channel Point Reward Badges:** exports `112×112`, `56×56`, and `28×28` PNGs (up to `25 KB` each).
  - **Emotes:** exports `512×512` assets (up to `1 MB`) from static images, animated GIFs, or trimmed video clips with a live preview window.
- **Quality & Weight Control:** fits artwork without stretching, preserves transparency, uses `FastOctree` quantization and `FFmpeg` (`Lanczos` scaling), and automatically compresses files to stay within size limits when possible.
- **Convenient UI:** supports drag-and-drop and click-to-select file picking, quick output folder opening, dark and light themes, and six interface languages (`RU`, `EN`, `DE`, `ES`, `IT`, `中文`).
- **Cross-Platform Codebase:** written in Python with `Tkinter` / `Pillow`, supporting Windows, macOS, and Linux.

## Usage

### Windows (Standalone Executable)
1. Download `ttvpng.exe` (for example, from the repository **Releases** section).
2. Run `ttvpng.exe` — no Python installation required.
3. Choose a mode, drop or select a file, and find the generated assets inside the `output` folder created next to the executable.

### Running from Source (Windows, macOS, Linux)
1. Install dependencies:
   ```bash
   pip install pillow tkinterdnd2 imageio-ffmpeg

## Author & Support

* **Author:** Ilya "Sensbox" Kovalev
* **Contact:** [ilyakovalev94@gmail.com](mailto:ilyakovalev94@gmail.com)
* **Support the project:** [DonationAlerts](https://www.donationalerts.com/r/sensbox)
