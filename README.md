<p align="center">
  <img src="./images/pptx_compressor_ad.jpg" alt="PPTX Compressor" width="100%">
</p>

<h1 align="center">PPTX Compressor</h1>

<p align="center">
  <strong>Shrink your PowerPoint files — without losing quality.</strong>
</p>

<p align="center">
  <a href="https://github.com/SnoopyCodeX/pptx-compressor/releases/latest">
    <img src="https://img.shields.io/github/v/release/SnoopyCodeX/pptx-compressor?style=for-the-badge&color=2563eb&label=Download" alt="Latest Release">
  </a>
  <img src="https://img.shields.io/github/downloads/SnoopyCodeX/pptx-compressor/total?style=for-the-badge&color=10b981&label=Downloads" alt="Total Downloads">
  <img src="https://img.shields.io/badge/platform-Windows%2010%2B-0ea5e9?style=for-the-badge" alt="Platform">
  <img src="https://img.shields.io/github/license/SnoopyCodeX/pptx-compressor?style=for-the-badge&color=f59e0b" alt="License">
</p>

---

## ✨ What is PPTX Compressor?

**PPTX Compressor** is a free, lightweight Windows desktop app that dramatically reduces the file size of PowerPoint (`.pptx`) presentations by intelligently compressing embedded images, videos, and audio — all while preserving your slide layouts, animations, and formatting.

Perfect for students, teachers, professionals, and anyone who needs to share large presentations via email, LMS platforms, or cloud storage with strict file size limits.

## 🚀 Key Features

| Feature | Description |
|---|---|
| 🖼️ **Smart Image Compression** | Compresses PNG, JPEG, WebP, GIF, TIFF, BMP, and SVG images using multi-pass optimization (Pillow + optipng + pngquant + advpng + jpegtran + cwebp + gifsicle + svgo) |
| 🎬 **Video & Audio Compression** | Re-encodes embedded videos (H.264) and audio (AAC) via FFmpeg with configurable quality presets |
| 📊 **Three Quality Presets** | Choose between *Highest Compression*, *Medium*, or *Low* depending on your size vs. quality trade-off |
| 🎨 **Modern UI** | Clean, polished interface with light and dark themes, smooth page transitions, and native Windows 11 Mica backdrop |
| 📂 **Batch Processing** | Drag & drop multiple `.pptx` files and compress them all in one go with a real-time file queue |
| 🔄 **Auto-Update** | Built-in update checker with resumable parallel downloads — always stay on the latest version |
| 📝 **Real-time Logs** | Live compression log showing per-file progress, size reduction stats, and detailed output |
| ⚡ **Lightweight Installer** | Small installer that downloads compression tools on first launch — no bloated setup |

## 💻 System Requirements

- **OS:** Windows 10 or later (64-bit)
- **RAM:** 4 GB minimum (8 GB recommended for large files)
- **Disk Space:** ~150 MB free space (for app and required compression tools)
- **Internet:** Required on first launch to download compression tools

## 📥 Download & Install

