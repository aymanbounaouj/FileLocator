"""Real local OCR against synthetic English, French, and Arabic sources."""
import os
import shutil
import subprocess
import sys

import pytest

from filelocator.engine import SearchOptions, search
from filelocator.ocr import OCR


def require_ocr(condition, reason):
    if not condition:
        if os.environ.get("FILELOCATOR_REQUIRE_OCR") == "1":
            pytest.fail(reason)
        pytest.skip(reason)


@pytest.fixture(scope="module")
def installed_languages():
    require_ocr(sys.version_info >= (3, 11), "OCR requires Python 3.11+")
    tesseract = shutil.which("tesseract")
    require_ocr(tesseract, "Tesseract is unavailable")
    result = subprocess.run(
        [tesseract, "--list-langs"], check=True, capture_output=True, text=True, timeout=15,
    )
    return set(result.stdout.splitlines()[1:])


@pytest.mark.parametrize("format", ["png", "pdf"])
@pytest.mark.parametrize(("language", "phrase"), [
    ("eng", "LOCAL SEARCH"),
    ("fra", "ÉCOLE NATIONALE"),
    ("ara", "البحث المحلي"),
])
def test_ocr_locale(tmp_path, installed_languages, language, phrase, format):
    from PIL import Image, ImageDraw, ImageFont, features

    require_ocr(language in installed_languages, f"Tesseract language {language} is unavailable")
    if format == "pdf":
        require_ocr(shutil.which("pdftoppm"), "Poppler pdftoppm is unavailable")
    if language == "ara":
        require_ocr(features.check_feature("raqm"), "Pillow text shaping is unavailable")
    filename = "arial.ttf" if sys.platform == "win32" else "DejaVuSans.ttf"
    try:
        font = ImageFont.truetype(filename, 64 if language == "ara" else 61)
    except OSError:
        require_ocr(False, f"Test font {filename} is unavailable")
    picture = Image.new("RGB", (1600, 500) if language == "ara" else (930, 200), "white")
    draw = ImageDraw.Draw(picture)
    if language == "ara":
        lines = [
            "تعليمات استخدام البرنامج",
            f"يمكنك استخدام {phrase} للعثور على الملفات",
            "يعمل التطبيق بدون إنترنت",
        ]
        for row, line in enumerate(lines):
            draw.text((1450, 80 + row * 110), line, font=font, fill="black",
                      anchor="ra", direction="rtl", language="ar")
    else:
        draw.text((465, 100), phrase, font=font, fill="black", anchor="mm")
    source = tmp_path / f"synthetic.{format}"
    if format == "png":
        picture.save(source, dpi=(150, 150))
    else:
        picture.save(source)
    before = source.read_bytes()
    progress = []
    report = search(source, phrase, options=SearchOptions(ocr=OCR(language)),
                    ocr_progress=lambda count, total, path: progress.append((count, total, path)))
    assert progress == [(1, 1, str(source))]
    assert not report.issues
    hit, = report.hits
    assert hit.method == "ocr" and hit.page == (1 if format == "pdf" else None)
    start = hit.start - hit.preview_start
    assert hit.preview[start:start + hit.end - hit.start] == hit.matched
    assert source.read_bytes() == before
