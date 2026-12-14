# FileLocator engineering plan

The local recovery starts from the 13-file source ZIP. Its SHA-256 is `c3bb0cdd9fda20d14c1f4a71405f67298f9a8486f7ac3856162db3688c772f83`. The first Git commit records the repaired baseline. The release candidate develops on `feature/r0-r5-engineering-sprint`.

| Phase | Scope | Evidence required |
| --- | --- | --- |
| R0 | Upgrade and audit dependencies, fix the newline fixture, and establish the local Git baseline | Reproduced pre-fix failure, passing clean-install checks, PDF and newline regressions, and scans of the exact staged content |
| R1 | Search modes and filters, original offsets, parser limits, OCR, and navigation | Unit and integration tests over generated documents |
| R2 | Responsive Tk desktop, themes, localization, accessible keyboard controls, result preview, and background work | Interaction checks in a graphical desktop session |
| R3 | Opt-in local extraction cache with incremental updates, invalidation, and clearing | Equivalence tests and reproducible cold and warm timings |
| R4 | Parser isolation, release build, CI, privacy, threat model, and dependency notices | Security tests, dependency and secret scans, native build evidence, and checksums |
| R5 | Verify committed source and packaged application | End-to-end checks, clean package installation, and an acceptance matrix |

Publication is on hold. Repository creation, pushes, pull requests, merges, tags, and releases require a separate publication stage. Local runs and workflow definitions provide distinct evidence from remote GitHub Actions runs.
