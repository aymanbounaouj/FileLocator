"""Create small valid PDFs containing fixed synthetic ASCII text."""
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def write_pdf(path, pages):
    with PdfWriter() as document:
        for lines in pages:
            page = document.add_blank_page(width=560, height=760)
            if not lines:
                continue
            font = DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            })
            page[NameObject("/Resources")] = DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F"): font}),
            })
            stream = DecodedStreamObject()
            content = [b"BT /F 14 Tf 20 720 Td 24 TL"]
            for line in lines:
                escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
                content.append(f"({escaped}) Tj T*".encode("ascii"))
            stream.set_data(b"\n".join([*content, b"ET"]))
            page.replace_contents(stream)
        document.write(path)
