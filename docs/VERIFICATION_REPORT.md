# Verification report

This report retains the R0–R5 local checkpoint. R6 verified all six multilingual OCR cases on Windows and the hosted OCR job, passed all 12 required jobs across Windows, Ubuntu and macOS, and published the independently re-downloaded portable ZIP and Python archives. [R6 pull request](https://github.com/aymanbounaouj/FileLocator/pull/1) · [R6 post-merge CI](https://github.com/aymanbounaouj/FileLocator/actions/runs/48872606302) · [Published RC1](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.2.0-rc.1)

## Original baseline

The source ZIP was restored into the empty FileLocator workspace. Its SHA-256 matched the supplied digest. The initial test failure was reproduced against the original files with Windows Python 3.14.5 using `python -X utf8 -m pytest -q tests/test_engine.py::test_text_locations` (exit 1). `Path.write_text` translated LF to CRLF on Windows while the assertion expected LF. The engine returned the expected locations and the original characters.

The old `pypdf>=5.9,<7` constraint excluded the upstream fix for CVE-2026-134366. The replacement constraint is `pypdf>=7.3.1,<8`. The reader, password handling, page traversal, and text extraction are covered by ordinary PDF fixtures, including a bounded incremental PDF with a cross-reference stream. [Upstream advisory](https://github.com/py-pdf/pypdf/security/advisories/GHSA-59jv-x5x2-gg4c) · [PyPI metadata](https://pypi.org/project/pypdf/7.3.1/) · [Upstream changelog](https://pypdf.readthedocs.io/en/stable/meta/CHANGELOG.html)

## R0 checks

Run from the project root on Windows with CPython 3.14.5. The initial Git account is `aymanbounaouj <152039415+aymanbounaouj@users.noreply.github.com>`. `main` is the local default branch and there is no remote.

| Command (using the isolated project environment unless noted) | Exit | Outcome |
| --- | --- | --- |
| `py -3.14 -m venv .venv` | 0 | Created a clean project environment. |
| `python -m pip install --index-url https://pypi.org/simple --report <temp-report> -e .[dev]` | 0 | 16 third-party distributions came from PyPI's file host with recorded SHA-256 values. |
| `python -X utf8 -m pytest -q` | 0 | 21 passed, including LF and CRLF, Unicode and Arabic original offsets, and a benign incremental PDF. |
| `python tests/gui_smoke.py` | 0 | Tk search, selection, and source location preview passed. |
| `python -m filelocator.cli --help` | 0 | CLI started. |
| `python -m compileall -q filelocator` | 0 | Compilation passed. |
| `python -m pip check` | 0 | No broken requirements. |
| `pip-audit --strict --no-deps --disable-pip -r <exact R0 inventory>` | 1, then 0 | pip 26.1.1 matched two distinct advisories. After updating to 26.3.1, the audit reported zero known vulnerabilities across 18 packages. No advisory exclusions. |
| `git diff --cached --check` and `gitleaks git --staged --redact=100 .` | 0 | Whitespace and secret checks on the exact baseline staging area. |

The baseline dependency pins are in the initial commit. The source-only MIT distribution uses separately installed packages. The baseline runtime metadata declares MIT, BSD-3-Clause, and Python Software Foundation license terms. [pip entry point advisory](https://github.com/advisories/GHSA-wf93-45jw-7689) · [pip package index advisory](https://github.com/advisories/GHSA-qwm4-qh6w-59xr)

## R1–R5 recovery and verification

| Checkpoint | Commit |
| --- | --- |
| R0 secure baseline on main | 3dd96b43b62b7ba6fbd736528f1a080d316c9d37 |
| R1 advanced search and OCR | f50d973777c7d48dc110511cdc60e7ca7a20070e |
| R2 desktop search and localization | 4fe60beef6ed8434aeeb622fff0322c38f0ddbed |
| R3 extraction cache | 7f6d7c03dd45db308d9583c33c703e8834c51d6e |
| R4 parser isolation and packaging | cff99d7594925e232f2012245e9a7c5bd4bb28ca |

The implementation branch is `feature/r0-r5-engineering-sprint`. R5 adds end-to-end evidence and an artifact inspector. The Git and SHA-256 receipts for the final candidate are in `dist/candidate`.

| Command | Exit | Observed result |
| --- | --- | --- |
| `python -X utf8 -m pytest -q -ra` | 0 | Windows CPython 3.14.5 and clean CPython 3.14.11 wheel environments passed 37 cases. |
| `python -X utf8 -m pytest -q -ra` in WSL Ubuntu | 0 | 35 passed and two OCR cases skipped. This environment uses Python 3.14.4. |
| `python tests/gui_smoke.py` and `python tests/desktop_smoke.py` | 0 | Windows and WSL actual Tk event loops exercised search, preview and highlighting, navigation, locales and themes, cancellation, and empty and error states. Native drop registration loaded and the callback was exercised. |
| `python -m compileall -q filelocator scripts` and `python -m filelocator.cli --version` | 0 | Compilation passed and the CLI reported 0.2.0rc1. |
| `python -m pip check` | 0 | No broken requirements in the Windows verification and release environments or WSL. |
| `python -m build --wheel --no-isolation` and install of the wheel in a fresh environment | 0 | Imported the package from site-packages and verified the end-to-end CLI, GUI, and source integrity outside the checkout. |
| `python scripts/audit_dependencies.py --interpreter <environment-python> --output <audit.json>` | 0 | Zero known findings across 18 packages in the final wheel verification environment and 21 packages in the Windows native build environment. The audit excludes the unpublished FileLocator distribution itself. |
| `pip-audit --strict --no-deps --disable-pip -r <compatibility-inventory>` | 1, then 0 | Older Pillow was flagged by the advisory service. The final Python 3.10 path uses core search without Pillow and the compatibility-only pins passed. |
| `actionlint .github/workflows/ci.yml .github/workflows/release-candidate.yml` | 0 | Verified actionlint 1.7.12 accepted both workflows. GitHub Actions runs are NOT RUN. |
| `python scripts/build_native.py --out dist/r4-check` | 0 | Built a Windows x86-64 verification bundle with CPython 3.14.11 and Tcl/Tk 9.0.5. |
| `python tests/packed_smoke.py <verification-zip>` | 0 | The extracted Windows GUI bundle searched synthetic TXT and PDF inputs, highlighted the match, loaded native drag and drop, and left both inputs byte-identical. |
| `python scripts/benchmark.py --files 8 --rounds 3` | 0 | Windows median seconds were 6.7078 direct, 5.5589 cold cache, and 0.0335 warm cache. All three runs returned the same 160 matches per scan. |
| `gitleaks git --staged --redact=100 --no-banner .` and `gitleaks git --log-opts=--all --redact=100 --no-banner .` | 0 | Checked explicit staged inventories and local Git history. |

## Security, provenance, and limits

The final Windows runtime resolves pypdf 7.3.1, python-docx 1.2.0, openpyxl 3.1.5, regex 2026.12.10, defusedxml 0.7.1, lxml 6.2.1, et-xmlfile 2.0.0, typing-extensions 4.16.0, Pillow 13.0.0, and tkinterdnd2 0.7.0. The audited Windows installer and build backend were pip 26.3.1 and setuptools 84.2.1. PyInstaller 6.22.3 produced the native bundle. The lock files record the remaining exact pins and the local audit receipts record actual environments.

Python 3.10 remains available for core search. Its latest compatible Pillow 12.3.0 had findings with fixes in 13.0.0. OCR requires Python 3.11 or newer and Pillow 13. PDF fixtures use pypdf instead of ReportLab so legacy test environments avoid the older image parser. The compatibility-only pins for regex, exceptiongroup, and tomli were checked without CVE exemptions. [Pillow 13 release notes](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html)

The Windows build downloaded third-party wheels from PyPI's file host with SHA-256 values in pip's install report. The official CPython 3.14.11 x86-64 runtime ZIP matched SHA-256 `3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e`. The native archive contains the project license and upstream notices. [Official runtime manifest](https://www.python.org/ftp/python/3.14.11/windows-3.14.11.json)

English OCR passed on Windows with Tesseract 5.5.3 and Poppler 26.11.0. French and Arabic language data and WSL OCR executables were unavailable. The desktop can show a source page in its extracted preview and opens the source in the associated app. The viewer may open at its default page. Native Linux and macOS packages, signing, and remote CI are pending.

## Final artifact receipt

The local candidate build uses the committed source. Its receipt records the exact commit, file inventory, final package inspection, portable smoke result, and checksums. It lives beside the artifacts so the source distribution need not contain its own checksum.
