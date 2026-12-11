# FileLocator 0.2.0rc1 acceptance matrix

The table records the historical R0–R5 checkpoint. R6 later verified all six multilingual OCR cases and the protected GitHub CI matrix for the public prerelease. [R6 CI run](https://github.com/aymanbounaouj/FileLocator/actions/runs/48872606302) · [R7 acceptance record](R7_ACCEPTANCE.md)

| Gate | State | Evidence |
| --- | --- | --- |
| R0 dependency and newline recovery | PASS | Patched pypdf and pip, original Windows failure reproduced, explicit LF and CRLF fixtures, and 21 passing baseline tests. |
| R0 Git baseline and privacy | PASS | Original ZIP digest preserved, isolated local repository, explicit staged inventory, and Gitleaks. |
| R1 advanced search and source positions | PASS | Unicode and Arabic normalization, exact and fuzzy matching, bounded regex, filters, source offsets, previews, and navigation. |
| R1 English image and scanned-PDF OCR | PASS | Windows Tesseract and Poppler exercised against synthetic image and PDF fixtures. |
| R1 French and Arabic OCR | NOT RUN | Corresponding local Tesseract language data unavailable. |
| R2 desktop controls, themes, and locales | PASS | Windows and WSL Tk smoke checks exercised search, highlighting, result navigation, language changes, sizing, empty and error states, and cancellation. |
| R2 native drag-and-drop | PASS | Native extension loaded on Windows and WSL. Drop callback handled a synthetic path. Physical drag from the OS shell was not exercised. |
| R3 opt-in extraction cache | PASS | Default no persistence, same-size rewrite invalidation, clear with concurrent writer, direct fallback, and result equivalence. |
| R4 parser controls and dependency audit | PASS | Bounded-image and document fixtures, worker timeout and cancellation, archive/page/size limits, zero known findings for audited release packages. |
| R4 CI and release definitions | PASS | Both workflow YAML files passed actionlint. |
| R4 Windows portable package | PASS | Windows verification build and packed Tk, TXT and PDF smoke check. The final build receipt is stored beside the candidate artifacts. |
| R4 native Linux/macOS packages, signing | NOT RUN | Native release validation beyond Windows and release signing remain pending. |
| R5 Windows source and clean wheel install | PASS | 37 tests, both GUI smoke scripts, CLI, and pip check. |
| R5 WSL Ubuntu | PASS | 35 tests and both Tk smoke scripts. Two OCR checks skipped with missing executables. |
| R5 Python 3.10 and 3.12 native matrix | NOT RUN | Workflow entries are defined. The older compatibility-only package pins were audited separately. |
| R5 original document integrity | PASS | Byte comparisons on synthetic TXT, PDF, OCR, and CLI inputs, and a recheck of the original ZIP digest. |
| Remote GitHub Actions and publication | NOT RUN | Publication remains on hold in this local-only stage. |

Local recommendation is **GO-RELEASE-CANDIDATE** for a separately authorized remote-validation stage.

## R6 public prerelease gates

The Windows preflight passed all 44 tests, including the six combinations of English, French, and Arabic with raster images and scanned PDFs. The existing portable bundle passed an independent smoke test and its original SHA-256 manifest matched. If OCR finds no readable text, FileLocator now records a warning. The README screenshots show the running application on generated sample documents.

Before publishing the release, verify GitHub's required FileLocator CI gate on the pull request and the merged revision. It covers Windows, Ubuntu, and macOS on Python 3.10, 3.12, and 3.14, plus an Ubuntu OCR job that requires English, French, and Arabic on both images and scanned PDFs. The security job checks the dependency inventory and Git history.

Build artifacts from the merged revision. Run the Windows packed smoke test, compare the distributions with the committed source, and publish SHA-256 sums with the prerelease. Verify the downloaded release assets against those sums. The prerelease notes link the exact commit and hosted checks and identify checks that could not run.
