# Dossavio 0.4

*Release Candidate 1*

**Private. Precise. Local.**

Dossavio, formerly FileLocator, finds words and phrases inside documents on your computer. Use it to locate a passage in a PDF, a cell in a spreadsheet, or a line in a folder of notes. Search and optional OCR run on your device.

[![Tests](https://github.com/aymanbounaouj/Dossavio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/aymanbounaouj/Dossavio/actions/workflows/ci.yml)

## Download

The **Windows x64 installer** is the recommended package. The portable ZIP runs from an extracted folder. Windows packages are unsigned and may show a SmartScreen warning. The Dossavio candidate is in verification. [Published downloads and verification](docs/DOWNLOAD.md)

Already using FileLocator? See the [migration and rollback guide](docs/MIGRATION.md).

The Qt desktop can check GitHub for updates from **Help → Check for updates**. Automatic checks are off by default. [Update settings and privacy](docs/UPDATE_SYSTEM.md)

The Qt desktop shown below is searching a generated sample. [Qt and Unicode rendering](docs/R7_2_BIDI.md)

![Dossavio showing a highlighted match in a synthetic document](docs/images/dossavio-search.png)

[French dark theme](docs/images/dossavio-dark-fr.png) · [Arabic right-to-left layout](docs/images/dossavio-arabic.png) · [Light theme and no-match state](docs/images/dossavio-empty.png) · [User guide · English, Français, العربية](docs/USER_GUIDE.md) · [Support](SUPPORT.md) · [Code signing policy](docs/CODE_SIGNING.md)

## Run this development checkout

For a source checkout, install CPython with Tk. The current Windows build uses Python 3.14.11.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.lock
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -c requirements-dev.lock -e ".[qt,ocr,drag]"
.\.venv\Scripts\python.exe -m dossavio
~~~

On Linux and macOS use .venv/bin/python. Install your distribution's Tk support if needed. After Windows setup, start-windows.bat launches the desktop app.

Install the `qt` extra to use the Unicode desktop, with native Arabic shaping and bidirectional layout. A checkout with that extra launches Qt by default. Start the previous Tk desktop with `python -m dossavio --tk`. [Qt distribution and source notices](docs/QT_DISTRIBUTION.md)

| Capability | Requirements |
| --- | --- |
| Desktop and CLI search | Python 3.10 or later on Windows, macOS, or Linux. The desktop also requires Tk. |
| Windows installer and portable desktop | x86-64 Windows. Both packages include the application runtime. |
| Local OCR for images and scanned PDFs | Python 3.11 or later with the OCR extra, Tesseract, and installed language data. Scanned PDFs also need Poppler. |
| Drag-and-drop | Built into Qt. The Tk fallback uses the optional drag extra and native extension. |

## Search and preview

1. Choose a file or folder. When the optional native drag-and-drop extension loads, you can also drop a path onto the source field.
2. Enter a phrase and select **Search**. Use **Advanced** to change search mode, file filters, or OCR settings.
3. The first result opens automatically in the preview. Use **Previous**, **Next**, or the arrow keys to navigate. **Result actions** copies the match, location, or path and opens the containing folder.
4. Review **Warnings** if the result is incomplete. When exporting, choose which text to include and whether to retain full source paths.

| Format | Location |
| --- | --- |
| PDF | Page and extracted-text lines |
| DOCX | Body paragraph or top-level table, row and column |
| XLSX | Worksheet and cell, using stored values and formulas |
| TXT, MD, CSV, LOG, JSON, XML, HTML and selected source formats | Logical line and starting character column |
| OCR image or scanned page | OCR text lines and the source image or PDF page |

**Exact** is case-sensitive. **Normalized** folds case and whitespace and applies Unicode compatibility normalization. **Flexible** also folds accents, Arabic marks, and common alef and ya variants. **Fuzzy** compares equal-word-count windows against a configurable score. **Regex** matches the original decoded text with case-sensitive semantics by default and a time limit per extracted unit. Zero-length regex matches are omitted.

JSON exports include zero-based character offsets within the decoded source unit, with an exclusive end. The match and preview retain source newlines. The context field is a compact whitespace-folded excerpt. PDF and OCR positions describe the extracted text stream. They do not represent coordinates on a rendered page.

Ctrl+F focuses the query. Ctrl+L focuses the path. Ctrl+O opens a file chooser. Escape cancels an active search. Alt+Left and Alt+Right move between matches. F1 opens offline help. Controls are available in English, French and Arabic.

## CLI

~~~text
dossavio ./documents "search phrase" --mode flexible --type pdf --name "notes-*" --output report.json
dossavio ./documents "reference [0-9]+" --mode regex --modified-after 2026-01-01
dossavio ./scans "target phrase" --ocr --ocr-language eng+fra
~~~

Run the CLI with `dossavio --help`. The `filelocator` command continues to work for existing scripts.

The technical Python build version appears in `dossavio --version`. The desktop About dialog also shows the proposed Git tag.

## Creator and maintainers

Designed & developed by Ayman Bounaouj, the creator and maintainer of Dossavio. FileLocator contributors and third-party authors retain their respective credits. [Developer profile](https://github.com/aymanbounaouj) · [Official project](https://github.com/aymanbounaouj/Dossavio) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## OCR and caching

Open **Help → OCR setup** to check Tesseract, Poppler and the English, French and Arabic recognition models. Setup is optional. See the [OCR setup guide](docs/OCR.md).

The optional cache uses SQLite to reuse successful extractions. The desktop prompts before enabling it for a session. Use --cache in the CLI to consent, --clear-cache to clear stored extracts, and --cache --rebuild-cache followed by a search to clear and refill it. OCR searches work directly from the source. See [security and privacy](SECURITY.md) for what the cache stores and how to clear it.

## Limitations

- PDF reading order depends on the document. Scans require OCR, and OCR can miss or misread text. DOCX drawing text, headers, footers, nested tables, and tracked changes have limited or no coverage. PowerPoint and legacy Office formats are outside the supported set.
- Text decoding supports UTF-8 and BOM-marked UTF-16. Files are capped at 50 MiB, expanded Office archives at 250 MiB, and PDFs at 5,000 pages. Result and extraction limits produce warnings when the report is partial.
- An associated PDF viewer may open at its default page. The Dossavio preview and result navigation show the extracted page and location.
- Searches leave source documents unchanged. Exports can contain private text and paths. Cache and parser behavior is documented in [SECURITY.md](SECURITY.md).

For installation checks, synthetic fixtures, and native build commands, see [CONTRIBUTING.md](CONTRIBUTING.md).
