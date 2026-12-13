"""Update selection and transport policy using deterministic, local responses."""

from http import client
from io import BytesIO
import socket
from threading import Event
from time import monotonic

from packaging.version import Version
import pytest

from filelocator import updates

REPOSITORY = "https://github.com/aymanbounaouj/FileLocator"
WINDOWS = updates.platform_assets("Windows", "AMD64")


def repository(url=REPOSITORY, **changes):
    return {"id": updates.REPOSITORY_ID, "private": False, "html_url": url,
            "full_name": url.removeprefix("https://github.com/"), **changes}


def release(tag, *, url=REPOSITORY, target=WINDOWS, draft=False):
    version = updates.tag_version(tag)
    name, *formats = target
    brand = "Dossavio" if version >= Version("0.4.0rc1") else "FileLocator"
    asset_prefix = f"{brand}-{version}-{name}"
    return {
        "tag_name": tag, "draft": draft, "prerelease": version.is_prerelease,
        "html_url": f"{url}/releases/tag/{tag}", "body": "Release notes",
        "assets": [{"name": asset_prefix + suffix, "state": "uploaded", "size": 4096,
                    "browser_download_url": f"{url}/releases/download/{tag}/{asset_prefix}{suffix}"}
                   for _, suffix in formats],
    }


def check(entries, *, channel="preview", installed="0.3.0rc2", repo=None):
    requests = []

    def fetch(path, cancelled, deadline):
        requests.append(path)
        assert not cancelled()
        assert deadline > monotonic()
        return (repo if repo is not None else repository()) if len(requests) == 1 else entries

    return updates.check_updates(channel, installed=installed, target=WINDOWS, fetch=fetch), requests


@pytest.mark.parametrize(("tag", "installed", "channel", "expected"), [
    ("v0.0.0-alpha.1", "0.0.0a0", "preview", "available"),
    ("v0.3.0-rc.10", "0.3.0rc2", "preview", "available"),
    ("v0.3.0-rc.2", "0.3.0rc2", "preview", "up_to_date"),
    ("v0.3.0-rc.1", "0.3.0rc2", "preview", "up_to_date"),
    ("v0.3.0", "0.3.0rc2", "stable", "available"),
    ("v0.3.0", "0.3.0", "preview", "up_to_date"),
    ("v0.4.0-rc.1", "0.3.0rc2", "stable", "up_to_date"),
    ("v0.4.0-beta.2", "0.4.0a9", "preview", "available"),
    ("v0.4.0-alpha.9", "0.4.0b1", "preview", "up_to_date"),
])
def test_compare_release_and_python_versions(tag, installed, channel, expected):
    result, requests = check([release(tag)], channel=channel, installed=installed)
    assert result.state == expected
    assert requests == [updates.REPOSITORY_API, f"{updates.REPOSITORY_API}/releases?per_page={updates.PAGE_SIZE}&page=1"]


def test_preview_orders_releases_and_ignores_drafts():
    selected, _ = check([release("v1.0.1", draft=True), release("v0.3.1"),
                         release("v0.4.0-rc.2"), release("v0.4.0-rc.10")])
    assert selected.release.version == Version("0.4.0rc10")
    assert [a.kind for a in selected.release.assets] == ["installer", "portable"]


@pytest.mark.parametrize("malformed", ["../v0.4.0", "v0.4.0/../", "v01.4.0", "v0.4.0-rc",
                                      "v0.4.0+unknown", "v202612130001.0.0", "v0.4.0-日.1", None, []])
def test_unsupported_tags_are_ignored(malformed):
    row = release("v1.0.0")
    row["tag_name"] = malformed
    result, _ = check([row, release("v0.4.0")])
    assert str(result.release.version) == "0.4.0"


