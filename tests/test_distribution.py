import pytest

from filelocator import cache, cli, distribution, updates
from filelocator.engine import SearchOptions, search


@pytest.mark.parametrize(("family", "channel"), [
    ("", "desktop"), (distribution.STORE_FAMILY, "store"), ("other_123", "packaged"), (None, "packaged"),
])
def test_channel_comes_from_package_identity(monkeypatch, family, channel):
    monkeypatch.setattr(distribution, "package_family", lambda: family)
    assert distribution.distribution_channel() == channel


def test_store_never_requests_github_release_metadata(monkeypatch):
    monkeypatch.setattr(distribution, "package_family", lambda: distribution.STORE_FAMILY)

    def network(*args):
        pytest.fail("Store edition attempted a GitHub update check")

    assert updates.check_updates("preview", fetch=network).state == "managed"


def test_store_cache_keeps_existing_installations_separate(monkeypatch, tmp_path):
    monkeypatch.setattr(distribution, "package_family", lambda: distribution.STORE_FAMILY)
    monkeypatch.setattr(cache, "sys", type("Platform", (), {"platform": "win32"}))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    desktop_caches = (tmp_path / "Kezunor" / "extractions.sqlite3",
                      tmp_path / "FileLocator" / "extractions.sqlite3")
    for existing in desktop_caches:
        existing.parent.mkdir()
        existing.write_bytes(b"legacy synthetic sentinel")
    retired = tmp_path / "Kezunor.Packaged" / "extractions.sqlite3"
    retired.parent.mkdir()
    for path in cache._cache_files(retired):
        path.write_bytes(b"retired Store data")
    sibling = retired.with_name("display.json")
    sibling.write_text('{"language":"fr","theme":"dark","cache":true}', encoding="utf-8")
    assert cache.cache_paths() == ()
    assert cache.default_cache_path() is None
    assert cache.cache_size(desktop_caches[0]) == 0
    cache.clear_cache()
    with pytest.raises(PermissionError):
        cache.ExtractionCache(desktop_caches[0], create=False)
    assert cache.remove_retired_store_cache() == (True, False)
    assert not any(path.exists() for path in cache._cache_files(retired))
    source = tmp_path / "original.txt"
    data = b"synthetic name KZ-42\r\nline two"
    source.write_bytes(data)
    first = search(source, "KZ-42", options=SearchOptions(cache_path=retired))
    assert len(first.hits) == 1 and not first.cache_hits and not first.issues
    assert not retired.exists()
    assert source.read_bytes() == data
    assert sibling.read_text(encoding="utf-8").endswith('"cache":true}')
    for existing in desktop_caches:
        assert existing.read_bytes() == b"legacy synthetic sentinel"


@pytest.mark.parametrize("arguments", [("--cache",), ("--clear-cache",), ("--rebuild-cache",)])
def test_store_rejects_disk_cache_cli_flags(monkeypatch, capsys, arguments):
    monkeypatch.setattr(distribution, "package_family", lambda: distribution.STORE_FAMILY)
    with pytest.raises(SystemExit) as result:
        cli.main(arguments)
    assert result.value.code == 2
    assert "Persistent extraction caching is unavailable" in capsys.readouterr().err


def test_store_session_cache_limits_reuse_and_source_changes(monkeypatch, tmp_path):
    monkeypatch.setattr(distribution, "package_family", lambda: distribution.STORE_FAMILY)
    monkeypatch.setattr(cache, "SESSION_CACHE_FILES", 1)
    options = SearchOptions(session_cache=cache.SessionCache())
    a, b = tmp_path / "a.txt", tmp_path / "b.txt"
    a.write_text("alpha query", encoding="utf-8")
    b.write_text("alpha query", encoding="utf-8")
    first = search(a, "query", options=options)
    cached = search(a, "query", options=options)
    assert not first.cache_hits and cached.cache_hits == 1 and first.hits == cached.hits
    assert search(a, "query").cache_hits == 0  # Private search does not receive a session cache.
    search(b, "query", options=options)
    assert search(a, "query", options=options).cache_hits == 0
    a.write_text("new query", encoding="utf-8")
    updated = search(a, "query", options=options)
    assert updated.cache_hits == 0 and updated.hits[0].start == 4
    assert sorted(tmp_path.iterdir()) == [a, b]


def test_store_session_cache_enforces_byte_budget(monkeypatch):
    monkeypatch.setattr(cache, "SESSION_CACHE_BYTES", 32)
    session = cache.SessionCache()
    session.put("prior", "format", "sha", [{"text": "small"}])
    assert session.get("prior", "format", "sha") == [{"text": "small"}]
    session.put("other", "format", "sha", [{"text": "small"}])
    assert session.get("prior", "format", "sha") is None
    session.put("other", "format", "sha", [{"text": "b" * 100}])
    assert session.get("other", "format", "sha") is None
