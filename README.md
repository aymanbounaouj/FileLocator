<img src="filelocator/icon.png" width="58" height="58" align="left" alt="">

# FileLocator

**0.3 Release Candidate 2**

**Private. Precise. Local.**

Find a passage in a PDF, a cell in a spreadsheet, or a line in a folder of notes. FileLocator shows where each match came from and highlights it in the extracted source.

[![Protected main tests](https://github.com/aymanbounaouj/FileLocator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/aymanbounaouj/FileLocator/actions/workflows/ci.yml)
[![Published FileLocator release v0.3.0-rc.2](https://img.shields.io/badge/published%20release-v0.3.0--rc.2-2d6e49)](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.3.0-rc.2)
[![MIT license](https://img.shields.io/badge/license-MIT-2d6e49)](LICENSE)

## Download for Windows

**[Windows x64 installer](https://github.com/aymanbounaouj/FileLocator/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-windows-x86_64-setup.exe)** · [Portable ZIP](https://github.com/aymanbounaouj/FileLocator/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-windows-x86_64.zip)

These downloads are the published **FileLocator 0.3 Release Candidate 2**. The migration candidate is suspended for registry review. Windows binaries are unsigned and may show a SmartScreen warning. [Verify the SHA-256 checksums](docs/RELEASE_VERIFICATION.md)

[Linux x64](https://github.com/aymanbounaouj/FileLocator/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-linux-x86_64.tar.gz) · [macOS Apple silicon](https://github.com/aymanbounaouj/FileLocator/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-macos-arm64.tar.gz) · [Python packages and checksums](docs/DOWNLOAD.md) · [Install and upgrade](docs/INSTALLATION.md) · [Migration and rollback](docs/MIGRATION.md)

## See the match in context

![FileLocator highlights a phrase in a synthetic document.](docs/images/filelocator-search.png)

Archived candidate media · [Watch the desktop demo](docs/images/dossavio-demo.mp4) · [Read the transcript](docs/DEMO.md) · [French dark theme](docs/images/dossavio-dark-fr.png) · [Arabic right-to-left screenshot](docs/images/dossavio-arabic.png)

- Search PDF, Word, Excel and text files using exact, normalized, flexible Arabic-aware, fuzzy or bounded regex matching.
- Preview the surrounding passage and jump between hits by PDF page, Word paragraph or table cell, spreadsheet cell, or text line and column.
- Use optional on-device OCR for images and scans. [OCR setup](docs/OCR.md)
- Filter results locally and choose which fields to export. Search leaves source documents unchanged. [Supported formats and controls](docs/USER_GUIDE.md#english)

## Run the archived migration candidate locally

Install CPython with Tk for Windows desktop support.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.lock
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -c requirements-dev.lock -e ".[qt,ocr,drag]"
.\.venv\Scripts\python.exe -m dossavio
~~~

Use `.venv/bin/python` on Linux and macOS. The `qt` extra gives the desktop native Arabic and bidirectional layout. Use `python -m dossavio --tk` for the Tk fallback. [Platform requirements](docs/INSTALLATION.md) · [Qt distribution and notices](docs/QT_DISTRIBUTION.md)

~~~text
dossavio ./documents "project notes" --mode flexible --type pdf
~~~

Run `dossavio --help` for filters and export options. Existing `filelocator` commands remain compatible. About and `dossavio --version` show the technical build.

## Your documents stay local

Search, preview and OCR run on your device. Extraction caching is opt-in and can be cleared from Settings. Exports may contain text or paths, depending on the fields you choose. The draft update checker reads public GitHub metadata on demand or when automatic checks are enabled. Automatic checks start off, scheduled checks pause in private sessions, and the release page opens in your browser when you select **Open release on GitHub**. [Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Update design](docs/UPDATE_SYSTEM.md)

## Project and support

[English](docs/USER_GUIDE.md#english) · [Français](docs/USER_GUIDE.md#fran%C3%A7ais) · [العربية](docs/USER_GUIDE.md#العربية)

[Architecture](docs/ARCHITECTURE.md) · [Changelog](CHANGELOG.md) · [Roadmap](docs/ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Support](SUPPORT.md)

Designed & developed by Ayman Bounaouj. FileLocator contributors and third-party authors retain their credits. [Author profile](https://github.com/aymanbounaouj) · [Third-party notices](THIRD_PARTY_NOTICES.md)
