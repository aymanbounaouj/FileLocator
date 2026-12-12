# Installation

Start with the [FileLocator 0.3 Release Candidate 1 downloads](DOWNLOAD.md). Pick the installer for a Start menu shortcut or the portable ZIP to run from an extracted folder.

For FileLocator 0.3 Release Candidate 1, the Windows x64 installer is the recommended download. Open setup and follow the per-user installation steps. It adds a Start menu shortcut and offers a desktop shortcut. Close FileLocator before repairing or uninstalling it. Use Windows **Settings → Apps → Installed apps** to uninstall it. Original documents, reports, and optional cache entries stay on disk. To clear FileLocator’s stored content before uninstalling, use **Settings → Clear local app data** in FileLocator. [Download information](DOWNLOAD.md)

The alternative portable ZIP puts `FileLocator.exe` at the top of the extracted folder beside the `_internal` runtime. Keep these together. Both forms include Python and the desktop runtime. Optional OCR uses separately installed tools. [OCR setup](OCR.md)

Unsigned Windows releases may show a SmartScreen warning. Review the signature status and [verify the downloads](RELEASE_VERIFICATION.md). Treat packages from unrecognized sources as untrusted.

On Linux x64, extract the archive and launch `FileLocator/FileLocator` in the extracted package. The hosted build was tested on Ubuntu x64. Check the [Qt runtime prerequisites](QT_DISTRIBUTION.md#linux-native-prerequisites) if startup reports a missing library.

On Apple silicon, extract the macOS ARM64 archive and open `FileLocator.app`. Both native archives include their runtime. For other platforms, see the [source instructions](../README.md).
