# Kezunor static website

Run `python website/build.py dist/website-preview` from the repository root. Open `dist/website-preview/index.html` or serve it with `python -m http.server 8765 --bind 127.0.0.1 --directory dist/website-preview`.

The site renders English, French and RTL Arabic from a shared template using genuine synthetic-data screenshots, local assets and system fonts. Navigation and downloads work without JavaScript. The theme switch stores only the local appearance setting. The default preview points to the historical FileLocator RC2 downloads and carries a noindex directive.

The **Deploy Kezunor website** workflow accepts only the verified, published Kezunor tag on protected main. It checks the repository ID, tag commit, prerelease identity, SHA-256 metadata and canonical release asset links before rendering all locales. Independently verify the released bytes and attestations before dispatch, then verify the HTTPS Pages deployment. [Protected transition](../docs/PROTECTED_MIGRATION.md) · [Release verification](../docs/RELEASE_VERIFICATION.md)
