"""Compatibility of opt-in extraction caches during the product rename."""

from filelocator import cache, engine


def test_fresh_and_upgraded_profiles_share_only_their_existing_local_store(tmp_path, monkeypatch):
    current = tmp_path / "Dossavio" / "extractions.sqlite3"
    legacy = tmp_path / "FileLocator" / "extractions.sqlite3"
    monkeypatch.setattr(cache, "cache_paths", lambda: (current, legacy))
    source = tmp_path / "source.txt"
    original = b"synthetic cache migration fixture"
    source.write_bytes(original)

    assert cache.default_cache_path() == current
    assert not current.parent.exists() and not legacy.parent.exists()

    legacy_options = engine.SearchOptions(cache_path=legacy)
    initial = engine.search(source, "migration", "exact", options=legacy_options)
    assert initial.cache_misses == 1 and len(initial.hits) == 1
    before = legacy.read_bytes()

    assert cache.default_cache_path() == legacy
    without_consent = engine.search(source, "migration", "exact")
    assert without_consent.hits == initial.hits
    assert without_consent.cache_hits == without_consent.cache_misses == 0
    upgrade_options = engine.SearchOptions(cache_path=cache.default_cache_path())
    upgraded = engine.search(source, "migration", "exact", options=upgrade_options)
    assert upgraded.cache_hits == 1 and upgraded.hits == initial.hits
    assert legacy.read_bytes() == before and not current.parent.exists()
    assert source.read_bytes() == original


def test_clear_extractions_covers_both_existing_namespaces(tmp_path, monkeypatch):
    current = tmp_path / "Dossavio" / "extractions.sqlite3"
    legacy = tmp_path / "FileLocator" / "extractions.sqlite3"
    monkeypatch.setattr(cache, "cache_paths", lambda: (current, legacy))
    for path in (current, legacy):
        store = cache.ExtractionCache(path)
        try:
            store.put("fixture", "format", "digest", [{"text": "synthetic text"}])
        finally:
            store.close()

    assert cache.default_cache_path() == current
    assert cache.cache_size() == current.stat().st_size + legacy.stat().st_size
    cache.clear_cache()
    for path in (current, legacy):
        store = cache.ExtractionCache(path, create=False)
        try:
            assert store.get("fixture", "format", "digest") is None
        finally:
            store.close()