@pytest.mark.parametrize(("system", "machine", "expected"), [
    ("Linux", "x86_64", "linux-x86_64"), ("Darwin", "aarch64", "macos-arm64"),
    ("Windows", "AMD64", "windows-x86_64"), ("Windows", "ARM64", None),
    ("Linux", "arm64", None), ("Darwin", "x86_64", None),
])
def test_platform_aliases_and_support(system, machine, expected):
    target = updates.platform_assets(system, machine)
    assert (target[0] if target else None) == expected
    if target and expected != "windows-x86_64":
        result, _ = check([release("v1.0.0", target=target)])
        assert result.state == "incompatible"


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "name", "URL", "state", "size"])
def test_incompatible_or_untrusted_assets(mutation):
    entry = release("v1.0.0")
    asset, _ = entry["assets"]
    entry["assets"] = [] if mutation == "missing" else [asset, asset] if mutation == "duplicate" else [asset]
    if mutation == "name":
        asset["name"] = "../Dossavio-1.0.0-windows-x86_64-setup.exe"
    if mutation == "URL":
        asset["browser_download_url"] = "https://example.invalid/download"
    if mutation == "state":
        asset["state"] = "new"
    if mutation == "size":
        asset["size"] = True
    result, _ = check([entry])
    assert result.state == "incompatible"
    assert not result.release


def test_portable_is_fallback_and_canonical_release_link_is_only_target():
    item = release("v1.0.0")
    item["assets"] = item["assets"][1:]
    item["body"] = "العربية <b>plain</b>\u202E\n" + "a" * 20_000
    result, _ = check([item])
    assert [asset.kind for asset in result.release.assets] == ["portable"]
    assert result.release.page == f"{REPOSITORY}/releases/tag/v1.0.0"
    assert result.release.notes.startswith("العربية <b>plain</b>\n")
    assert len(result.release.notes) < updates.MAX_NOTES
    assert "\u202e" not in result.release.notes


@pytest.mark.parametrize("repo", [
    {"id": 1}, {"id": True}, {"id": "1493157359"}, [],
    repository("https://github.com/another-account/FileLocator"),
    repository("https://github.com/aymanbounaouj/FileLocator?route=other"),
    {**repository(), "private": True}, {**repository(), "html_url": "https://example.invalid"},
])
def test_incorrect_repository_stops_before_listing(repo):
    result, requests = check([], repo=repo)
    assert result.state == "invalid_source"
    assert requests == [updates.REPOSITORY_API]


def test_rename_uses_same_repository_even_when_slug_changes():
    new = "https://github.com/aymanbounaouj/RenamedApp"
    result, paths = check([release("v0.4.0", url=new)], repo=repository(new))
    assert result.release.page == f"{new}/releases/tag/v0.4.0"
    assert all(path.startswith(updates.REPOSITORY_API) for path in paths)


def test_migration_selects_new_packages_and_historical_packages_on_renamed_repository():
    renamed = "https://github.com/aymanbounaouj/Dossavio"
    for tag, installed, brand in (
        ("v0.3.0-rc.2", "0.3.0rc1", "FileLocator"),
        ("v0.4.0-rc.1", "0.3.0rc2", "Dossavio"),
    ):
        result, _ = check([release(tag, url=renamed)], installed=installed, repo=repository(renamed))
        assert result.state == "available"
        assert result.release.page == f"{renamed}/releases/tag/{tag}"
        assert all(asset.name.startswith(f"{brand}-") for asset in result.release.assets)


def test_metadata_with_substituted_page_or_channel_is_refused():
    bad = release("v0.4.0")
    bad["html_url"] = f"{REPOSITORY}/releases/tag/v1.2.3"
    assert check([bad])[0].state == "invalid_source"
    bad = release("v0.4.0-rc.1")
    bad["prerelease"] = 0
    assert check([bad])[0].state == "invalid_source"
    assert check({})[0].state == "invalid_source"


def test_pagination_stays_on_fixed_host_and_cannot_report_false_complete():
    calls = []

    def pages(path, *_):
        calls.append(path)
        return [None] * updates.PAGE_SIZE if "?" in path else repository()

    result = updates.check_updates("preview", target=WINDOWS, fetch=pages)
    assert result.state == "invalid_source"
    assert len(calls) == updates.MAX_PAGES + 1
    assert calls[-1].endswith(f"&page={updates.MAX_PAGES}")


