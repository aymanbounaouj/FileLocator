# FileLocator

**Find anything. Know exactly where.**

FileLocator is a local-first desktop and command-line document search prototype. Choose a file or folder, enter a phrase, and inspect matching text, source paths and locations. No account, network service, indexing database or telemetry is used by the application.

## Start on Windows

Install Python 3.10 or newer with Tk support. In PowerShell, from this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m filelocator
```

On Linux/macOS use `.venv/bin/python` instead; some Linux distributions require a separate `python3-tk` package. Installation requires internet access unless dependencies are already available locally; searching does not.

## Usage

1. Choose **Folder…** or **File…**. Subfolders are searched recursively.
2. Enter a phrase. Select a mode and click **Search**.
3. Select a result to see its full path, exact extracted location and context. Double-click or use **Open file** to open supported documents in their associated application (not necessarily at the result location).
4. Inspect **Warnings**, especially when no matches appear. Export to a new JSON (complete report) or CSV (hits only) file.

| Format | Location |
|---|---|
| PDF | 1-based page and extracted-text line(s), not visual line geometry |
| DOCX | 1-based body paragraph, or top-level table/row/column |
| XLSX | Worksheet and cell address, searches stored values/formulas, not formula results |
| TXT, MD, CSV, LOG, JSON, XML, HTML, and selected source formats | Line and starting character column, based on decoded raw text |

Search modes: `exact` (case-sensitive literal), `normalized` (case/whitespace and Unicode compatibility normalization), `flexible` (also folds accents, Arabic marks and common alef/ya forms), `fuzzy` (approximate equal-word-count windows with 85% default similarity). Similarity is a string metric, not a probability or proof of identity. Approximate matches must be reviewed. Modes do not promise equivalent transliterations across scripts.

```powershell
.\.venv\Scripts\python.exe -m filelocator.cli --help
```

The installed CLI entry point is `filelocator` (inside the virtual environment's Scripts/bin directory):

```text
filelocator ./documents "search phrase" --mode flexible --output report.json
```

## Limitations and safety

- Scanned PDFs and images require OCR, not included in this release. Mixed or poorly extracted PDF text may miss matches without warning. PDF extracted lines may differ from the displayed layout.
- Word headers, footers, drawings, text boxes, nested tables and tracked changes are not covered. PowerPoint and legacy Office formats are not supported. Excel formulas are searched as stored expressions. Text decoding supports UTF-8 and BOM-marked UTF-16 only.
- Limits: 50 MiB per source file, 250 MiB expanded Office archive, 2 million characters per extracted unit, 10,000 matches per search. Cancellation is cooperative, not immediate during a parser call. Parsers run in-process, not in a security sandbox; do not search untrusted documents outside an isolated environment.
- Results are not exhaustive if warnings, cancellation, truncation or extraction errors occur. JSON includes warnings and status; CSV includes only matches. Reports may contain sensitive text: do not commit them or real documents to public repositories.
- Source files are read-only; explicit export creates a new file, never overwrites an existing one. Opening a document uses its associated external application; exercise caution with untrusted files.

## Development

```text
python -m pip install -e ".[dev]"
python -m pytest -q
python -m compileall -q filelocator
```

Architecture: `engine.py` handles discovery, adapters, normalization, search and export; `gui.py` handles the Tk interface; `cli.py` exposes automation. CI configuration is included; remote CI has not yet been executed.

Roadmap: OCR with explicit language packs; PDF bounding-box preview and navigation; more document formats; indexed search; localization and accessible packaged installers. This is an initial source release, not a signed production installer. Review the project name, license and dependency versions before public release.

After Windows setup, double-click `start-windows.bat` to launch the application. The optional GUI smoke check is `python tests/gui_smoke.py` after installing the package, with a graphical display (or Xvfb on Linux).
