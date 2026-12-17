"""Regression coverage for Pages release verification and offline rendering."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys

import pytest

from website import catalog

SOURCE = "d" * 40
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def state():
    rows = catalog.load_inventory()
    current = next(row for row in rows if not row["legacy"])
    repo = {"id": catalog.REPO_ID, "full_name": catalog.REPO, "default_branch": "main", "private": False}
    main = {"commit": {"sha": SOURCE}, "protected": True}
    check = {"check_runs": [{"head_sha": SOURCE, "app": {"slug": "github-actions"}, "conclusion": "success"}]}
    releases = [{
        "tag_name": row["tag"], "id": row["id"], "name": row["title"], "draft": False,
        "prerelease": row["prerelease"], "published_at": row["date"],
        "html_url": f"{catalog.ORIGIN}/releases/tag/{row['tag']}",
        "assets": [dict(asset, state="uploaded", browser_download_url=catalog.download_base(row["tag"]) + asset["name"])
                   for asset in row["assets"]],
    } for row in rows]
    releases.append({"draft": True})
    paths = {f"repositories/{catalog.REPO_ID}": repo}
    prefix = f"repos/{catalog.REPO}/"
    paths[prefix + "branches/main"] = main
    paths[prefix + f"commits/{SOURCE}/check-runs?check_name=FileLocator%20CI%20gate&filter=latest"] = check
    paths[prefix + "releases?per_page=100"] = releases
    refs = {}
    for row in rows:
        refs[row["tag"]] = {"object": {"type": "commit", "sha": row["commit"]}}
        paths[prefix + "git/ref/tags/" + row["tag"]] = refs[row["tag"]]
    return rows, current, repo, main, check, releases, refs, paths


def verify(state, source=SOURCE, ancestor=None):
    rows, _, *_, paths = state
    release_sources = {row["commit"] for row in rows if not row["legacy"]}
    catalog.verify_inventory(source, rows, api=lambda route, **options: paths[route],
                             ancestor=ancestor or (lambda release, site: release in release_sources and site == SOURCE))


def test_documentation_only_website_commit_and_legacy_releases(state):
    rows, current, *_ = state
    assert current["commit"] != SOURCE
    assert len([row for row in rows if row["legacy"]]) == 3
    verify(state)


@pytest.mark.parametrize(("scenario", "error"), [
    ("repo", "repository identity"), ("branch", "current protected main"),
    ("check", "required verified CI"), ("missing", "asset inventory"),
    ("extra", "asset inventory"), ("checksum", "asset metadata"),
    ("origin", "asset metadata"), ("draft", "catalog changed"),
    ("tag", "tag commit differs"), ("unrelated", "outside protected website history"),
])
def test_refuse_invalid_public_or_website_state(state, scenario, error):
    _, current, repo, main, check, releases, refs, _ = state
    release = next(row for row in releases if row.get("tag_name") == current["tag"])
    assets = release["assets"]
    match scenario:
        case "repo": repo["id"] = 1
        case "branch": main["protected"] = False
        case "check": check["check_runs"][0]["conclusion"] = "failure"
        case "missing": assets.pop()
        case "extra": assets.append(dict(assets[0], name="unreviewed.exe"))
        case "checksum": assets[0]["digest"] = "sha256:" + "0" * 64
        case "origin": assets[0]["browser_download_url"] = "https://example.org/fake.exe"
        case "draft": release["draft"] = True
        case "tag": refs[current["tag"]]["object"]["sha"] = "f" * 40
    ancestor = (lambda release, site: False) if scenario == "unrelated" else None
    with pytest.raises(catalog.VerificationError, match=error):
        verify(state, ancestor=ancestor)


@pytest.mark.parametrize("tag", ["v0.4", "v0.4.0rc1", "v0.4.0-rc.01", "v0.4.0-rc.1/../other", "v０.4.0"])
def test_refuse_invalid_release_tags(tag):
    with pytest.raises(catalog.VerificationError, match="Invalid release tag"):
        catalog.download_base(tag)


def test_select_stable_and_preview_without_legacy_fallback(state):
    rows, current, *_ = state
    assert catalog.channels(rows) == (None, current)
    stable = dict(deepcopy(current), tag="v0.4.0", prerelease=False)
    assert catalog.channels([stable, *rows]) == (stable, current)


def test_preview_pages_render_current_release_and_keep_noindex(tmp_path):
    location = tmp_path / "portal"
    subprocess.run([sys.executable, "website/build.py", str(location)], cwd=ROOT, check=True)
    assert len(list(location.rglob("*.html"))) == 39
    home = (location / "index.html").read_text(encoding="utf-8")
    downloads = (location / "downloads" / "index.html").read_text(encoding="utf-8")
    releases = (location / "releases" / "index.html").read_text(encoding="utf-8")
    rows = catalog.load_inventory()
    _, preview = catalog.channels(rows)
    download_base = catalog.download_base(preview["tag"])
    assert "noindex" in home and "0.4" in home and 'href="downloads/index.html#windows"' in home
    for name in catalog.required_assets(preview["tag"]):
        assert download_base + name in downloads
    assert "SHA-256" in downloads
    archive = releases.split('id="archive"', 1)[1]
    for row in rows:
        assert (catalog.download_base(row["tag"]) in archive) is (row != preview)
    assert 'dir="rtl"' in (location / "ar" / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize(("locale", "alt", "recommended"), [
    ("en", "Get Kezunor from the Microsoft Store", "Microsoft Store (recommended)"),
    ("fr", "Obtenir Kezunor sur le Microsoft Store", "Microsoft Store (recommandé)"),
    ("ar", "احصل على Kezunor من متجر Microsoft", "متجر Microsoft (الخيار الموصى به)"),
])
def test_store_badges_recommend_the_store_and_render_offline(tmp_path, locale, alt, recommended):
    location = tmp_path / "portal"
    subprocess.run([sys.executable, "website/build.py", str(location)], cwd=ROOT, check=True)
    localized = location if locale == "en" else location / locale
    image = f"microsoft-store-{locale}.svg"
    assert (location / image).read_bytes() == (ROOT / "website" / image).read_bytes()
    href = '<a class="store-badge" href="https://apps.microsoft.com/detail/9NXFVBZXWBR2">'
    home, downloads = localized / "index.html", localized / "downloads" / "index.html"
    for page in (home, downloads):
        markup = page.read_text(encoding="utf-8")
        relative_image = "../" * len(page.parent.relative_to(location).parts) + image
        assert f'{href}<img src="{relative_image}" width="161" height="44" alt="{alt}"></a>' in markup
        assert recommended in markup
        assert "get.microsoft.com" not in markup
    windows = downloads.read_text(encoding="utf-8").split('id="windows"', 1)[1].split("</section>", 1)[0]
    assert windows.index(href) < windows.index("-windows-x86_64-setup.exe")


@pytest.mark.parametrize(("locale", "label"), [("fr", "Politique de signature du code"), ("ar", "سياسة توقيع البرمجيات")])
def test_signing_policy_link_is_localized_across_the_release_portal(tmp_path, locale, label):
    location = tmp_path / "portal"
    subprocess.run([sys.executable, "website/build.py", str(location)], cwd=ROOT, check=True)
    for page in ("", "downloads", "releases"):
        markup = (location / locale / page / "index.html").read_text(encoding="utf-8")
        assert "docs/CODE_SIGNING.md" in markup and label in markup
