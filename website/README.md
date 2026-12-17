# Kezunor product site

Run the local preview from the repository root.

~~~sh
python website/build.py dist/website-preview
python -m http.server 8765 --bind 127.0.0.1 --directory dist/website-preview
~~~

Open http://127.0.0.1:8765/. English, French and right-to-left Arabic each have 13 pages. The preview uses the reviewed current release catalog and sets noindex. Navigation and download links work without JavaScript. Theme preference is stored in the browser. The site uses no analytics, external fonts or third-party runtime libraries.

The Microsoft Store badge links directly to the [public product page](https://apps.microsoft.com/detail/9NXFVBZXWBR2). The site serves Microsoft's original [English](https://get.microsoft.com/images/en-us%20dark.svg), [French](https://get.microsoft.com/images/fr%20dark.svg) and [Arabic](https://get.microsoft.com/images/ar%20dark.svg) assets locally. Use the [Microsoft badge guidelines](https://download.microsoft.com/download/0/7/D/07DF43D4-B1A8-4D38-BC02-4903BB36CEE8/Microsoft_Store_Badge_Guidelines.pdf) when changing placement.

## Update or deploy

1. Update the copy and layout through a pull request. Update releases.json only when reviewing a public release inventory change. Preserve the historical entries and digests.
2. Check the rendered locales, internal links and downloads. Run the catalog tests.
3. After owner approval, merge through protected main and wait for the required CI gate. Run **Deploy Kezunor website** on main with the exact full protected website-source SHA.
4. Verify the deployed locales and URLs over HTTPS. Record the website source SHA and the software tag and commit separately.

Pages requires the canonical repository ID and protected main. It verifies the required CI result, tags, commit ancestry, metadata, canonical asset URLs, SHA-256 of current release bytes, the manifest and GitHub attestations. A documentation-only commit can update the site while all downloads continue to resolve to the exact reviewed release tag. The deploy job rechecks main and is scoped to the existing github-pages environment.

[Release verification](../docs/RELEASE_VERIFICATION.md) · [Protected migration](../docs/PROTECTED_MIGRATION.md)
