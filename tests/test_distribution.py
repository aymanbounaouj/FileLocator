import pytest

from filelocator import cache, distribution, updates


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
    existing = tmp_path / "Kezunor" / "extractions.sqlite3"
    existing.parent.mkdir()
    existing.write_bytes(b"legacy synthetic sentinel")
    assert cache.cache_paths() == (tmp_path / "Kezunor.Packaged" / "extractions.sqlite3",)
    assert cache.default_cache_path() == cache.cache_paths()[0]
    cache.clear_cache()
    assert existing.read_bytes() == b"legacy synthetic sentinel"
