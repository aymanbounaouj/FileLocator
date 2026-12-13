# Protected repository migration

Status **HOLD**. The owner requested human registry review before public migration. The source candidate remains [draft PR #7](https://github.com/aymanbounaouj/FileLocator/pull/7) at `f0d14a5cb8ceffd739f89b613ca40c27a860869b`. Current protected main is `8135e854263bb934332a8e8e5d7d76a6cf70ee44`. The repository ID is `1493157359`. [Brand evidence](BRAND_SCREENING.md)

1. Resolve the registry lead and record the owner’s brand decision. Obtain separate approval of the exact reviewed PR head and separate authority for the rename. A change to the head requires current checks and a new exact-head approval.
2. Confirm PR #7 ancestry, required checks, resolved discussions and up-to-date base. Merge through the existing protected FileLocator workflow with the exact approved head. Preserve the protections and the `FileLocator CI gate` context.
3. Verify the merged tree and record the exact main commit. Wait for post-merge CI and CodeQL to finish successfully. Check that the native workflow uses repository ID `1493157359`, owner `aymanbounaouj`, an allowed ref, and a green check on the requested source SHA. The protected workflow currently on main still relies on the old slug.
4. With separate rename approval, rename the existing repository to `aymanbounaouj/Dossavio`. Verify the numeric ID, owner, visibility, main commit, ruleset, security settings, existing issues and PRs, tags, releases, asset IDs and hashes. Reserve the old namespace for GitHub redirects. [GitHub rename behavior](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository)
5. Update local Git remotes and canonical public-facing references. If presentation changes land separately, protect and verify their actual merge commit too. Verify old repo, issue, PR, release and asset URLs. Recheck historical manifests and verify historical provenance using the workflow identity with which the old assets were built.
6. Run `python scripts/verify_update_discovery.py --expect-slug Dossavio` from the separately reviewed presentation checkout before publishing new builds. The smoke checks the real ID endpoint and existing RC2 metadata on Preview, Stable exclusion, the new canonical release URL, and all supported platforms. Run with `--expect-slug FileLocator` before the rename. The probe creates no releases or tags.
7. Dispatch fresh hosted native builds from the exact final protected main commit under the new name. Confirm Windows install, repair, upgrade, uninstall and rollback, Ubuntu and macOS smoke tests, SBOMs, exact-source attestations and new SHA-256 manifests. Re-download the assets independently and verify them.
8. Close PR #6 as superseded only after the combined PR is merged and verified. Its exact head `58725fefe20fadcd5a125c835a17fb947e1e023f` is an ancestor of #7. The newer PR adds the one-time preferences migration, brand-neutral repository discovery and historical/native asset naming checks.
9. Obtain separate release authorization, then stage the full asset set and release notes. Use the prerelease gate for `v0.4.0-rc.1`. Windows packages are unsigned. Hashes verify integrity, while provenance verifies build identity. Smoke-test and compare the downloads again after any approved publication.

## Repository presentation

Use the approved description and topics with the social card after the rename approval.

**Description** · Local desktop and command-line search for documents, with precise match locations and optional on-device OCR.

**Topics** · `desktop-application`, `document-search`, `offline`, `privacy`, `pdf`, `OCR`, `unicode`, `qt`, `python`, `tkinter`

[Social preview](images/dossavio-social.png) · [Demo and transcript](DEMO.md) · [GitHub social image setup](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview)

## Tag and release protections

The existing active ruleset covers main with no bypass actors, no deletion or non-fast-forward changes, and the required `FileLocator CI gate`. The repository ruleset list had no active tag ruleset and release immutability was disabled. Consider a separately approved release-tag update/deletion rule and immutable releases after rehearsing draft asset upload, verification and recovery on a disposable repository. Preserve the protected check name and existing main rules. Treat historical releases as existing assets requiring continued integrity verification. [Immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
