# Architecture

`filelocator/identity.py` defines the product identity and technical version. The desktop, Windows resources, installer and SBOM generator consume these values directly. Setuptools reads the Python version from that module, and package checks compare the declared distribution, author, maintainer, license and URLs against it. The new dossavio package entry point and legacy filelocator entry point share the same launcher and isolated parser.

Qt and Tk each own their desktop event loop. Search runs on a background thread and reports progress, the first confirmed match, and the final result through a queue. Reset and shutdown request cancellation before discarding session data. The CLI calls the same engine directly.

The engine discovers supported regular files, applies user filters, and retains offsets in decoded original text while matching normalization maps back to source. PDF and Office files and OCR are processed in child workers with configured time, memory, and output limits. Plain text and cached extractions have separate size bounds.

PDFs with at least 100 pages use PDFium for native text extraction. Smaller PDFs continue to use pypdf. Both paths retain physical page numbers and offsets into the extracted text. OCR is optional for pages without usable native text. A disagreement between parsers on the physical page count produces an incomplete search warning.

The isolated parser sends bounded records as it finishes pages. The parent validates the records before matching and keeps verified results if later parsing stops. Native-text PDFs retain a 25-second deadline between records and have a 90-second total deadline. The existing process memory, CPU, file, page, text and output caps still apply. The cache accepts only warning-free, complete extractions and includes an extraction-version key.

Optional SQLite caching is content-hash based. Entries include the extraction version, bounded extracted units, and original paths. OCR bypasses persistent caching. The GUI passes export field and path choices to the same CSV/JSON exporter used by the CLI.

PyInstaller builds a native onedir bundle. Windows setup wraps the same executable and runtime from the portable ZIP. The release workflow checks a Git commit and CI gate before building on each platform and uses a separate job for build attestations.
