"""Synthetic native PDF correctness across both text extractors."""
import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from filelocator import engine
from filelocator.cache import ExtractionCache, fingerprint
from filelocator.states import completion_state, issue_state
from pdf_fixtures import write_pdf


def mapped_pdf(path, pages):
    # Map the test glyph codes directly to Unicode. This needs no system font file.
    # The Arabic run is painted in visual order with the other glyphs moving right.
    lines = ("CAFE École", "12345 ٠١٢٣", "ثحب", "right column", "left column")
    glyphs = dict.fromkeys("".join(lines))
    codes = {char: 33 + i for i, char in enumerate(glyphs)}
    mappings = "\n".join(f"<{code:02X}> <{ord(char):04X}>" for char, code in codes.items())
    cmap = DecodedStreamObject()
    cmap.set_data((
        "/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
        "/CMapName /Fixture def\n/CMapType 2 def\n"
        "1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
        f"{len(codes)} beginbfchar\n{mappings}\nendbfchar\n"
        "endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
    ).encode("ascii"))
    with PdfWriter() as writer:
        font = writer._add_object(DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
            NameObject("/ToUnicode"): writer._add_object(cmap),
        }))
        for number in range(1, pages + 1):
            page = writer.add_blank_page(width=560, height=760)
            page[NameObject("/Resources")] = DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F"): font}),
            })
            text = DecodedStreamObject()
            values = lines if number in {1, pages} else ("left column",)
            commands = []
            for i, value in enumerate(values):
                x = 20 if i < 4 else 280
                y = 720 - i * 30
                encoded = bytes(codes[char] for char in value).hex()
                commands.append(f"BT /F 14 Tf 1 0 0 1 {x} {y} Tm <{encoded}> Tj ET\n")
            text.set_data("".join(commands).encode("ascii"))
            page.replace_contents(text)
        writer.write(path)


@pytest.mark.parametrize("pages", [2, 100])
@pytest.mark.parametrize("query", ["cafe", "École", "٠١٢٣", "بحث", "right column", "2345"])
def test_exact_multilingual_pdf_and_physical_offsets(tmp_path, pages, query):
    path = tmp_path / "synthetic-layout.pdf"
    mapped_pdf(path, pages)
    original = path.read_bytes()
    observed = []
    report = engine.search(path, query, "exact", page_progress=lambda i, n, _: observed.append((i, n)))
    assert not report.issues
    assert observed == [(i, pages) for i in range(pages + 1)]
    assert [hit.page for hit in report.hits] == ([] if query == "cafe" else [1, pages])
    for hit in report.hits:
        start = hit.start - hit.preview_start
        assert hit.preview[start: start + len(query)] == hit.matched == query
        assert hit.location.startswith(f"Page {hit.page}, Line ")
    assert path.read_bytes() == original


@pytest.mark.parametrize("protected", [False, True])
def test_unreadable_pdf_reports_incomplete(tmp_path, protected):
    path = tmp_path / "unreadable.pdf"
    if protected:
        unprotected = tmp_path / "plain.pdf"
        write_pdf(unprotected, [["synthetic marker"]])
        with PdfWriter(clone_from=PdfReader(unprotected)) as writer:
            writer.encrypt("synthetic password")
            writer.write(path)
    else:
        path.write_bytes(b"synthetic invalid document")
    original = path.read_bytes()
    report = engine.search(path, "synthetic marker", "exact")
    assert completion_state(report) == "incomplete_empty"
    assert issue_state(report.issues[0].message) == ("password" if protected else "corrupt")
    assert path.read_bytes() == original


@pytest.mark.parametrize("legacy", [True, False])
def test_legacy_and_corrupt_pdf_cache_entries_are_reextracted(tmp_path, legacy):
    path = tmp_path / "source.pdf"
    write_pdf(path, [["synthetic marker"]])
    original = path.read_bytes()
    database = tmp_path / "cache.sqlite3"
    cache = ExtractionCache(database)
    try:
        signature = "2:7.3.1:1.2.0:3.1.5:6.2.1:0.7.1" if legacy else engine._extraction_signature()
        cache.put(path, signature, fingerprint(path, lambda: False, engine.MAX_FILE), [
            {"text": "fabricated", "page": 0, "label": "Page 0", "lines": True, "method": "pdf-text"},
        ])
    finally:
        cache.close()
    report = engine.search(path, "synthetic marker", "exact", options=engine.SearchOptions(cache_path=database))
    hit, = report.hits
    assert hit.page == 1 and report.cache_hits == 0 and report.cache_misses == 1
    assert bool(report.issues) == (not legacy)
    assert path.read_bytes() == original
