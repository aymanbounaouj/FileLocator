# Kezunor static website

Run `python website/build.py dist/website-preview` from the repository root. Open `dist/website-preview/index.html` or serve it using `python -m http.server 8765 --bind 127.0.0.1 --directory dist/website-preview`.

The site renders English, French and RTL Arabic from a shared template and uses a genuine synthetic-data screenshot, local assets and system fonts. It works without JavaScript for navigation and downloads. The theme switch stores only the local appearance setting. The output includes `.nojekyll` and a noindex directive for candidate review.

The current profile names Kezunor from its central identity module and uses the public FileLocator RC2 asset inventory. After release approval and verification, set the profile’s repository, tag, download version, artifact prefix and source SHA to the published Kezunor release. Update the three download and upgrade notices to match the actual release. Rebuild and verify every destination, then deploy the output as static GitHub Pages files under the separately approved website publication. Review search indexing as part of that publication. [Protected transition](../docs/PROTECTED_MIGRATION.md)
