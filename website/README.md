# Product website preview

Run `python website/build.py dist/website-preview` from the repository root. Open `dist/website-preview/index.html` or serve the output with `python -m http.server 8765 --bind 127.0.0.1 --directory dist/website-preview`.

The preview uses the published FileLocator RC2 inventory and existing synthetic desktop artwork. Language is available without JavaScript in English, French and Arabic. The theme switch stores only the theme choice in the browser. All renders use system fonts, local assets and direct links to the official GitHub repository. The preview carries a noindex tag.

When a new public identity and release are approved, update the site profile and provide genuine screenshots and the verified release tag and package inventory. Keep historical download paths unchanged. The shared layout, colors and translations can be updated independently of the desktop or installer.
