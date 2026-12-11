from zipfile import ZipFile
import sys

import pytest

import filelocator.engine as engine
from filelocator.ocr import Cancelled, OCR
from filelocator.worker import extract


def test_ordinary_archive_rejected_at_small_expansion_limit(tmp_path, monkeypatch):
    source = tmp_path / "small.docx"
    with ZipFile(source, "w") as archive:
        archive.writestr("example.txt", "short synthetic value")
    monkeypatch.setattr(engine, "MAX_EXPANDED", 8)
    with pytest.raises(ValueError, match="expanded-size limit"):
        engine.archive_check(source)


def test_pdf_page_limit_uses_bounded_fixture(tmp_path, monkeypatch):
    from pypdf import PdfWriter

    source = tmp_path / "two-pages.pdf"
    with PdfWriter() as writer:
        for _ in range(2):
            writer.add_blank_page(width=100, height=100)
        writer.write(source)
    monkeypatch.setattr(engine, "MAX_PDF_PAGES", 1)
    warnings = []
    assert list(engine.units(source, warnings.append)) == []
    assert warnings == ["PDF exceeds the 1-page limit"]


def test_parser_deadline_and_cancellation_preserve_source(tmp_path):
    from pypdf import PdfWriter

    source = tmp_path / "sample.pdf"
    with PdfWriter() as writer:
        writer.add_blank_page(width=100, height=100)
        writer.write(source)
    original = source.read_bytes()
    with pytest.raises(TimeoutError, match="time limit"):
        extract(source, engine.SearchOptions(), lambda: False, timeout=0)
    with pytest.raises(Cancelled):
        extract(source, engine.SearchOptions(), lambda: True)
    assert source.read_bytes() == original


def test_size_limit_and_safe_export(tmp_path, monkeypatch):
    signed = tmp_path / "fixture.txt"
    signed.write_bytes("＝example".encode())
    report = engine.search(signed, "example")
    output = tmp_path / "out.csv"
    engine.export(report, output)
    assert "'＝example" in output.read_text(encoding="utf-8-sig")
    monkeypatch.setattr(engine, "MAX_FILE", 1)
    limited = engine.search(signed, "example")
    assert not limited.hits
    assert "50 MiB" in limited.issues[0].message


def test_ocr_language_rejects_options():
    if sys.version_info < (3, 11):
        with pytest.raises(ValueError, match="Python 3.11"):
            OCR()
        return
    with pytest.raises(ValueError, match="language codes"):
        OCR("--help")
