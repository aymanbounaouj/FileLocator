# Protected Kezunor transition

Current public repository `aymanbounaouj/FileLocator`, permanent ID `1493157359`. Intended slug `aymanbounaouj/Kezunor`. Technical implementation is approved. Exact candidate acceptance, merge, rename, release and website publication have separate owner gates.

1. Build a clean review branch from protected main with the update checker integrated once. Preserve historical drafts and releases. Review naming evidence and keep public work on hold if a material conflict appears.
2. Obtain owner approval of the exact review head. Require CI, CodeQL, privacy, license and native evidence. Merge through repository protections after the exact-head approval. Verify the resulting commit, post-merge CI and CodeQL.
3. Under separate rename approval, rename the existing repository. Verify its numeric ID, owner, default branch, protected ruleset, settings, historic stars, forks, release assets, issues and PRs. Keep old redirects available by leaving the old namespace unused. [GitHub rename behavior](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository)
4. Check redirects and original RC2 download hashes. Run `python scripts/verify_update_discovery.py --expect-slug Kezunor` before publishing the transition release. Until rename, use `--expect-slug FileLocator`. Verify Stable and Preview against the appropriate inventories after publication.
5. Rebuild on protected main after the rename. Verify exact source, native smokes and rollback, fresh digests, SBOMs, notices and attestations. Obtain the prerelease publication approval for `v0.4.0-rc.1` and verify the published downloads independently.
6. With website approval, use the verified Kezunor release inventory to update the static site profile and check the final Pages URL, locales, accessibility and download links. [Website build](../website/README.md)

## Proposed GitHub presentation

**Description** · Private desktop and command-line document search with precise match locations and optional on-device OCR.

**Topics** · `desktop-application`, `document-search`, `offline`, `privacy`, `pdf`, `ocr`, `unicode`, `qt`, `python`, `tkinter`.

[Social preview](images/kezunor-social.png) · [Desktop demo](DEMO.md)
