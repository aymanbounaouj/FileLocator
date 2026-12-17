"""Build the static multilingual Kezunor site without external runtime dependencies."""
import argparse
from html import escape
import json
from pathlib import Path
from posixpath import relpath
from shutil import copyfile
from string import Template

from catalog import COMMIT, ORIGIN, WEBSITE, channels, download_base, load_inventory, require

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
LANGUAGES = {"en": "English", "fr": "Français", "ar": "العربية"}
PAGES = ("home", "features", "downloads", "releases", "changelog", "updates", "documentation",
         "installation", "security", "privacy", "troubleshooting", "support", "about")
PRIMARY = ("features", "downloads", "releases", "documentation", "security")
STORE_URL = "https://apps.microsoft.com/detail/9NXFVBZXWBR2"
MEDIA = {"site.css": SITE / "site.css", "theme.js": SITE / "theme.js",
         "desktop.png": ROOT / "docs/images/kezunor-search.png",
         "desktop-ar.png": ROOT / "docs/images/kezunor-arabic.png",
         "mark.png": ROOT / "filelocator/icon.png",
         **{f"microsoft-store-{locale}.svg": SITE / f"microsoft-store-{locale}.svg" for locale in LANGUAGES}}


def route(locale, page):
    parts = ([locale] if locale != "en" else []) + ([page] if page != "home" else [])
    return "/".join(parts + ["index.html"])


def link(label, target, classes=""):
    return f'<a class="{escape(classes)}" href="{escape(target, quote=True)}">{escape(label)}</a>'


def store_badge(locale, text, relative_asset):
    image = relative_asset(f"microsoft-store-{locale}.svg")
    alt = escape(text["store_alt"], quote=True)
    return (f'<a class="store-badge" href="{STORE_URL}">'
            f'<img src="{image}" width="161" height="44" alt="{alt}"></a>')


def release_status(row, text):
    return text["preview" if row["prerelease"] else "stable"]


def release_href(row):
    return f"{ORIGIN}/releases/tag/{row['tag']}"


def versions(row):
    return next((asset["name"].split("-")[1] for asset in row["assets"] if asset["name"].endswith("-setup.exe")), row["tag"][1:])


def readable_size(size):
    unit = 1024 * 1024
    return f"{size / unit:,.1f} MiB" if size >= unit else f"{size / 1024:,.1f} KiB"


def asset_line(asset, row, text, label, signature):
    name = escape(asset["name"])
    digest = escape(asset["digest"].removeprefix("sha256:"))
    url = download_base(row["tag"]) + name
    return (
        f'<li class="asset"><div class="asset-main"><div><strong>{escape(label)}</strong>'
        f'<small><bdi dir="ltr">{name} · {readable_size(asset["size"])}</bdi></small></div>'
        f'{link(text["download"] + " · " + label, url, "button outline")}</div>'
        f'<details class="verification"><summary>{escape(text["integrity"])}</summary>'
        f'<p>{escape(signature)} · <bdi dir="ltr">{asset["size"]:,} bytes</bdi></p>'
        f'<code dir="ltr">{digest}</code></details></li>'
    )


def primary_downloads(row, text, signing_url, badge):
    packages = (
        ("windows", (("-setup.exe", "installer"), ("-windows-x86_64.zip", "portable"))),
        ("macos", (("-macos-arm64.tar.gz", "desktop"),)),
        ("linux", (("-linux-x86_64.tar.gz", "desktop"),)),
        ("python", ((".whl", "wheel"), (f"{versions(row)}.tar.gz", "source"))),
    )
    nav = "".join(link(text[key], f"#{key}") for key, _ in packages)
    parts = [f'<nav class="jump" aria-label="{escape(text["platform_filter"])}">{nav}</nav>']
    for platform, choices in packages:
        lines = []
        if platform == "windows":
            lines.append(
                f'<li class="asset"><div class="asset-main"><div><strong>{escape(text["store_recommended"])}</strong>'
                f'<small>{escape(text["store_details"])}</small></div>{badge}</div></li>'
            )
        for suffix, label in choices:
            asset, = (item for item in row["assets"] if item["name"].endswith(suffix))
            signature = text[{"windows": "unsigned", "python": "python_status"}.get(platform, "native_status")]
            lines.append(asset_line(asset, row, text, text[label], signature))
        parts.append(f'<section id="{platform}" class="package-group"><div class="package-heading">'
                     f'<h2>{escape(text[platform])}</h2><p>{escape(text[platform + "_req"])}</p></div>'
                     f'<ul class="assets">{"".join(lines)}</ul></section>')
    manifest = link(text["checksums"], download_base(row["tag"]) + "SHA256SUMS.txt")
    sboms = [
        link(text[platform] + " SBOM", download_base(row["tag"]) + asset["name"])
        for platform, suffix in (("windows", "windows-x86_64"), ("linux", "linux-x86_64"), ("macos", "macos-arm64"))
        for asset in row["assets"] if asset["name"].startswith("SBOM-") and asset["name"].endswith(suffix + ".cdx.json")
    ]
    return "".join(parts) + '<div class="related">' + " · ".join([
        link(text["notes"], release_href(row)), manifest, *sboms, link(text["signing"], signing_url)
    ]) + '</div>'


