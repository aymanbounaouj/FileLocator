"""Render the local product site using a verified, published release profile."""
import argparse
from html import escape
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
from string import Template

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
LANGUAGES = {"en": "English", "fr": "Français", "ar": "العربية"}


def render(output):
    profile = json.loads((SITE / "preview.json").read_text(encoding="utf-8"))
    identity = run_path(str(ROOT / "filelocator/identity.py"))
    template = Template((SITE / "index.html").read_text(encoding="utf-8"))
    content = json.loads((SITE / "copy.json").read_text(encoding="utf-8"))
    repository = f"https://github.com/{profile['owner']}/{profile['slug']}"
    downloads = f"{repository}/releases/download/{profile['tag']}"
    artifact = f"{profile['artifactPrefix']}-{profile['downloadVersion']}"
    assets = {
        "setup": f"{downloads}/{artifact}-windows-x86_64-setup.exe",
        "portable_url": f"{downloads}/{artifact}-windows-x86_64.zip",
        "linux": f"{downloads}/{artifact}-linux-x86_64.tar.gz",
        "mac": f"{downloads}/{artifact}-macos-arm64.tar.gz",
        "checksums": f"{downloads}/SHA256SUMS.txt",
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / ".nojekyll").touch()
    for filename in ("site.css", "theme.js"):
        copyfile(SITE / filename, output / filename)
    for key, filename in (("screenshot", "desktop.png"), ("icon", "mark.png")):
        copyfile(ROOT / profile[key], output / filename)
    for language in LANGUAGES:
        target = output if language == "en" else output / language
        target.mkdir(exist_ok=True)
        base = "." if language == "en" else ".."
        variables = {
            **profile, **content[language], **assets,
            "product": identity["PRODUCT_NAME"], "creator": identity["AUTHOR"],
            "displayVersion": identity["DISPLAY_VERSION"], "candidate": identity["RELEASE_CANDIDATE"],
            "tagline": identity["TAGLINE"], "base": base, "language": language,
            "direction": "rtl" if language == "ar" else "ltr",
            "docs": f"{repository}/blob/{profile['sourceSha']}",
            "repository": repository,
            "release": f"{repository}/releases/tag/{profile['tag']}",
        }
        links = []
        for code, label in LANGUAGES.items():
            relative = "index.html" if code == "en" else f"{code}/index.html"
            active = ' aria-current="page"' if code == language else ""
            direction = ' dir="rtl"' if code == "ar" else ' dir="ltr"'
            links.append(f'<a href="{base}/{relative}" lang="{code}" hreflang="{code}"{direction}{active}>{label}</a>')
        values = {key: escape(str(value), quote=True) for key, value in variables.items()}
        values["language_links"] = "\n          ".join(links)
        (target / "index.html").write_text(template.substitute(values), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output.resolve())
