# Protected release publication

See the [protected migration plan](PROTECTED_MIGRATION.md) for the repository rename, exact-commit gates, historical integrity checks and recorded owner hold.

Dossavio 0.4 Release Candidate 1 uses `v0.4.0-rc.1` and `0.4.0rc1`. Record the exact reviewed commit, mandatory CI and CodeQL, native package verification and owner approval. Keep previous releases and their artifacts intact. The recommended download is `Dossavio-0.4.0rc1-windows-x86_64-setup.exe`. The portable alternative is `Dossavio-0.4.0rc1-windows-x86_64.zip`.

Use **Dossavio 1.0** with tag `v1.0.0`, package `1.0.0` and title **Dossavio 1.0 — Official Release** after stable acceptance and explicit approval.

## Historical FileLocator 0.3 publication plan

*Release Candidate 2*

Owner approval is required before the protected merge or publication. The current work prepares the dedicated PDF reliability draft PR and its exact candidate artifacts.

| Surface | Candidate identity |
| --- | --- |
| Product display | FileLocator 0.3 |
| Release status | Release Candidate 2 |
| GitHub prerelease title | FileLocator 0.3 — Release Candidate 2 |
| Git tag | `v0.3.0-rc.2` |
| Python version | `0.3.0rc2` |
| Windows primary download | `FileLocator-0.3.0rc2-windows-x86_64-setup.exe` |
| Windows alternative | `FileLocator-0.3.0rc2-windows-x86_64.zip` |

1. Confirm the approved head of the dedicated PDF reliability draft PR, review its diff and resolve all required review threads. Verify the current base, the strict **FileLocator CI gate**, CodeQL, and exact-head package verification.
2. Merge the approved head through GitHub’s protected pull-request workflow. Verify the resulting main commit and its CI. Rebuild from that exact commit, even if a review build exists for the PR head.
3. Verify each package, including the Windows installer lifecycle, the portable archive, the Python metadata, and the platform SBOMs. Generate a single `SHA256SUMS.txt` for the public asset set and verify the attestations for the exact release commit.
4. After the required checks and approval, tag the verified commit and create a GitHub prerelease with the title above and the approved [release notes](RELEASE_NOTES.md). List the installer first, disclose the unsigned Windows status, and link the portable alternative. Download the published files and independently verify their SHA-256 values and provenance.

The next stable naming is **FileLocator 1.0**, Git tag `v1.0.0`, Python version `1.0.0`, and release title **FileLocator 1.0 — Official Release**. Apply it only after the stable gates pass and the owner explicitly approves publication.