def test_cancellation_does_not_make_a_second_request():
    cancelled = Event()
    calls = []

    def fetch(path, *_):
        calls.append(path)
        cancelled.set()
        return repository()

    result = updates.check_updates("preview", target=WINDOWS, cancelled=cancelled.is_set, fetch=fetch)
    assert result.state == "cancelled"
    assert calls == [updates.REPOSITORY_API]
    calls.clear()
    assert updates.check_updates("stable", target=WINDOWS, cancelled=cancelled.is_set, fetch=fetch).state == "cancelled"
    assert not calls


@pytest.mark.parametrize(("enabled", "private", "last", "delay", "expected"), [
    (False, False, 0, 0, False), (True, True, 0, 0, False),
    (True, False, 0, 0, True), (True, False, 172_799, 0, False),
    (True, False, 0, 172_801, False),
])
def test_scheduled_checks_require_opt_in_and_respect_private_and_reminders(enabled, private, last, delay, expected):
    assert updates.automatic_due(enabled=enabled, private=private, now=172_800,
                                 last_attempt=last, remind_after=delay) is expected
    assert not updates.automatic_due(enabled=True, private=False, now=172_800, last_success=172_799)


class Response(BytesIO):
    def __init__(self, status, headers, body):
        super().__init__(body)
        self.status = status
        self.headers = headers

    def getheader(self, name, default=None):
        return self.headers.get(name, default)


@pytest.mark.parametrize(("http", "headers", "body", "expected"), [
    (200, {}, b"[]", None), (200, {}, b"not json", "invalid_source"),
    (200, {"Content-Length": str(updates.MAX_BODY + 1)}, b"", "invalid_source"),
    (200, {"Content-Encoding": "gzip"}, b"", "invalid_source"),
    (200, {"Content-Length": "12"}, b"[]", "invalid_source"),
    (200, {}, b"x" * (updates.MAX_BODY + 1), "invalid_source"),
    (302, {"Location": "https://example.invalid/download"}, b"", "invalid_source"),
    (307, {"Location": f"{REPOSITORY}/releases"}, b"", "invalid_source"),
    (403, {"X-RateLimit-Remaining": "0"}, b"", "rate_limited"),
    (403, {"Retry-After": "60"}, b"", "rate_limited"),
    (429, {}, b"", "rate_limited"), (403, {}, b"", "network_error"), (503, {}, b"", "network_error"),
])
def test_http_boundaries_and_no_redirects(monkeypatch, http, headers, body, expected):
    observed = []

    class Connection:
        def __init__(self, host, *, timeout, context):
            assert host == "api.github.com"
            assert 0 < timeout <= updates.REQUEST_TIMEOUT
            assert context.check_hostname

        def request(self, method, path, *, headers):
            observed.append((method, path, headers))

        def getresponse(self):
            return Response(http, headers, body)

        def close(self):
            pass

    monkeypatch.setattr(client, "HTTPSConnection", Connection)
    if expected:
        with pytest.raises(updates.UpdateError, match=expected):
            updates.request_json(updates.REPOSITORY_API, lambda: False, monotonic() + 2)
    else:
        assert updates.request_json(updates.REPOSITORY_API, lambda: False, monotonic() + 2) == []
    assert len(observed) == 1
    method, path, request = observed[0]
    assert method == "GET" and path == updates.REPOSITORY_API
    assert set(request) == {"Accept", "Accept-Encoding", "Connection", "User-Agent", "X-GitHub-Api-Version"}
    assert request["User-Agent"] == "Desktop-Update-Check"


@pytest.mark.parametrize(("error", "state"), [(TimeoutError(), "timeout"), (socket.gaierror(), "offline")])
def test_connection_failure_is_localized_and_closed(monkeypatch, error, state):
    closed = []

    class Broken:
        def __init__(self, *_args, **_kwargs):
            pass

        def request(self, *_args, **_kwargs):
            raise error

        def close(self):
            closed.append(True)

    monkeypatch.setattr(client, "HTTPSConnection", Broken)
    assert updates.check_updates("stable", target=WINDOWS).state == state
    assert closed == [True]
