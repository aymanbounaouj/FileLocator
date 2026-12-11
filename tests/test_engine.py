import json
import pytest
from filelocator.engine import search, export, spans


@pytest.mark.parametrize('newline', ['\n', '\r\n'], ids=['lf', 'crlf'])
def test_text_locations(tmp_path, newline):
    f = tmp_path / 'test.txt'
    original = newline.join(['first', 'Some hello', 'world!', 'HELLO world']).encode('utf-8')
    f.write_bytes(original)
    r=search(tmp_path,'hello world')
    assert [h.location for h in r.hits]==['Line 2–3, column 6','Line 4, column 1']
    assert all(h.path==str(f) for h in r.hits)
    assert [h.matched for h in r.hits] == [f'hello{newline}world', 'HELLO world']
    assert f.read_bytes() == original


@pytest.mark.parametrize('newline', ['\n', '\r\n'], ids=['lf', 'crlf'])
def test_original_offsets_and_context(tmp_path, newline):
    text = newline.join(['هنا Café', 'Straße / STRASSE', 'أَحْمَد ثم أحمد'])
    f = tmp_path / 'unicode.txt'
    f.write_bytes(text.encode('utf-8'))
    first = text.index('Straße')
    second = text.index('STRASSE')
    assert list(spans(text, 'strasse', 'flexible', .85)) == [
        (first, first + len('Straße'), 1.0), (second, second + len('STRASSE'), 1.0)
    ]
    hits = search(f, 'strasse').hits
    assert [h.location for h in hits] == ['Line 2, column 1', 'Line 2, column 10']
    assert [h.matched for h in hits] == ['Straße', 'STRASSE']
    assert all(h.context == 'هنا Café Straße / STRASSE أَحْمَد ثم أحمد' for h in hits)
    assert [h.location for h in search(f, 'احمد').hits] == ['Line 3, column 1', 'Line 3, column 12']
    assert [(text[a:b], a) for a, b, _ in spans(text, 'احمد', 'flexible', .85)] == [
        ('أَحْمَد', text.index('أَحْمَد')), ('أحمد', text.index('أحمد'))
    ]
    assert f.read_bytes() == text.encode('utf-8')


def test_arabic_and_accents(tmp_path):
    (tmp_path/'ar.txt').write_text('أَحْمَد سلمى Café Straße',encoding='utf-8')
    assert len(search(tmp_path,'احمد').hits)==1
    assert len(search(tmp_path,'سلمي').hits)==1
    assert len(search(tmp_path,'cafe').hits)==1
    assert search(tmp_path,'STRASSE').hits[0].matched=='Straße'
    assert not search(tmp_path,'cafe','exact').hits


def test_fuzzy(tmp_path):
    (tmp_path/'t.txt').write_text('Samir Bennani',encoding='utf-8')
    r=search(tmp_path,'Samir Benani','fuzzy')
    assert len(r.hits)==1 and .85<=r.hits[0].score<1


def test_pdf(tmp_path):
    from reportlab.pdfgen import canvas
    p=tmp_path/'doc.PDF'; c=canvas.Canvas(str(p)); c.drawString(50,700,'Other'); c.showPage(); c.drawString(50,700,'Target phrase'); c.showPage(); c.showPage(); c.save()
    r=search(tmp_path,'target phrase')
    assert len(r.hits)==1 and r.hits[0].page==2
    assert r.hits[0].location.startswith('Page 2, Line')
    assert any('Page 3' in i.message for i in r.issues)


def test_pdf_incremental_cross_reference(tmp_path):
    from pypdf import PdfWriter
    from reportlab.pdfgen import canvas

    source = tmp_path / 'original.pdf'
    document = canvas.Canvas(str(source))
    document.drawString(50, 700, 'Searchable original page')
    document.save()
    original = source.read_bytes()
    edited = tmp_path / 'incremental.pdf'
    with PdfWriter(source, incremental=True) as writer:
        writer.add_blank_page(width=200, height=200)
        writer.write(edited)
    assert b'/Type /XRef' in edited.read_bytes()
    report = search(edited, 'searchable original')
    assert len(report.hits) == 1 and report.hits[0].page == 1
    assert any('Page 2' in issue.message for issue in report.issues)
    assert source.read_bytes() == original


def test_docx(tmp_path):
    from docx import Document
    d=Document(); d.add_paragraph('Other'); d.add_paragraph('Target phrase'); d.add_table(rows=1,cols=1).cell(0,0).text='Target phrase'; d.save(tmp_path/'a.docx')
    assert [h.location for h in search(tmp_path,'target phrase').hits]==['Paragraph 2','Table 1, row 1, column 1']


def test_xlsx(tmp_path):
    from openpyxl import Workbook
    w=Workbook(); s=w.active; s.title='Example'; s['C4']='Target phrase'; w.save(tmp_path/'a.xlsx')
    assert search(tmp_path,'target phrase').hits[0].location=='Example!C4'


def test_recursive_and_errors(tmp_path):
    sub=tmp_path/'sub'; sub.mkdir(); (sub/'A.TXT').write_text('target',encoding='utf-8'); (sub/'bad.txt').write_bytes(b'\xff'); (sub/'bad.pdf').write_bytes(b'not a pdf'); (sub/'ignored.png').write_bytes(b'')
    r=search(tmp_path,'target'); assert r.files_found==3 and r.files_attempted==3 and len(r.hits)==1 and len(r.issues)==2


def test_export_no_overwrite(tmp_path):
    (tmp_path/'t.txt').write_text('=target',encoding='utf-8'); r=search(tmp_path,'=target'); path=tmp_path/'result.json'; export(r,path); assert json.loads(path.read_text())['hits'][0]['matched']=='=target'
    with pytest.raises(FileExistsError): export(r,path)
    p=tmp_path/'report.csv'; export(r,p); assert "'=target" in p.read_text(encoding='utf-8-sig')


def test_cancel(tmp_path):
    (tmp_path/'a.txt').write_text('target',encoding='utf-8'); r=search(tmp_path,'target',cancelled=lambda:True); assert r.cancelled and not r.hits


@pytest.mark.parametrize('query',['',' ','\u0640'])
def test_invalid_query(tmp_path,query):
    with pytest.raises(ValueError): search(tmp_path,query)


def test_exact_mode(tmp_path):
    (tmp_path/'t.txt').write_text('Target target',encoding='utf-8'); assert search(tmp_path,'target','exact').hits[0].location=='Line 1, column 8'


def test_single_file_and_utf16(tmp_path):
    p=tmp_path/'t.txt'; p.write_text('one\ntarget',encoding='utf-16'); assert search(p,'target').hits[0].location=='Line 2, column 1'


def test_no_results(tmp_path):
    r=search(tmp_path,'absent'); assert not r.hits and r.files_found==0


def test_encrypted_pdf(tmp_path):
    from pypdf import PdfWriter
    p=tmp_path/'locked.pdf'; w=PdfWriter(); w.add_blank_page(width=100,height=100); w.encrypt('secret'); w.write(p)
    r=search(tmp_path,'target'); assert not r.hits and 'Password-protected' in r.issues[0].message


def test_result_limit(tmp_path,monkeypatch):
    import filelocator.engine as engine
    monkeypatch.setattr(engine,'MAX_RESULTS',2)
    (tmp_path/'many.txt').write_text('target target target',encoding='utf-8')
    r=search(tmp_path,'target'); assert len(r.hits)==2 and r.truncated
