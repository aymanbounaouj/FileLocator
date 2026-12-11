from pathlib import Path
import shutil

import pytest

from filelocator.engine import SearchOptions, search
from filelocator.matching import matches, prepare, spans
from filelocator.ocr import OCR


def test_grapheme_offsets_and_preview(tmp_path):
    source = "prefix\r\n e\u0301lan / CAFÉ / أَحْمَدُ"
    path = tmp_path / "unicode.txt"
    path.write_bytes(source.encode())
    for phrase, expected in [("elan", "e\u0301lan"), ("cafe", "CAFÉ"), ("احمد", "أَحْمَدُ")]:
        hit, = search(path, phrase).hits
        assert hit.matched == expected == source[hit.start:hit.end]
        start = hit.start - hit.preview_start
        assert hit.preview[start:start + (hit.end - hit.start)] == expected
        assert hit.method == "text"
    assert path.read_bytes() == source.encode()


def test_regex_reports_decoded_offsets(tmp_path):
    path = tmp_path / "example.txt"
    path.write_bytes("Résumé\r\nABC-012 and ABC-345".encode())
    report = search(path, r"(?m)^ABC-\d+|ABC-345", "regex")
    assert [(h.matched, h.location, h.start, h.end) for h in report.hits] == [
        ("ABC-012", "Line 2, column 1", 8, 15),
        ("ABC-345", "Line 2, column 13", 20, 27),
    ]
    assert not report.issues
    assert list(spans("abc", r"^\b", "regex", .85)) == []
    with pytest.raises(ValueError, match="Invalid regular expression"):
        prepare("(", "regex", .85)


def test_regex_engine_passes_deadline():
    class Matcher:
        def finditer(self, _text, *, timeout):
            assert 0 < timeout <= .2
            raise TimeoutError("simulated deadline")

    with pytest.raises(TimeoutError):
        list(matches("small bounded sample", Matcher(), "regex", .85))


def test_filters_and_file_cap(tmp_path):
    for name in ("alpha.TXT", "beta.txt", "delta.md", "gamma.txt"):
        (tmp_path / name).write_text("needle", encoding="utf-8")
    report = search(tmp_path, "needle", options=SearchOptions(
        file_types=frozenset({"TXT"}), filename_pattern="*a.txt", max_files=2,
    ))
    assert [Path(hit.path).name for hit in report.hits] == ["alpha.TXT", "beta.txt"]
    assert report.truncated and report.files_found == report.files_attempted == 2
    assert not search(tmp_path, "needle", options=SearchOptions(modified_after=10**12)).hits


@pytest.mark.skipif(not shutil.which("tesseract"), reason="Tesseract is not installed")
def test_real_image_ocr(tmp_path):
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (560, 120), "white")
    ImageDraw.Draw(image).text((25, 25), "TARGET LOCATOR", font=ImageFont.load_default(size=48), fill="black")
    path = tmp_path / "sample.png"
    image.save(path)
    original = path.read_bytes()
    report = search(path, "target locator", options=SearchOptions(ocr=OCR()))
    hit, = report.hits
    assert hit.method == "ocr" and hit.location == "Image, Line 1, column 1"
    assert not report.issues and path.read_bytes() == original


@pytest.mark.skipif(not all(shutil.which(t) for t in ("tesseract", "pdftoppm")), reason="OCR tools not installed")
def test_real_scanned_pdf_ocr(tmp_path):
    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    image = Image.new("RGB", (560, 120), "white")
    ImageDraw.Draw(image).text((24, 26), "TARGET LOCATOR", font=ImageFont.load_default(size=48), fill="black")
    path = tmp_path / "scanned.pdf"
    document = canvas.Canvas(str(path), pagesize=(560, 140))
    document.drawImage(ImageReader(image), 0, 10)
    document.save()
    original = path.read_bytes()
    assert not search(path, "target locator").hits
    report = search(path, "target locator", options=SearchOptions(ocr=OCR()))
    hit, = report.hits
    assert hit.method == "ocr" and hit.page == 1
    assert not report.issues and path.read_bytes() == original