def release_card(row, text, show_assets=False):
    status = release_status(row, text)
    heading = f'<h3>{escape(row["title"])}</h3>'
    summary = f'<p class="release-meta">{escape(status)} · <bdi>{escape(row["date"][:10])} · {escape(row["tag"])}</bdi></p>'
    commit = f'{ORIGIN}/tree/{row["commit"]}'
    summary += f'<p>{link(text["notes"], release_href(row))} · {link(text["github"], commit)}</p>'
    if show_assets:
        lines = []
        for item in row["assets"]:
            name = item["name"]
            url = download_base(row["tag"]) + name
            lines.append(f'<li>{link(name, url)} <bdi>{readable_size(item["size"])}</bdi>'
                         f'<code dir="ltr">{escape(item["digest"].removeprefix("sha256:"))}</code></li>')
        summary += f'<details><summary>{escape(text["archived_assets"])}</summary><ul class="archived">{"".join(lines)}</ul></details>'
    return f'<article class="release-item">{heading}{summary}</article>'


def release_center(releases, text, signing_url):
    stable, preview = channels(releases)
    stable_content = release_card(stable, text) if stable else f'<p>{escape(text["no_stable"])}</p>'
    archive = "".join(release_card(row, text, show_assets=True) for row in releases if row not in (stable, preview))
    preview_content = release_card(preview, text) if preview else ""
    return (f'<section class="release-channels"><div><h2>{escape(text["stable"])}</h2>{stable_content}</div>'
            f'<div><h2>{escape(text["preview"])}</h2>{preview_content}</div></section>'
            f'<section id="archive" class="read-section"><h2>{escape(text["archive"])}</h2>'
            f'<p>{escape(text["archived_intro"])}</p>{archive}</section>'
            f'<p class="related">{link(text["signing"], signing_url)}</p>')


def page_content(page, locale, locale_data, releases, to, relative_asset, guide_source):
    text = locale_data["ui"]
    labels = locale_data["nav"]
    stable, preview = channels(releases)
    current = stable or preview
    require(current is not None, "No Kezunor download candidates")
    signing_url = f"{ORIGIN}/blob/{guide_source}/docs/CODE_SIGNING.md"
    tag = escape(current["tag"])
    if page == "home":
        lead = locale_data["lead"][page].split("\n", 1)
        screen = "desktop-ar.png" if locale == "ar" else "desktop.png"
        hero = (
            f'<section class="hero wrap"><div class="hero-copy"><p class="eyebrow">{escape(text["tagline"])}</p>'
            f'<h1>{escape(lead[0])}<em>{escape(lead[1])}</em></h1>'
            f'<p class="intro">{escape(locale_data["intro"][page])}</p><div class="actions">'
            f'{link(text["get"], to("downloads"), "button primary")}{store_badge(locale, text, relative_asset)}'
            f'{link(text["explore"], to("features"), "quiet")}</div>'
            f'<a class="release-note" href="{to("releases")}"><span aria-hidden="true"></span>{escape(release_status(current,text))}'
            f' <bdi>{tag}</bdi></a></div>'
            f'<figure class="desktop"><img src="{relative_asset(screen)}" alt="{escape(text["image_alt"], quote=True)}">'
            f'<figcaption>{escape(text["image_alt"])}</figcaption></figure></section>'
        )
        home_rows = "".join(
            f'<li><span><strong>{escape(text[platform])}</strong>'
            f'<small>{escape(text["store_recommended"] if platform == "windows" else text[platform+"_req"])}</small></span>'
            f'{link(text["download"] + " · " + text[platform],to("downloads")+"#"+platform,"quiet")}</li>'
            for platform in ("windows","macos","linux")
        )
        adjacent = "".join(link(labels[key], to(key)) for key in ("security","changelog","updates","documentation"))
        return (hero + f'<section class="home-download wrap"><header><h2>{escape(labels["downloads"])}</h2>'
                f'<p>{escape(release_status(current,text))} · <bdi>{tag}</bdi></p></header><ul>{home_rows}</ul></section>'
                f'<nav class="portal-links wrap" aria-label="{escape(labels["documentation"])}">{adjacent}{link(text["signing"], signing_url)}</nav>')

    lead = f'<header class="page-title"><h1>{escape(locale_data["lead"][page])}</h1><p>{escape(locale_data["intro"][page])}</p></header>'
    if page == "downloads":
        hint = (f'<p class="chosen-release"><bdi>GitHub</bdi> · <strong>{escape(release_status(current,text))}</strong>'
                f' <bdi>{tag}</bdi> · <bdi>{escape(current["date"][:10])}</bdi></p>')
        body = hint + primary_downloads(current, text, signing_url, store_badge(locale, text, relative_asset))
    elif page == "releases":
        body = release_center(releases, text, signing_url)
    else:
        body = '<div class="reading">'
        for heading, paragraph, guide in locale_data["content"][page]:
            label = text["signing"] if guide == "docs/CODE_SIGNING.md" else labels["documentation"]
            body += (f'<section><h2>{escape(heading)}</h2><p>{escape(paragraph)}</p>'
                     f'{link(label, f"{ORIGIN}/blob/{guide_source}/{guide}", "quiet")}</section>')
        body += '</div>'
        if page == "features":
            screen = "desktop-ar.png" if locale == "ar" else "desktop.png"
            body += (f'<figure class="feature-shot"><img src="{relative_asset(screen)}" alt="{escape(text["image_alt"],quote=True)}">'
                     f'<figcaption>{escape(text["image_alt"])}</figcaption></figure>')
        if page in ("installation", "updates"):
            body += link(labels["downloads"], to("downloads"), "button primary")
    return f'<div class="wrap page">{lead}{body}</div>'


