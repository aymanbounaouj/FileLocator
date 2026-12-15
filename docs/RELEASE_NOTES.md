# Kezunor 0.4 — Release Candidate 2

Preview release for Windows x64, Linux x64 and macOS Apple silicon. The technical application version is 0.4.0rc2.

## Changes

- Text scanning uses bounded reads and preserves the expected match locations, cancellation and coverage reporting. The release candidate includes the previously verified large-PDF search and local OCR functionality.
- Windows parser startup now tolerates a temporary access denial while receiving the worker PID. PDF parsing still starts only after Windows process limits are attached.
- The desktop, CLI and portable distributions preserve the local-processing and opt-in cache defaults. The GitHub desktop builds retain the Qt interface and Tk compatibility fallback.
- Windows setup briefly waits for transient file locks while retaining the requirement to close Kezunor for repair and uninstall. Release qualification covers upgrade, repair, rollback and original-document preservation.

## Downloads

| Platform | Package |
| --- | --- |
| Windows x64 | Kezunor-0.4.0rc2-windows-x86_64-setup.exe |
| Windows x64 portable | Kezunor-0.4.0rc2-windows-x86_64.zip |
| Linux x64 | Kezunor-0.4.0rc2-linux-x86_64.tar.gz |
| macOS Apple silicon | Kezunor-0.4.0rc2-macos-arm64.tar.gz |
| Python | kezunor_desktop-0.4.0rc2-py3-none-any.whl and kezunor_desktop-0.4.0rc2.tar.gz |

The GitHub Windows installer and portable executable are unsigned. Verify checksums against SHA256SUMS.txt and use the GitHub build attestations to confirm provenance. Microsoft Store availability is pending. [Installation and migration](https://aymanbounaouj.github.io/Kezunor/installation/) · [Release and update center](https://aymanbounaouj.github.io/Kezunor/releases/)

The existing FileLocator release assets stay in the historical archive. Use this release only when you explicitly want the Preview channel.

[Downloads](DOWNLOAD.md) · [Migration and rollback](MIGRATION.md) · [Verification](RELEASE_VERIFICATION.md)
