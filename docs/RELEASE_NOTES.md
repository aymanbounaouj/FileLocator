# Release notes

## Dossavio 0.4 — Release Candidate 1

Candidate tag `v0.4.0-rc.1`. Python package `dossavio-desktop` version `0.4.0rc1`.

Dossavio continues FileLocator under the new name. Search, preview and optional OCR run locally. The Qt desktop adds a consent-based release checker with Stable and Preview channels. See the [migration and rollback guide](MIGRATION.md) and [current download status](DOWNLOAD.md).

## FileLocator 0.3 — Release Candidate 2

Maintenance prerelease. Git tag `v0.3.0-rc.2`, Python distribution `0.3.0rc2`.

Large native-text PDFs use PDFium in the isolated parser. FileLocator shows page progress and opens the first confirmed preview while the rest of the document is searched. Timeout, parser failure and cancellation preserve confirmed matches and identify incomplete coverage. Exact mode still matches the extracted text literally. PDF locations are physical pages and extracted-text lines, and the extracted reading order can differ between PDF backends.

PDFium is included in the native packages. OCR remains optional and uses independently installed tools. The Windows installer and portable executable are unsigned, so SmartScreen may show a warning. [RC2 downloads](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.3.0-rc.2) · [Verified release source](https://github.com/aymanbounaouj/FileLocator/tree/98343bc79dba7f37a70bd5ce2042d9c3167aa323) · [Upgrade from RC1](INSTALLATION.md#upgrade-from-rc1)

## FileLocator 0.3 — Release Candidate 1

Git tag `v0.3.0-rc.1`. Python distribution version `0.3.0rc1`. [Verified release source](https://github.com/aymanbounaouj/FileLocator/tree/b2a1dce3277617178801dbf7d0f10375cf0d0f04) · [Public prerelease](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.3.0-rc.1)

**Private. Precise. Local.** Designed & developed by Ayman Bounaouj. [Developer profile](https://github.com/aymanbounaouj)

The Qt desktop shapes Arabic and renders mixed-direction text while preserving source offsets and clipboard text. The footer and About dialog identify the candidate. About also shows its exact technical build.

The desktop opens the first result in the source preview, distinguishes a completed zero-result search from incomplete coverage, and supports result filtering, sorting and clipboard actions. The UI includes English, French and Arabic recovery guidance and offline help.

Private sessions disable persistent caching. Settings can show cached bytes and clear the cache or current session. Reports can use filenames instead of absolute paths and include only the selected text fields.

Both Windows packages are unsigned and may show a SmartScreen warning. The per-user installer is the recommended download, and the portable ZIP is the alternative. OCR uses locally installed Tesseract and Poppler. PDF highlighting locates text in the extracted preview. [Download information](DOWNLOAD.md) · [Verification guide](RELEASE_VERIFICATION.md)

The Tk fallback retains limitations for mixed-direction text. Physical display-scaling and screen-reader verification were unavailable for this candidate.

## v0.2.0-rc.1

This local release candidate adds Unicode-aware exact, normalized, flexible, fuzzy, and time-limited regex search. File type, filename and date filters apply before extraction. The desktop can highlight the original match, move between results, and show extracted document locations in English, French, and Arabic controls.

Optional local OCR handles images and scanned PDF pages with installed Tesseract and Poppler. The opt-in SQLite extraction cache speeds repeat searches and can be cleared from the desktop or CLI. Reports and caching can contain private document text and paths.

The parser runs in a dedicated process with platform-specific resource limits. The candidate uses pypdf 7.3.1 and includes Windows newline and offset regressions. See the [security notes](../SECURITY.md) and the [verification report](VERIFICATION_REPORT.md) for details.

The Windows portable package is unsigned. OCR quality depends on the image and installed language data. PDF locations describe extracted text, and associated viewers may open at the default page.
