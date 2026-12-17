# Security and privacy

Kezunor searches the file or directory you select. Text, document paths, matches, and previews are processed locally. The app has no account, telemetry or cloud OCR. The standalone Qt update checker requests public release metadata on demand or with automatic-check consent. The Microsoft Store edition uses Store-managed updates. Installing dependencies and running the dependency audit use network services.

Install the Windows Store edition from the [official listing](https://apps.microsoft.com/detail/9NXFVBZXWBR2). Microsoft signs the package it delivers. For standalone GitHub downloads, use the [release checksums and attestations](docs/RELEASE_VERIFICATION.md) and review the [code signing policy](docs/CODE_SIGNING.md).

## Local content and reports

The default search reads source files and keeps results in memory. Exports create a new file at the chosen location. Desktop exports offer filename-only paths and a choice of text fields. Store reports in a private directory. See [Privacy](PRIVACY.md) for private sessions, cache behavior, and operating-system limitations.

The Store edition keeps its extraction cache in session memory. The standalone persistent cache is disabled by default. Enabling it stores extracted text and absolute paths in the current user's application data directory, without application-level encryption. The UI asks for consent each session. The CLI requires the explicit flag. Clear the cache before sharing an account or device. Clearing removes the entries and invalidates active writers. Operating-system snapshots, backups, and prior exports can retain copies.

## Document parsing

Text files are capped at 50 MiB. PDF, Office, and OCR inputs run in a separate parser process with an output cap and a wall-clock deadline. Windows uses a Job Object for memory limits and child cleanup. Linux applies a memory limit and uses a separate process group. macOS uses CPU, output and wall-clock limits. This process boundary provides resource containment. The worker still runs with your user privileges.

Optional OCR invokes local Tesseract and, for scanned PDF pages, Poppler pdftoppm. The PDF raster is capped at 2,400 pixels on its longest edge. Use trusted, supported installations and keep them patched independently. Opening a source delegates to an external application. Review unknown files in an isolated OS environment.

Please [report vulnerabilities privately](https://github.com/aymanbounaouj/Kezunor/security/advisories/new). Include the Kezunor and OS versions and use a synthetic fixture or redacted description.

See [the threat model](docs/THREAT_MODEL.md) for trust boundaries and remaining risks.
