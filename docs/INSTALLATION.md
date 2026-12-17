# Installation

## Kezunor 0.4 Release Candidate 2

### Microsoft Store (recommended for Windows)

On Windows 10 or 11 x64, open the [free Microsoft Store listing](https://apps.microsoft.com/detail/9NXFVBZXWBR2), confirm the publisher is Ayman Bounaouj and select **Get** or **Install**. Microsoft Store manages installation and updates. See the [Store compatibility and migration guide](MSIX.md) for package data and rollback.

### Standalone downloads

Download a package from the [official GitHub prerelease](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.4.0-rc.2) and [verify its checksum and provenance](RELEASE_VERIFICATION.md). The standalone Windows installer and portable executable are unsigned.

On Windows, run setup for a per-user installation or extract the portable ZIP and open `Kezunor.exe` alongside its bundled runtime. Existing FileLocator users need a manual first upgrade. [Migration and rollback](MIGRATION.md).

On Ubuntu-compatible Linux x64, extract the archive and start `Kezunor/Kezunor`. On Apple silicon, extract the archive and open `Kezunor.app`. See the [Qt runtime prerequisites](QT_DISTRIBUTION.md#linux-native-prerequisites) and [optional OCR setup](OCR.md).

## Historical installation for FileLocator RC2

Start with the [FileLocator 0.3 Release Candidate 2 downloads](DOWNLOAD.md#historical-filelocator-downloads). Pick the installer for a Start menu shortcut or the portable ZIP to run from an extracted folder.

For FileLocator 0.3 Release Candidate 2, the Windows x64 installer is the recommended download. Open setup and follow the per-user installation steps. It adds a Start menu shortcut and offers a desktop shortcut. Close FileLocator before repairing or uninstalling it. Use Windows **Settings → Apps → Installed apps** to uninstall it. Original documents, reports, and optional cache entries stay on disk. To clear FileLocator’s stored content before uninstalling, use **Settings → Clear local app data** in FileLocator. [Download information](DOWNLOAD.md#historical-filelocator-downloads)

The alternative portable ZIP puts `FileLocator.exe` at the top of the extracted folder beside the `_internal` runtime. Keep these together. Both forms include Python and the desktop runtime. Optional OCR uses separately installed tools. [OCR setup](OCR.md)

Unsigned Windows releases may show a SmartScreen warning. Review the signature status and [verify the downloads](RELEASE_VERIFICATION.md). Treat packages from unrecognized sources as untrusted.

### Historical upgrade from FileLocator 0.3 RC1 to RC2

FileLocator 0.3 RC1 has no automatic update checker. Download the [official RC2 Windows installer](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-windows-x86_64-setup.exe) and [verify its SHA-256](RELEASE_VERIFICATION.md). Close all FileLocator windows, run setup, and keep the existing installation location. Open FileLocator and confirm **Release Candidate 2** in About.

The installer updates the application files and keeps saved reports, original documents, and local data in their existing locations. Search uses a new extraction-cache signature and rescans older entries as needed. Leave your documents and reports where they are.

### Historical FileLocator portable migration

Close FileLocator 0.3 RC1. Download and verify the [RC2 portable ZIP](https://github.com/aymanbounaouj/Kezunor/releases/download/v0.3.0-rc.2/FileLocator-0.3.0rc2-windows-x86_64.zip). Extract it into a new folder and open the new `FileLocator.exe` beside its bundled runtime. Keep the RC1 folder until you verify your usual searches. Leave original documents and saved reports at their current locations.

On Linux x64, extract the archive and launch `FileLocator/FileLocator` in the extracted package. The hosted build was tested on Ubuntu x64. Check the [Qt runtime prerequisites](QT_DISTRIBUTION.md#linux-native-prerequisites) if startup reports a missing library.

On Apple silicon, extract the macOS ARM64 archive and open `FileLocator.app`. Both native archives include their runtime. For other platforms, see the [source instructions](../README.md).
