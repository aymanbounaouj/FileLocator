# Dossavio threat model

## Surface and assets

Dossavio is a local search tool with a Qt desktop, Tk fallback and Python CLI. The operator selects local inputs and chooses whether to export or cache results. Assets include the original documents, their paths, extracted or OCR text, the integrity of generated artifacts, and responsiveness of the desktop.

| Boundary | Risk | Implemented control |
| --- | --- | --- |
| Selected filesystem to discovery | Unexpected network access or traversal through links, inappropriate file types, or blocked reads | Windows UNC and mapped drive rejection, link and junction checks, regular-file checks and POSIX nonblocking no-follow reads, and file and result limits. |
| PDF, Office, or image to parser | Excess memory, CPU, scratch files, or malformed input | Separate worker, Windows Job Object or POSIX process group and resource limits, parent deadlines, caps on individual and aggregate parser records, bounded Office archives and PDF pages, and warnings on failure. The parent validates page order and completion before allowing cache writes. |
| Query to matcher | Unbounded execution or a misleading location | Query length and repetition caps, regular-expression timeout, original grapheme offsets, extraction unit limits, and bounded result output. |
| OCR worker to installed tools | Unexpected executable, excess work, or sensitive scratch content | Tool lookup in absolute PATH entries, separate arguments without a shell, private scratch directories, raster pixel and page limits, deadlines, and process-tree cleanup. |
| Search to persistent storage | Exposure of private text and paths | Default in-memory operation, cache opt-in, private session bypass, protected user storage, content hashing, guarded SQLite sidecars, explicit clearing, and direct fallback. |
| Results to destination or associated app | Source overwrite, spreadsheet formulas, path disclosure, or external execution | Exclusive report creation, CSV neutralization, selective export fields, optional filename-only paths, and operator-triggered opening. |
| Source and dependencies to portable build | Vulnerable packages, wrong artifact, or unintended files | Separate pinned environments, dependency audit, exact staged manifest and history scans, native smoke tests, notices, provenance review, and SHA-256 checksums. |

## Residual risks

The parser worker shares the user's authority to read files. Concurrent filesystem reconfiguration can race path checks. A malformed document can fail extraction or exhaust resources below the configured caps. External applications and OCR executables have their own security posture. Run unknown documents in an isolated OS account or virtual machine. Cache clearing is logical removal and does not guarantee forensic erasure.
