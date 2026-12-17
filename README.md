<img src="filelocator/icon.png" alt="" width="64" align="right">

# Kezunor

**Private. Precise. Local.**

Search inside PDFs, Word documents, spreadsheets and text files on your device. See each match in its original context and jump to its page, paragraph, cell or line.

[Get Kezunor free from Microsoft Store](https://apps.microsoft.com/detail/9NXFVBZXWBR2) · [All downloads](docs/DOWNLOAD.md) · [Official website](https://aymanbounaouj.github.io/Kezunor/) · [Preview release notes](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.4.0-rc.2)

[![Tests on protected main](https://github.com/aymanbounaouj/Kezunor/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/aymanbounaouj/Kezunor/actions/workflows/ci.yml) · [MIT license](LICENSE)

![Kezunor highlighting “cobalt target” in synthetic demo notes](docs/images/kezunor-search.png)

[10-second desktop demo](docs/images/kezunor-demo.mp4) · [Transcript](docs/DEMO.md) · [French dark theme](docs/images/kezunor-dark-fr.png) · [Arabic RTL](docs/images/kezunor-arabic.png)

## Find the passage you need

- Search PDFs, Word files, spreadsheets and text. Use exact, flexible, Arabic-aware, fuzzy or bounded regular-expression matching.
- Read the highlighted original text. Filter results by type or path and choose which fields to export.
- Use optional on-device OCR for images and scanned PDFs with supported local OCR tools.
- Switch among English, French and Arabic. Arabic uses right-to-left layout. Light and dark themes are available.

## Install or upgrade

| Platform | Preview download |
| --- | --- |
| Windows x64 | [Microsoft Store (recommended)](https://apps.microsoft.com/detail/9NXFVBZXWBR2) · [Installer](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.4.0-rc.2/Kezunor-0.4.0rc2-windows-x86_64-setup.exe) · [Portable ZIP](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.4.0-rc.2/Kezunor-0.4.0rc2-windows-x86_64.zip) |
| Linux x64 | [Ubuntu-compatible archive](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.4.0-rc.2/Kezunor-0.4.0rc2-linux-x86_64.tar.gz) |
| macOS Apple silicon | [ARM64 archive](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.4.0-rc.2/Kezunor-0.4.0rc2-macos-arm64.tar.gz) |
| Python | [Wheel, source distribution and requirements](docs/DOWNLOAD.md) |

Microsoft Store manages installation and updates for its Windows edition. The standalone GitHub installer and portable ZIP contain unsigned executables and may trigger reputation warnings. The portable ZIP runs from a separate folder. Upgrading FileLocator in place requires a manual first upgrade with the GitHub installer. Kezunor 0.4 RC2 is a prerelease in both channels. [Store packaging and migration](docs/MSIX.md)

[Installation](docs/INSTALLATION.md) · [Migration and rollback](docs/MIGRATION.md) · [SHA-256 and build provenance](docs/RELEASE_VERIFICATION.md) · [Signing and Windows warnings](docs/CODE_SIGNING.md)

## Your documents stay local

Search, preview and OCR work offline. The Store edition uses an in-memory extraction cache. Persistent caching is opt-in in the standalone editions, whose optional update checks request public GitHub release metadata without including documents, searches or local paths. Exports are saved where you choose.

[Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Update channels](docs/UPDATE_SYSTEM.md)

## Get help or contribute

[User guide](docs/USER_GUIDE.md) · [OCR setup](docs/OCR.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Support](SUPPORT.md) · [Build from source and contribute](CONTRIBUTING.md) · [Roadmap](docs/ROADMAP.md)

Designed & developed by Ayman Bounaouj. [Developer profile](https://github.com/aymanbounaouj) · [Third-party notices](THIRD_PARTY_NOTICES.md)
