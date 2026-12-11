# Verification report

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

The exact project development pins are in `requirements-dev.lock`, and the installer and build backend are in `requirements-build.lock`. The reviewed source-only MIT distribution does not bundle the dependencies. The runtime dependency metadata declares MIT, BSD-3-Clause, and Python Software Foundation license terms. The dev-only ReportLab distribution declares BSD terms. [pip entry point advisory](https://github.com/advisories/GHSA-wf93-45jw-7689) · [pip package index advisory](https://github.com/advisories/GHSA-qwm4-qh6w-59xr)
