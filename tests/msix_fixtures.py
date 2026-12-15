"""Create only synthetic fixtures for testing an installed MSIX."""
import argparse
import os
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QAbstractTextDocumentLayout, QFont, QFontDatabase, QGuiApplication, QImage, QPainter, QPalette, QRawFont,
    QTextDocument, QTextOption,
)

from filelocator.store_probe import FIXTURE_MARKER, PHRASES
from ocr_fixtures import render_sample
from packed_smoke import generate, generate_large_pdf


def arabic_sample(phrase):
    """Use the app's own text-shaping backend when Windows Pillow lacks libraqm."""
    app = QGuiApplication(["kezunor-fixtures", "-platform", "windows"])
    image = QImage(1600, 500, QImage.Format.Format_RGBA8888)
    image.fill(Qt.GlobalColor.white)
    font_file = Path(os.environ["SystemRoot"]) / "Fonts" / "arial.ttf"
    handle = QFontDatabase.addApplicationFont(str(font_file))
    families = QFontDatabase.applicationFontFamilies(handle)
    if not families:
        raise RuntimeError("Windows Arial could not be loaded for the synthetic Arabic fixture")
    font = QFont(families[0])
    font.setPixelSize(64)
    glyphs = QRawFont.fromFont(font)
    if not glyphs.isValid() or not all(glyphs.supportsCharacter(ord(char)) for char in phrase if not char.isspace()):
        raise RuntimeError("The synthetic Arabic OCR fixture has missing glyphs")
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
    context = QAbstractTextDocumentLayout.PaintContext()
    context.palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.black)
    document.documentLayout().draw(painter, context)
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
    (folder / "KZ401-SYNTHETIC-PATH.txt").write_text("KZ401-SYNTHETIC-EXTRACT\n", encoding="utf-8")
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
