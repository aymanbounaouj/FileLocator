"""Logical data is independent of desktop bidirectional presentation."""

import json

from bidi_corpus import DIRECTIONAL, FILENAME, MARK, SOURCE
from filelocator.engine import export, search


def test_unicode_offsets_and_exports(tmp_path):
    source = tmp_path / FILENAME
    raw = SOURCE.encode()
    source.write_bytes(raw)
    report = search(source, MARK, "exact")
    expected = [i for i in range(len(SOURCE)) if SOURCE.startswith(MARK, i)]
    assert len(expected) >= 4
    assert [(hit.start, hit.end) for hit in report.hits] == [(i, i + len(MARK)) for i in expected]
    assert all(hit.preview[hit.start - hit.preview_start:hit.end - hit.preview_start] == MARK for hit in report.hits)
    target = tmp_path / "unicode.json"
    export(report, target, redact_paths=True)
    data = json.loads(target.read_text(encoding="utf-8"))
    assert [item["start"] for item in data["hits"]] == expected
    assert all(item["path"] == FILENAME for item in data["hits"])
    assert any(DIRECTIONAL in item["preview"] for item in data["hits"])
    assert source.read_bytes() == raw
