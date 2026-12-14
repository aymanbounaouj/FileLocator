# FileLocator 0.3.0rc1 acceptance

The table records the local engineering checkpoint. The public v0.2.0-rc.1 remains the downloadable prerelease. The candidate’s exact Git SHA, final artifact hashes, and any hosted checks belong in the candidate receipt.

| Area | Status | Evidence |
| --- | --- | --- |
| Public history and privacy | PASS | All accessible history and release material passed secret and privacy inspection. Two historical workflow logs were unavailable. See the [repository audit](REPOSITORY_AUDIT.md). |
| Search, original locations and source integrity | PASS | Exact, flexible, fuzzy, regex, offsets, document formats, export, original newline and byte-integrity regression tests. Original v0.1.0 ZIP digest also matched. |
| Default privacy and session controls | PASS | Cache is opt-in. Private mode bypasses it. Session reset clears displayed results and search inputs. JSON/CSV field control and filename-only paths are covered by regression tests. |
| Resource bounds and cleanup | PASS | Tests exercise archive, page, file, output, timeout and cancellation limits, plus Windows Job Object memory enforcement. Parser processes remain resource-limited under the current user. |
| Desktop and localized states | PASS | Actual Windows and WSL Tk smoke tests exercised preview, search errors, completed and incomplete zero results, cancellation, sorting, filtering and localization. All 33 requested state titles and recovery hints have translation tests. |
| Accessibility and responsive desktop | PASS | Visible focus and recovery guidance, keyboard navigation, light/dark palettes, and compact/wide native layouts exercised. Screen-reader certification and physical drag-and-drop remain unverified. |
| Local multilingual OCR | PASS | English, French, Arabic × PNG and scanned PDF verified with real Tesseract and Poppler. The setup dialog detects tools and models. |
| OCR bundle and rendered PDF overlay | DEFERRED | OCR uses separately installed local tools. PDF preview highlights the extracted text without visual coordinates. |
| Offline behavior | PASS | WSL network namespace denied external connections. Cache, GUI preview, diagnostics and real OCR worked within it. Windows UNC and mapped network paths are rejected by the application. |
| Performance | PASS | Reproducible 100- and 1,000-document synthetic workloads. See [performance](R7_PERFORMANCE.md). |
| Windows installer and portable | PASS | Setup install, launch with a restricted system-only PATH, search, file-lock refusal, repair, uninstall, reinstall and document preservation tested with a synthetic corpus and a Unicode path. Portable search with local OCR passed. |
| Fresh Windows system with no interpreter installed | NOT RUN | This host has Python. The frozen application passed with Python unavailable on PATH. |
| Upgrade from earlier installed version | NOT APPLICABLE | The public RC1 was portable. Reinstall/repair at the same installer version was tested. |
| Dependency and license review | PASS | The complete installed dev and build package inventories passed pip-audit without advisory ignores. See [third-party notices](../../../THIRD_PARTY_NOTICES.md). |
| Documentation and synthetic screenshots | PASS | User guide, help, OCR help, privacy policy, threats, troubleshooting, download verification and signing status reviewed. |
| Code signing disclosure | PASS | Windows artifacts are unsigned. SmartScreen warnings may appear. See [code signing policy](../../CODE_SIGNING.md). |
| Trusted Authenticode signature | BLOCKED | No trusted signing publisher or owner-approved signing program. |
| Hosted CI, macOS native and attestation | NOT RUN | Pending exact-head hosted checks. R6 history does not establish R7 results. |
| Public release | BLOCKED | A later owner decision is needed to merge or publish the new prerelease. |

Proposed next version is **v0.3.0-rc.1**. The public release decision depends on the final candidate receipt.