1. Go to the [**Releases**](https://github.com/SnoopyCodeX/pptx-compressor/releases/latest) page or to the official PPTX Compressor's [**website**](https://pptx-compressor.vercel.app).
2. Download `pptx-compressor-setup-x.x.x.exe` (or click "Download" on the official website)
3. Run the installer and follow the prompts
4. Launch **PPTX Compressor** and start compressing!

> **Note:** On first launch, the app will download the required compression tools (~114 MB). An internet connection is needed for this one-time setup.

---

<br>

# 🛠️ For Developers

Everything below is for contributors and developers who want to build, modify, or contribute to the project.

## Prerequisites

- **Windows 10** or later
- **Python 3.12** (recommended)
- **Git** with [Git LFS](https://git-lfs.github.com/) enabled (the `pptx_compressor.dll` is tracked via LFS)
- **Inno Setup 6** (only needed to build the installer)

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/SnoopyCodeX/pptx-compressor.git
cd pptx-compressor
```

### 2. Set up the virtual environment

```bash
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Run in development mode

```bash
python main.py
```

> **Note:** In dev mode, the app looks for `pptx_compressor.dll` in the `shared/` folder. Make sure Git LFS has pulled the file (`git lfs pull`).

## Building

### Build the frozen app (cx_Freeze)

This compiles the Python app into a standalone Windows executable and writes output to `cx_freeze_build/`:

```bash
python cx_freeze_setup.py build
```

### Build the installer (Inno Setup)

Make sure `iscc.exe` is available in your PATH (Inno Setup adds it during installation), then:

```bash
iscc installer.iss
```

The installer is output as `pptx-compressor-setup.exe` in the `Output/` directory.

## Project Structure

```
pptx-compressor/
├── main.py                    # Application entry point
├── cx_freeze_setup.py         # cx_Freeze build configuration
├── installer.iss              # Inno Setup installer script
├── requirements.txt           # Python dependencies
│
├── src/
│   ├── constants/             # App constants, CSS themes
│   ├── controllers/           # Page controllers (home, settings)
│   ├── managers/              # Core managers
│   │   ├── compression_manager.py   # Compression queue orchestrator
│   │   ├── dll_manager.py           # First-launch DLL downloader
│   │   ├── log_manager.py           # Rotating file logger
│   │   ├── settings_manager.py      # JSON settings persistence
│   │   ├── tool_manager.py          # DLL resource extractor
│   │   └── update_manager.py        # Auto-update via GitHub Releases
│   ├── services/
│   │   └── compressor_service.py    # Image/video/audio compression logic
│   ├── ui/
│   │   ├── components/              # Reusable UI widgets
│   │   ├── pages/                   # App pages (home, settings, about)
│   │   └── gui.py                   # Main window
│   ├── utils/
│   │   └── adaptive_downloader.py   # Parallel resumable downloader
│   └── workers/
│       └── compression_worker.py    # Background compression thread
│
├── assets/                    # Icons and UI assets
├── shared/                    # pptx_compressor.dll (Git LFS)
├── scripts/                   # Helper scripts
│   └── bump_version.py        # Version bumping utility
│
└── .github/workflows/
    └── build-release.yml      # CI/CD: build + release pipeline
```

## Versioning

The version is stored in **two places** and they must match:

- `src/constants/__init__.py` → `APP_VERSION = "x.y.z"`
- `installer.iss` → `AppVersion=x.y.z`

Use the helper script to bump both files at once:

```bash
# Bump patch (1.0.0 → 1.0.1)
python scripts/bump_version.py patch

# Bump minor (1.0.0 → 1.1.0)
python scripts/bump_version.py minor

# Bump major (1.0.0 → 2.0.0)
python scripts/bump_version.py major

# Set specific version
python scripts/bump_version.py 2.0.0
```

## CI/CD

**Workflow:** `.github/workflows/build-release.yml`

On **push to `main`**, the pipeline:
1. Detects if the version was bumped
2. Builds the app with cx_Freeze
3. Builds the Inno Setup installer
4. Creates a GitHub Release with:
   - `pptx-compressor-setup-x.x.x.exe` — the installer
   - `pptx-compressor-portable-x.x.x.zip` — portable build
   - `pptx_compressor.dll` — compression tools (downloaded on first launch)

Releases are only created when the version changes (or via manual `workflow_dispatch`).

## Contributing

Contributions are welcome! Here's how to help:

- **Bug reports:** Include your Windows version, steps to reproduce, and details about the `.pptx` file (size, media types) when possible.
- **Pull requests:**
  - Keep changes focused and well-described
  - Prefer small PRs with clear descriptions and test notes
  - If you change release behavior, also update the CI workflow

---

## 📄 Terms of Use

By using PPTX Compressor, you agree to the [Terms and Conditions](./TERMS.md).

## 🔒 Privacy Policy

PPTX Compressor does not collect any personal data. Read the full [Privacy Policy](./PRIVACY.md).

## 📜 License

This project is licensed under the **MIT License** — see the [LICENSE](./LICENSE) file for details.

Copyright © 2025 SnoopyCodeX
