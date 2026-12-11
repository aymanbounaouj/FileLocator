# FileLocator

FileLocator searches local documents from a desktop app or CLI. Choose a file or folder, enter a phrase, and inspect matches at their original source locations. Searching uses the files on your device.

![FileLocator showing four matches across synthetic TXT, Markdown, and PDF documents, with the selected match highlighted in the source preview](docs/images/filelocator-search.png)

[Dark theme screenshot](docs/images/filelocator-dark.png) · [Downloads](https://github.com/aymanbounaouj/FileLocator/releases) · [Release notes](docs/RELEASE_NOTES.md)

## Start on Windows

Extract the Windows portable ZIP and run the FileLocator executable inside its FileLocator folder. Keep that folder and its runtime files together. The portable candidate is unsigned.

For a source checkout, install CPython with Tk. The current Windows build uses Python 3.14.11.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.lock
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -c requirements-dev.lock -e ".[ocr,drag]"
.\.venv\Scripts\python.exe -m filelocator
~~~

On Linux and macOS use .venv/bin/python. Install your distribution's Tk support if needed. After Windows setup, start-windows.bat launches the desktop app.

| Capability | Requirements |
| --- | --- |
| Desktop and CLI search | Python 3.10 or later on Windows, macOS, or Linux. The desktop also requires Tk. |
| Windows portable desktop | x86-64 Windows. The extracted package includes Python and Tk. |
| Local OCR for images and scanned PDFs | Python 3.11 or later with the OCR extra, Tesseract, and installed language data. Scanned PDFs also need Poppler. |
| Drag-and-drop | The optional drag extra and a compatible native Tk extension. |

## Search and preview

1. Choose a file or folder. When the optional native drag-and-drop extension loads, you can also drop a path onto the source field.
2. Enter a phrase and choose a search mode. Open **Filters** for extensions, filename glob, modification date, fuzzy score, or local OCR.
3. Select a result to see its full path, location, and the highlighted original match. Use **Previous** and **Next** to move among matches. **Open source** delegates to the associated application.
4. Review **Warnings** before treating results as complete. Export to a new JSON or CSV file if needed.

| Format | Location |
| --- | --- |
| PDF | Page and extracted-text lines |
| DOCX | Body paragraph or top-level table, row and column |
| XLSX | Worksheet and cell, using stored values and formulas |
| TXT, MD, CSV, LOG, JSON, XML, HTML and selected source formats | Logical line and starting character column |
| OCR image or scanned page | OCR text lines and the source image or PDF page |

**Exact** is case-sensitive. **Normalized** folds case and whitespace and applies Unicode compatibility normalization. **Flexible** also folds accents, Arabic marks, and common alef and ya variants. **Fuzzy** compares equal-word-count windows against a configurable score. **Regex** matches the original decoded text with case-sensitive semantics by default and a time limit per extracted unit. Zero-length regex matches are omitted.

JSON exports include zero-based character offsets within the decoded source unit, with an exclusive end. The match and preview retain source newlines. The context field is a compact whitespace-folded excerpt. PDF and OCR positions describe the extracted text stream. They do not represent coordinates on a rendered page.

Ctrl+F focuses the query. Ctrl+L focuses the path. Ctrl+O opens a file chooser. Escape cancels an active search. Alt+Left and Alt+Right move between matches. The app has light and dark palettes and English, French, and Arabic controls.

## CLI

~~~text
filelocator ./documents "search phrase" --mode flexible --type pdf --name "notes-*" --output report.json
filelocator ./documents "reference [0-9]+" --mode regex --modified-after 2026-01-01
filelocator ./scans "target phrase" --ocr --ocr-language eng+fra
~~~

The installed entry point is filelocator. You can also run python -m filelocator.cli. Run it with --help to see all options.

## OCR and caching

OCR requires Python 3.11 or newer and the OCR extra with Pillow 13. Install Tesseract and the language data you want. For scanned PDF pages, also install Poppler with pdftoppm. Put the executables on PATH. OCR is opt-in and runs locally. An English example uses the language code eng. Arabic and French OCR require their respective language data. Core search remains available on Python 3.10.

The optional cache uses SQLite to reuse successful extractions. The desktop prompts before enabling it for a session. Use --cache in the CLI to consent, --clear-cache to clear stored extracts, and --cache --rebuild-cache followed by a search to clear and refill it. OCR searches work directly from the source. See [security and privacy](SECURITY.md) for what the cache stores and how to clear it.

## Limitations

- PDF reading order depends on the document. Scans require OCR, and OCR can miss or misread text. DOCX drawing text, headers, footers, nested tables, and tracked changes have limited or no coverage. PowerPoint and legacy Office formats are outside the supported set.
- Text decoding supports UTF-8 and BOM-marked UTF-16. Files are capped at 50 MiB, expanded Office archives at 250 MiB, and PDFs at 5,000 pages. Result and extraction limits produce warnings when the report is partial.
- An associated PDF viewer may open at its default page. The FileLocator preview and result navigation show the extracted page and location.
- Searches leave source documents unchanged. Exports can contain private text and paths. Cache and parser behavior is documented in [SECURITY.md](SECURITY.md).

For installation checks, synthetic fixtures, and native build commands, see [CONTRIBUTING.md](CONTRIBUTING.md).
