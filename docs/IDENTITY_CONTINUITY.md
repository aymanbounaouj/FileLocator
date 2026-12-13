# Product identity and migration

The published product is FileLocator 0.3 Release Candidate 2. The Dossavio migration is suspended pending registry review. The existing drafts and presentation commit preserve the candidate code, artwork and tests.

| Concern | Source and migration rule |
| --- | --- |
| Public display and version | `filelocator/identity.py` owns the desktop display and technical version. The current review checkout retains its archived candidate identity. |
| Python packages and commands | `pyproject.toml` owns package and entry-point metadata. Keep the `filelocator` implementation, existing commands and wheel and source naming conventions. Test clean install, upgrade and removal before choosing a different distribution name. |
| Repository | Numeric ID `1493157359` and owner `aymanbounaouj` pin the update feed. Use the verified live slug for static About and package links. Change it with the separately approved rename. Keep the protected `FileLocator CI gate` check context. |
| Windows installer | Keep the per-user `Software\\FileLocator` registration and uninstall key, installation paths and legacy executable and shortcut paths. The NSIS template receives the display and executable names from the build. |
| Cache and updater settings | Keep storage namespaces, SQLite application ID and schema, opt-in and reset behavior independent of product display text. Preserve the legacy stores and tested rollback. |
| macOS bundle | The bundle ID is explicit. Review upgrade and rollback with the published and proposed IDs before selecting a permanent identifier. The unpublished plist keys and their assertions remain paired. |
| Artifacts | The builder uses an explicit prefix. The updater uses a descending version-to-prefix table and a FileLocator fallback. Coordinate transition boundaries and preserve historical filenames and digests. |
| Website and artwork | The site reads the public release profile and asset choices from `website/preview.json`. Keep the existing brand artwork in Git. Capture authentic, synthetic-data screenshots for an approved future identity. |

## Release sequence

After the owner approves a screened name, agree the identifiers in the table and update the package declarations, application metadata, native workflow globs, descriptions and screenshot assets. Verify wheel and source metadata, exact-commit provenance, native installation and rollback on every supported platform, PDF and OCR regressions, and privacy and updater behavior. Check the repository ID, existing download URLs, protected rules and the live update route before requesting publication approval for the resulting build.

## Independent updater release

Review draft PR #6 under the existing FileLocator identity. It validates that the public repository has the pinned ID and owner and requires FileLocator-prefixed native assets. RC2 requires a manual upgrade. A separately approved FileLocator release could add optional update notifications while naming remains open. When the new prefix changes, offer an explicit FileLocator-prefixed transition release or document a manual upgrade. Verify the path against installed copies of the updater. The checker presents a canonical GitHub release page for the user to open and does not execute installers.
