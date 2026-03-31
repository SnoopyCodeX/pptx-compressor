# PPTX Compressor

**PPTX Compressor** is a Windows desktop app that helps reduce the size of PowerPoint (`.pptx`) files by compressing embedded images/media—without changing your slide layout.

- **Platform**: Windows 10+  
- **UI**: PyQt5  
- **Packaging**: cx_Freeze (app build) + Inno Setup 6 (installer)  

---

## Highlights

- **Modern Windows UI** with light/dark theme support
- **Simple workflow**: open a presentation, compress, save
- **Installer-based distribution** via Inno Setup

---

## Download

Releases are published automatically by GitHub Actions. See the project’s **Releases** page and download the latest `pptx-compressor-setup*.exe`.

---

## Build (local)

### Requirements

- **Windows 10+**
- **Python 3.11** (recommended)
- **Inno Setup 6** (only needed to build the installer)

### Setup

```bash
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Run (dev)

```bash
python main.py
```

### Build the frozen app (cx_Freeze)

This writes the build output to `cx_freeze_build/`.

```bash
python cx_freeze_setup.py build
```

### Build the installer (Inno Setup)

Make sure `iscc.exe` is available in your PATH (Inno Setup install provides it), then:

```bash
iscc installer.iss
```

The installer is named from `installer.iss` `OutputBaseFilename` (currently `pptx-compressor-setup*.exe`).

---

## Versioning + releases

This repo stores the version in **two** places and they must match:

- `src/constants/__init__.py` → `APP_VERSION = "x.y.z"`
- `installer.iss` → `AppVersion=x.y.z`

### Bump version (recommended)

Use the helper script to update both files together:

```bash
python scripts/bump_version.py patch
```

Other options:

```bash
python scripts/bump_version.py minor
python scripts/bump_version.py major
python scripts/bump_version.py 1.2.3
```

### GitHub Actions behavior

Workflow: `.github/workflows/build-release.yml`

- On **push to `main`**:
  - **First push**: builds + publishes a release (pipeline validation)
  - **Later pushes**: builds + publishes a release **only when the version changes**

Each release uploads:

- the Inno Setup installer: `pptx-compressor-setup*.exe`
- the cx_Freeze output as a zip: `cx_freeze_build.zip`

---

## Project structure

- `main.py`: application entry point
- `src/`: app source (UI, managers, utils)
- `assets/`: icons and UI assets (bundled into builds)
- `cx_freeze_setup.py`: cx_Freeze build configuration
- `installer.iss`: Inno Setup installer script
- `scripts/bump_version.py`: helper to bump version consistently

---

## Contributing

Contributions are welcome.

- **Bug reports**: include Windows version, steps to reproduce, and the `.pptx` characteristics (size, media types) when possible.
- **PRs**:
  - Keep changes focused and readable
  - Prefer small PRs with a clear description and test notes
  - If you change release behavior, also update `.github/workflows/build-release.yml`

---

## License

License information (if/when added) will live in `LICENSE`.

