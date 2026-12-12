# Architecture

`filelocator/identity.py` defines the product identity and technical version. The desktop, Windows resources, installer and SBOM generator consume these values directly. Setuptools reads the Python version from that module, and package checks compare the declared author, maintainer, license and URLs against it.

Tk owns the desktop event loop. Search runs on a background thread and sends bounded progress and completed results back to Tk through a queue. Reset and shutdown request cancellation before discarding session data. The CLI calls the same engine directly.

The engine discovers supported regular files, applies user filters, and retains offsets in decoded original text while matching normalization maps back to source. PDF and Office files and OCR are processed in child workers with configured time, memory, and output limits. Plain text and cached extractions have separate size bounds.

Optional SQLite caching is content-hash based. Entries include the extraction version, bounded extracted units, and original paths. OCR bypasses persistent caching. The GUI passes export field and path choices to the same CSV/JSON exporter used by the CLI.

PyInstaller builds a native onedir bundle. Windows setup wraps the same executable and runtime from the portable ZIP. The release workflow checks a Git commit and CI gate before building on each platform and uses a separate job for build attestations.
