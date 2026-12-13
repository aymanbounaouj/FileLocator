<img src="filelocator/icon.png" width="56" height="56" align="left" alt="">

# Kezunor 0.4

**Release Candidate 1** · Private. Precise. Local.

Search inside PDFs, Word documents, spreadsheets and notes. Kezunor shows the original match in context, with a page, cell, paragraph or line you can navigate to.

[![Protected main CI](https://github.com/aymanbounaouj/Kezunor/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/aymanbounaouj/Kezunor/actions/workflows/ci.yml) · [Published FileLocator RC2](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.3.0-rc.2) · [MIT license](LICENSE)

![Kezunor highlighting the search phrase in synthetic release notes](docs/images/kezunor-search.png)

[Watch the 10-second desktop demo](docs/images/kezunor-demo.mp4) · [Transcript](docs/DEMO.md) · [French dark theme](docs/images/kezunor-dark-fr.png) · [Arabic RTL](docs/images/kezunor-arabic.png)

## Download

Find the Windows installer, portable ZIP, Linux and macOS packages, Python distributions, SHA-256 manifest and SBOMs on the [official releases page](https://github.com/aymanbounaouj/Kezunor/releases). FileLocator users need a manual first upgrade. The following links are the historical FileLocator 0.3 RC2 downloads.

| Platform | Download |
| --- | --- |
| Windows x64 | [Installer](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-windows-x86_64-setup.exe) · [Portable ZIP](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-windows-x86_64.zip) |
| Linux x64 | [Ubuntu-compatible package](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-linux-x86_64.tar.gz) |
| macOS Apple silicon | [ARM64 package](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-macos-arm64.tar.gz) |

[SHA-256 manifest](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/SHA256SUMS.txt) · [Installation](docs/INSTALLATION.md) · [Migration and rollback](docs/MIGRATION.md) · [Verify a build](docs/RELEASE_VERIFICATION.md)

## Search on your device

- Search exact, normalized, Arabic-aware, fuzzy or bounded regex queries. Optional OCR reads images and scanned PDFs using locally installed tools.
- Inspect the highlighted original text and narrow results by file type or path. Export only the fields you choose.
- Search and preview work offline. Caching is opt-in. The Qt updater can check on request and offers optional scheduled notifications with Stable and Preview channels.

[English](docs/USER_GUIDE.md#english) · [Français](docs/USER_GUIDE.md#fran%C3%A7ais) · [العربية](docs/USER_GUIDE.md#العربية) · [Privacy](PRIVACY.md) · [Security](SECURITY.md)

## Run from source

Use CPython 3.10 or newer. Optional image OCR requires Python 3.11 or newer, and the Tk fallback requires Tk.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.lock
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -c requirements-dev.lock -e ".[qt,ocr,drag]"
.\.venv\Scripts\python.exe -m kezunor
~~~

Use `.venv/bin/python` on Linux and macOS. Use `python -m kezunor --tk` for the Tk desktop. After installation, `kezunor ./documents "project notes" --mode flexible --type pdf` runs the CLI. The existing `filelocator` commands remain aliases.

[Architecture](docs/ARCHITECTURE.md) · [Updates](docs/UPDATE_SYSTEM.md) · [OCR setup](docs/OCR.md) · [Changelog](CHANGELOG.md) · [Roadmap](docs/ROADMAP.md) · [Website source](website/README.md) · [Contributing](CONTRIBUTING.md) · [Support](SUPPORT.md)

Designed & developed by Ayman Bounaouj. [Developer profile](https://github.com/aymanbounaouj) · [Third-party notices](THIRD_PARTY_NOTICES.md)
