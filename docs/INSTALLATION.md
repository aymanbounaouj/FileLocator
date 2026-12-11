# Installation

The official [Releases page](https://github.com/aymanbounaouj/FileLocator/releases) lists public artifacts. For the published v0.2.0-rc.1 portable ZIP, extract the entire ZIP and open `FileLocator.exe` inside its `FileLocator` folder.

For builds that include a Windows x64 setup file, open setup and follow the per-user installation steps. It adds a Start menu shortcut and offers a desktop shortcut. Close FileLocator before repairing or uninstalling it. Use Windows **Settings → Apps → Installed apps** to uninstall it. Original documents, reports, and optional cache entries stay on disk. To clear FileLocator’s stored content before uninstalling, use **Settings → Clear local app data** in FileLocator.

The new portable layout puts `FileLocator.exe` at the top of the extracted folder beside the `_internal` runtime. Keep these together. Both forms include the native runtime. Optional OCR uses separately installed tools.

Unsigned Windows releases may show a SmartScreen warning. Review the signature status and [verify the downloads](RELEASE_VERIFICATION.md). Treat packages from unrecognized sources as untrusted.

For other platforms, use the source instructions in the [README](../README.md) until a verified native package for your operating system is listed on Releases.