def build(output, *, website_source=None, published=False):
    require(not output.exists() or output.is_dir() and not any(output.iterdir()), "Website output must be an empty directory")
    require(not published or isinstance(website_source, str) and COMMIT.fullmatch(website_source), "Published render requires an exact website source")
    releases = load_inventory()
    stable, preview = channels(releases)
    selected = stable or preview
    require(selected is not None, "No Kezunor download candidates")
    guides = website_source or selected["commit"]
    locales = json.loads((SITE / "copy.json").read_text(encoding="utf-8-sig"))
    template = Template((SITE / "index.html").read_text(encoding="utf-8-sig"))
    output.mkdir(parents=True, exist_ok=True)
    (output / ".nojekyll").touch()
    for name, source in MEDIA.items():
        copyfile(source, output / name)
    for locale, language in LANGUAGES.items():
        labels, text = locales[locale]["nav"], locales[locale]["ui"]
        for page in PAGES:
            relative = route(locale, page)
            parent = str(Path(relative).parent).replace("\\", "/")
            def to(target, language=locale):
                return relpath(route(language, target), parent)
            def asset(name):
                return relpath(name, parent)
            nav = "".join(f'<a href="{to(item)}"{" aria-current=page" if item==page else ""}>{escape(labels[item])}</a>' for item in PRIMARY)
            language_nav = "".join(
                f'<a href="{to(page, key)}" hreflang="{key}" lang="{key}" dir="{"rtl" if key=="ar" else "ltr"}"'
                f'{" aria-current=page" if locale==key else ""}>{escape(label)}</a>' for key,label in LANGUAGES.items()
            )
            canonical = WEBSITE + relative.removesuffix("index.html")
            fields = {"lang": locale, "direction": "rtl" if locale == "ar" else "ltr", "robots": "index, follow" if published else "noindex, nofollow",
                      "title": f'{labels[page]} · Kezunor' if page != "home" else "Kezunor", "description": locales[locale]["intro"][page],
                      "canonical": canonical, "css": asset("site.css"), "js": asset("theme.js"), "mark": asset("mark.png"),
                      "home": to("home"), "repository": ORIGIN, **text}
            escaped = {name: escape(value, quote=True) for name,value in fields.items()}
            escaped.update(nav=nav, lang_nav=language_nav, content=page_content(page, locale, locales[locale], releases, to, asset, guides),
                           footer="".join(link(labels[item], to(item)) for item in PAGES if item != "home"))
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(template.substitute(escaped), encoding="utf-8", newline="\n")
    expected = {*MEDIA, ".nojekyll", *(route(locale, page) for locale in LANGUAGES for page in PAGES)}
    require({path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file()} == expected,
            "Website output inventory differs from the allowlist")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--website-source")
    parser.add_argument("--published", action="store_true")
    options = parser.parse_args()
    build(options.output, website_source=options.website_source, published=options.published)
