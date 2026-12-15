# Changelog

## Kezunor 0.4 · Release Candidate 2

Published GitHub prerelease `v0.4.0-rc.2` with Python version `0.4.0rc2`. Windows parser startup tolerates brief access denials, and setup waits briefly for transient file locks. See the [RC2 release notes](docs/RELEASE_NOTES.md).

## Kezunor 0.4 · Release Candidate 1

Published GitHub prerelease `v0.4.0-rc.1` with Python version `0.4.0rc1`. Includes the new product identity and opt-in update notifications. The Windows migration retains the FileLocator registry entries and preserves user files. See the [RC1 release notes](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.4.0-rc.1).

## FileLocator 0.3 · Release Candidate 2

Published prerelease `v0.3.0-rc.2` with Python package version `0.3.0rc2`.

- Large PDFs use the isolated PDFium text extractor. Completed pages are searched as they arrive.
- A later parser failure or cancellation preserves confirmed matches and reports incomplete coverage. The preview shows the first confirmed match as soon as it is available.

## FileLocator 0.3 · Release Candidate 1

Published prerelease `v0.3.0-rc.1` with Python package version `0.3.0rc1`.

- The desktop, installer and documentation credit Ayman Bounaouj. The About dialog shows the exact build, license and release status.
- Search results show the first match and mark its original text. Sort and filter results and use keyboard navigation.
- The desktop distinguishes complete searches, warnings, cancellation, and incomplete coverage. Help and recovery guidance are available in English, French and Arabic.
- Settings adds private sessions, session reset, and cache inspection. Desktop exports can omit excerpts and reduce paths to filenames.
- Built-in OCR diagnostics display local tools and installed recognition languages.
- Windows builds provide a per-user installer and a flat portable ZIP. Candidate builds include a CycloneDX inventory and checksum manifest.

## 0.2.0rc1 · published prerelease

Local document search, PDF and Office extraction, multilingual OCR with external local tools, fuzzy matching, optional caching and a Windows portable package. See the [published release](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.2.0-rc.1).
