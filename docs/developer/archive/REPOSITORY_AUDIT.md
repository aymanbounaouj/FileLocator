# Public RC1 repository audit

Scope covers the published source and artifacts reachable from the public repository on December 11, 2026. The anchor is commit `dfd927af6c31393a659bbb0048e5cb14da8ccc41`, referenced by `v0.2.0-rc.1`. [Repository](https://github.com/aymanbounaouj/FileLocator) · [Public prerelease](https://github.com/aymanbounaouj/FileLocator/releases/tag/v0.2.0-rc.1)

- The two branch refs and the release tag expose nine reachable commits. Gitleaks reported eight commits with patches, and the release merge tree matched its reviewed feature parent. The Git object database passed a consistency check. Commit addresses were GitHub’s user no-reply and system identities.
- Gitleaks passed on the source distribution and nine accessible workflow logs. Two failed historical job logs were unavailable. The 11 audited run listings exposed no downloadable Actions artifacts. The issue inventory contained one pull request with no issue comments, review comments or reviews.
- The Windows ZIP, wheel, source archive and checksum manifest matched published digests. The wheel and source include 12 committed package modules. The native ZIP had 223 reviewed paths. A byte-level scan checked native members and embedded FileLocator code for the local build directory and profile path. The application executable was unsigned.
- The default branch ruleset requires pull requests and the FileLocator CI gate and disallows ref deletion and force-push. No bypass actor is configured. Dependabot security updates, secret scanning, push protection, private vulnerability reporting, and SHA pinning are enabled. Ordinary workflows have read-only default permissions.

**Outcome** · No confirmed sensitive exposure in the inspected material. Two unavailable historical logs limit coverage.

RC1 displayed an empty preview until manual selection and reported zero matches even when coverage was incomplete. The unsigned portable requires manual extraction and external OCR setup. The R0–R5 report needed a pointer to later R6 checks.

Source review identified gaps in export redaction and session cleanup. Export could include complete paths and warning strings. Shutdown could end while a parser thread was still cleaning up. OCR tool output and cache sidecar handling needed clearer bounds and errors. R7 addresses these in the desktop, exporter, OCR tools and cache handling.

Resource controls limit malformed document impact. Parser workers inherit the current user’s privileges. Discovery checks reduce link and reparse risks. Local filesystem changes between checks and opens remain a residual limitation. [Threat model](../../THREAT_MODEL.md)
