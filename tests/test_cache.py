import os
import sqlite3

from filelocator.cache import ExtractionCache, clear_cache
from filelocator.engine import SearchOptions, search


def test_opt_in_incremental_cache_and_byte_invalidation(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "app"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "app"))
    document = tmp_path / "input.txt"
    document.write_bytes(b"target alpha\r\n")
    database = tmp_path / "cache" / "content.sqlite3"
    direct = search(document, "target")
    assert direct.cache_hits == direct.cache_misses == 0
    assert not database.exists() and not (tmp_path / "app").exists()

    options = SearchOptions(cache_path=database)
    cold = search(document, "target", options=options)
    warm = search(document, "target", options=options)
    assert cold.hits == warm.hits == direct.hits and not warm.issues
    assert (cold.cache_misses, warm.cache_hits) == (1, 1)
    previous = document.stat()
    document.write_bytes(b"absent alpha\r\n")
    os.utime(document, ns=(previous.st_atime_ns, previous.st_mtime_ns))
    changed = search(document, "target", options=options)
    assert not changed.hits and changed.cache_misses == 1
    assert document.read_bytes() == b"absent alpha\r\n"


def test_clear_invalidates_already_open_writer(tmp_path):
    database = tmp_path / "content.sqlite3"
    older = ExtractionCache(database)
    try:
        older.put("example", "signature", "digest", [{"text": "synthetic"}])
        assert older.get("example", "signature", "digest")
        clear_cache(database)
        older.put("example", "signature", "digest", [{"text": "synthetic"}])
        assert older.get("example", "signature", "digest") is None
    finally:
        older.close()
    assert b"synthetic" not in database.read_bytes()


def test_unrelated_database_is_preserved_and_search_falls_back(tmp_path):
    database = tmp_path / "unrelated.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE existing (value TEXT)")
        connection.execute("INSERT INTO existing VALUES ('private synthetic test')")
    before = database.read_bytes()
    document = tmp_path / "input.txt"
    document.write_bytes(b"target\r\n")
    result = search(document, "target", options=SearchOptions(cache_path=database))
    assert result.hits == search(document, "target").hits
    assert result.cache_hits == 0 and "scanning source" in result.issues[0].message
    assert before == database.read_bytes()


def test_cache_ignores_incomplete_extraction(tmp_path):
    database = tmp_path / "cache.sqlite3"
    document = tmp_path / "input.txt"
    document.write_bytes(b"target target target")
    truncated = search(document, "target", options=SearchOptions(cache_path=database, max_results=1))
    assert truncated.truncated and truncated.cache_misses == 1
    normal = search(document, "target", options=SearchOptions(cache_path=database))
    assert len(normal.hits) == 3 and normal.cache_misses == 1
    assert search(document, "target", options=SearchOptions(cache_path=database)).cache_hits == 1
