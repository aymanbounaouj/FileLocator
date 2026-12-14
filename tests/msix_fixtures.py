"""Create only synthetic fixtures for testing an installed MSIX."""
import argparse
from pathlib import Path

from docx import Document
from openpyxl import Workbook

from packed_smoke import generate, generate_large_pdf


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    folder.mkdir()
    generate(folder, ocr=False)
    generate_large_pdf(folder)
    document = Document()
    document.add_paragraph("portable marker")
    document.save(folder / "z-doc.docx")
    book = Workbook()
    book.active["A1"] = "portable marker"
    book.save(folder / "z-sheet.xlsx")
