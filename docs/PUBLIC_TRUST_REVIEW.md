# Public trust review

Reviewed on 14 December 2026 for Kezunor R9.7.1. The public software release remains [Kezunor 0.4 RC1](https://github.com/aymanbounaouj/Kezunor/releases/tag/v0.4.0-rc.1) at fb82b3558b99ff9b05046262b137671646411b5d.

| Scope | Result |
| --- | --- |
| Reachable Git history at audit start | Scanned 30 refs, 55 commits and 799 reachable objects, including branches, tags and pull request heads. Gitleaks exited 0. Non-relay commit email matches were GitHub service metadata. Author attribution and history are preserved. |
| Release assets | Independently matched the sizes and SHA-256 digests for 10 Kezunor assets and 24 historical FileLocator assets. Verified current build attestations and the published CycloneDX predicates for the native packages. Historical files and release links remain in the catalog. |
| Build and media metadata | Current screenshots and icons have no EXIF. The ten-second demo has a single video stream and encoder metadata. Dependency license contacts and vendor binary paths can appear in upstream package metadata. Review receipts and content checks remain in the access-controlled local register. |
| GitHub discussions, reviews and CI | Discussions are disabled. Checked the public issue and pull request texts, comments and review bodies available through the API. Reviewed the 143 workflow logs and all 57 Actions archives listed at audit start. Follow-up downloads and nested archive inspection resolved the initial read failures. |
| Main and Pages | Protected main requires the exact FileLocator CI gate and a pull request. The active ruleset has no bypass actors and blocks deletion and non-fast-forward updates. HTTPS is enforced for Pages. Its deployment environment is limited to main. |
| Workflow and dependency security | Default Actions permissions are read-only, Actions cannot approve pull requests and SHA pinning is enforced. The repository uses a committed CodeQL workflow. Dependabot security updates, secret scanning, push protection and private vulnerability reporting are enabled. The API returned zero open Dependabot, secret scanning and code scanning alerts during the review. |
| Maintenance decisions | No active tag ruleset was visible. Release immutability is disabled. Account MFA and the full integration inventory require owner review. There are no repository deploy keys. Any changes to these controls require separate authorization. |
| Trust and privacy limits | Published Windows RC1 binaries are unsigned. The published SBOMs inventory components and do not include a full dependency graph. Document workers run under the current user with parser resource limits. Cache use is opt-in. Update checks send public release requests to GitHub, as described in the privacy policy. |

The production Pages run deployed website commit 280c583c9ec2623f33e6b160c563dcd282596ad4. All 39 pages and their static resources matched the reviewed render byte for byte. The software release retained its separate source commit. [Protected merge](https://github.com/aymanbounaouj/Kezunor/pull/13) · [Pages run](https://github.com/aymanbounaouj/Kezunor/actions/runs/49195451531)

The repository keeps older development records in the developer archive. The portal emits reviewed pages and media only. Its deployment gate checks both the exact protected website source and the published release source, then verifies current download bytes, checksums and trusted build attestations.

[Code signing policy](CODE_SIGNING.md) · [Privacy policy](../PRIVACY.md) · [Threat model](THREAT_MODEL.md) · [Release verification](RELEASE_VERIFICATION.md) · [Developer archive](developer/archive/README.md)

If a confirmed secret exposure is reported, revoke or rotate the affected credential before considering historical remediation. Share only redacted evidence through the private reporting process. [Security reporting](../SECURITY.md)
