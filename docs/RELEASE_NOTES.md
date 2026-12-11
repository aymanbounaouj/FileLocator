# FileLocator 0.2.0rc1

This local release candidate adds Unicode-aware exact, normalized, flexible, fuzzy, and time-limited regex search. File type, filename and date filters apply before extraction. The desktop can highlight the original match, move between results, and show extracted document locations in English, French, and Arabic controls.

Optional local OCR handles images and scanned PDF pages with installed Tesseract and Poppler. The opt-in SQLite extraction cache speeds repeat searches and can be cleared from the desktop or CLI. Reports and caching can contain private document text and paths.

The parser runs in a dedicated process with platform-specific resource limits. The candidate uses pypdf 7.3.1 and includes Windows newline and offset regressions. See the [security notes](../SECURITY.md) and the [verification report](VERIFICATION_REPORT.md) for details.

The Windows portable package is unsigned. OCR quality depends on the image and installed language data. PDF locations describe extracted text, and associated viewers may open at the default page.
