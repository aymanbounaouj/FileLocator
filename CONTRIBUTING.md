# Contributing

Ayman Bounaouj is the Kezunor creator and maintainer. Preserve contributor credits and upstream license notices when editing metadata or modifying distribution files. [Maintainer profile](https://github.com/aymanbounaouj)

Work on a local branch and use generated documents for fixtures. Check the staged file list before committing. Keep archives, cached extracts, reports, personal files, and virtual environments outside tracked source.

From a fresh Python environment, run:

~~~text
python -m pip install -r requirements-build.lock
python -m pip install --no-build-isolation -c requirements-dev.lock -e ".[dev,ocr,drag]"
python -m pip check
python -m pytest -q -ra
python -m compileall -q filelocator kezunor
kezunor --version
python tests/gui_smoke.py
python tests/desktop_smoke.py
python scripts/benchmark.py --files 8 --rounds 3
gitleaks git --staged --redact=100 --no-banner .
~~~

The Tk smoke scripts require a graphical desktop. OCR tests require Python 3.11 or newer, Pillow 13, local Tesseract and, for scanned PDFs, Poppler. Dependency auditing uses a separate environment containing pip-audit 2.10.1. Pass the isolated environment's interpreter to scripts/audit_dependencies.py.

Build native packages on their target OS with a clean release environment. Install requirements-release.lock and the package extras for OCR and drag and drop using the development constraints. Select a new output directory for scripts/build_native.py, smoke-test the exact archive with tests/packed_smoke.py, and generate its checksum with scripts/checksums.py. The release candidate workflow prepares downloadable CI artifacts once run on GitHub.

On Windows, use `scripts/get_installer_compiler.ps1` to fetch and verify the fixed NSIS compiler ZIP. Pass its reported executable and the portable ZIP to `scripts/build_installer.py`. Run `tests/installer_smoke.py` only under an account with no current Kezunor or FileLocator installer registration. It validates setup and uninstall with a synthetic document set.

Run `scripts/release_sbom.py --commit FULL_SHA --output release-output/SBOM.cdx.json` from the clean checked-out commit. The hosted workflow separates read-only build jobs from attestation jobs. Use the [provenance verification guide](docs/RELEASE_VERIFICATION.md) to validate a hosted artifact.

Create a virtual environment before installing dependencies. On Windows use .venv\Scripts\python.exe, and on Linux or macOS use .venv/bin/python. Include the Qt extra for the main desktop interface and run python -m kezunor. Use python -m kezunor --tk to start the Tk fallback. After installation, the CLI accepts searches such as kezunor ./documents "project notes" --mode flexible --type pdf.

Use the [website preview workflow](website/README.md) when editing public pages. Include only reviewed public assets and generated fixtures in distributable output. See the [developer archive](docs/developer/archive/README.md) for historical engineering records.
