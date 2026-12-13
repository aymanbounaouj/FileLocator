"""Render the local product site using a verified, published release profile."""
import argparse
from html import escape
import json
from pathlib import Path
import re
from runpy import run_path
from shutil import copyfile
from string import Template

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
LANGUAGES = {"en": "English", "fr": "Français", "ar": "العربية"}


def render(output, published_source=None):
    profile = json.loads((SITE / "preview.json").read_text(encoding="utf-8"))
    identity = run_path(str(ROOT / "filelocator/identity.py"))
    template = Template((SITE / "index.html").read_text(encoding="utf-8"))
    content = json.loads((SITE / "copy.json").read_text(encoding="utf-8"))
    if published_source:
        if not re.fullmatch(r"[a-f0-9]{40}", published_source):
            raise ValueError("The published source must be a full Git commit SHA")
        profile.update(
            owner=identity["REPOSITORY_OWNER"], slug=identity["REPOSITORY_SLUG"],
            tag=identity["GIT_TAG"], artifactPrefix=identity["RELEASE_ARTIFACT_PREFIX"],
            downloadVersion=identity["__version__"], sourceSha=published_source,
        )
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
            "download_info": content[language]["published_download_info" if published_source else "download_info"],
            "updates_description": content[language]["published_updates" if published_source else "updates_description"],
            "robots": "index, follow" if published_source else "noindex, nofollow",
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
    parser.add_argument("--published-source", help="Exact source commit of the verified public prerelease")
    options = parser.parse_args()
    render(options.output.resolve(), options.published_source)
