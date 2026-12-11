# Release notes

## Proposed v0.3.0-rc.1

The desktop opens the first result in the source preview, distinguishes a completed zero-result search from incomplete coverage, and supports result filtering, sorting and clipboard actions. The UI includes English, French and Arabic recovery guidance and offline help.

Private sessions disable persistent caching. Settings can show cached bytes and clear the cache or current session. Reports can use filenames instead of absolute paths and include only the selected text fields.

Windows distribution adds a per-user setup and a flat portable ZIP. Both are unsigned, and SmartScreen warnings may appear. OCR uses locally installed Tesseract and Poppler. PDF highlighting locates text in the extracted preview. See the [acceptance record](R7_ACCEPTANCE.md) and [verification guide](RELEASE_VERIFICATION.md).

## v0.2.0-rc.1

This local release candidate adds Unicode-aware exact, normalized, flexible, fuzzy, and time-limited regex search. File type, filename and date filters apply before extraction. The desktop can highlight the original match, move between results, and show extracted document locations in English, French, and Arabic controls.

Optional local OCR handles images and scanned PDF pages with installed Tesseract and Poppler. The opt-in SQLite extraction cache speeds repeat searches and can be cleared from the desktop or CLI. Reports and caching can contain private document text and paths.

The parser runs in a dedicated process with platform-specific resource limits. The candidate uses pypdf 7.3.1 and includes Windows newline and offset regressions. See the [security notes](../SECURITY.md) and the [verification report](VERIFICATION_REPORT.md) for details.

The Windows portable package is unsigned. OCR quality depends on the image and installed language data. PDF locations describe extracted text, and associated viewers may open at the default page.
