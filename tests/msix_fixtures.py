"""Create only synthetic fixtures for testing an installed MSIX."""
import argparse
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QGuiApplication, QImage, QPainter, QTextDocument, QTextOption

from filelocator.store_probe import FIXTURE_MARKER, PHRASES
from ocr_fixtures import render_sample
from packed_smoke import generate, generate_large_pdf


def arabic_sample(phrase):
    """Use the app's own text-shaping backend when Windows Pillow lacks libraqm."""
    app = QGuiApplication(["kezunor-fixtures", "-platform", "offscreen"])
    image = QImage(1600, 500, QImage.Format.Format_RGBA8888)
    image.fill(Qt.GlobalColor.white)
    font = QFont("Arial")
    font.setPixelSize(64)
    option = QTextOption(Qt.AlignmentFlag.AlignRight)
    option.setTextDirection(Qt.LayoutDirection.RightToLeft)
    document = QTextDocument()
    document.setDefaultFont(font)
    document.setDefaultTextOption(option)
    document.setTextWidth(1450)
    document.setPlainText("\n".join((
        "تعليمات استخدام البرنامج",
        f"يمكنك استخدام {phrase} للعثور على الملفات",
        "يعمل التطبيق بدون إنترنت",
    )))
    painter = QPainter(image)
    painter.translate(0, 65)
    document.drawContents(painter)
    painter.end()
    picture = Image.frombytes("RGBA", (image.width(), image.height()), bytes(image.bits())).convert("RGB")
    app.quit()
    return picture


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    folder.mkdir()
    (folder / "synthetic-review-marker.txt").write_text(FIXTURE_MARKER, encoding="ascii")
    documents = folder / "documents"
    documents.mkdir()
    generate(documents, ocr=False)
    generate_large_pdf(documents)
    document = Document()
    document.add_paragraph("portable marker")
    document.save(documents / "z-doc.docx")
    book = Workbook()
    book.active["A1"] = "portable marker"
    book.save(documents / "z-sheet.xlsx")

    ocr = folder / "ocr"
    ocr.mkdir()
    for language, phrase in PHRASES.items():
        sample = arabic_sample(phrase) if language == "ara" else render_sample(language, phrase, "arial.ttf")
        sample.save(ocr / f"sample-{language}.png", dpi=(150, 150))
        sample.save(ocr / f"sample-{language}.pdf")
