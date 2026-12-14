from pathlib import Path

import pytest

from filelocator import engine
from filelocator.ocr import Cancelled


def test_text_reads_preserve_the_limit_and_utf16(tmp_path, monkeypatch):
    path = tmp_path / "fixture.txt"
    source = "بحث\r\nResult".encode("utf-16")
    monkeypatch.setattr(engine, "MAX_FILE", len(source))
    path.write_bytes(source)
    [unit] = list(engine.units(path, pytest.fail))
    assert unit.text == "بحث\r\nResult"
    path.write_bytes(source + b"\x01")
    with pytest.raises(ValueError, match="read limit"):
        list(engine.units(path, pytest.fail))


def test_text_read_checks_cancellation_between_chunks(tmp_path):
    path: Path = tmp_path / "fixture.txt"
    path.write_text("x" * 70000, encoding="ascii")
    checks = iter((False, True))
    with pytest.raises(Cancelled):
        list(engine.units(path, pytest.fail, cancelled=lambda: next(checks)))
