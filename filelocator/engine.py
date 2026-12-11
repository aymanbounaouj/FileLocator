"""Read-only search engine. Locations describe extracted text, not rendered geometry."""
from __future__ import annotations
import csv
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Callable, Iterator
from zipfile import ZipFile

SUPPORTED = {'.pdf', '.docx', '.xlsx', '.txt', '.md', '.csv', '.log', '.json', '.xml', '.html', '.py', '.js', '.ts', '.css', '.sql', '.yaml', '.yml', '.php'}
MAX_FILE = 50 * 1024**2
MAX_EXPANDED = 250 * 1024**2
MAX_RESULTS = 10000
MAX_UNIT = 2_000_000
ARABIC = str.maketrans({'أ':'ا','إ':'ا','آ':'ا','ٱ':'ا','ى':'ي','ـ':''})

@dataclass(frozen=True)
class Hit:
    path: str
    location: str
    matched: str
    context: str
    score: float
    page: int | None = None

@dataclass(frozen=True)
class Issue:
    path: str
    message: str

@dataclass
class Report:
    hits: list[Hit] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    files_found: int = 0
    files_attempted: int = 0
    cancelled: bool = False
    truncated: bool = False

@dataclass(frozen=True)
class Unit:
    text: str
    label: str
    page: int | None = None
    lines: bool = False


def normalize(text: str, mode: str) -> tuple[str, list[int]]:
    """Retain a mapping to original character positions, including case expansions."""
    if mode == 'exact':
        return text, list(range(len(text)))
    out, offsets = [], []
    for i, c in enumerate(text):
        s = unicodedata.normalize('NFKD', c).casefold()
        if mode in ('flexible', 'fuzzy'):
            s = ''.join(x for x in s if not unicodedata.category(x).startswith('M')).translate(ARABIC)
        for x in s:
            if x.isspace():
                if not out or out[-1] == ' ': continue
                x = ' '
            out.append(x); offsets.append(i)
    if out and out[-1] == ' ': out.pop(); offsets.pop()
    return ''.join(out), offsets


def spans(text: str, query: str, mode: str, threshold: float) -> Iterator[tuple[int,int,float]]:
    data, offsets = normalize(text, mode)
    target, _ = normalize(query, mode)
    if not target: return
    if mode != 'fuzzy':
        start = 0
        while (pos := data.find(target, start)) != -1:
            yield offsets[pos], offsets[pos+len(target)-1]+1, 1.0
            start = pos + len(target)
        return
    # Approximate whole-word windows of equal token count; no cross-unit guessing.
    words = list(re.finditer(r'\w+', data))
    qwords = re.findall(r'\w+', target)
    if not qwords: return
    wanted = ' '.join(qwords)
    n = len(qwords)
    for i in range(len(words)-n+1):
        window = words[i:i+n]
        candidate = ' '.join(w.group() for w in window)
        if min(len(candidate),len(wanted))*2 / (len(candidate)+len(wanted)) < threshold: continue
        score = SequenceMatcher(None, wanted, candidate, autojunk=False).ratio()
        if score >= threshold:
            yield offsets[window[0].start()], offsets[window[-1].end()-1]+1, score


def archive_check(path: Path) -> None:
    with ZipFile(path) as z:
        if sum(x.file_size for x in z.infolist()) > MAX_EXPANDED:
            raise ValueError('Expanded Office archive exceeds 250 MiB safety limit')


def units(path: Path, warn: Callable[[str], None]) -> Iterator[Unit]:
    ext = path.suffix.lower()
    if ext == '.pdf':
        from pypdf import PdfReader
        with path.open('rb') as f:
            reader = PdfReader(f)
            if reader.is_encrypted:
                if not reader.decrypt(''): raise ValueError('Password-protected PDF')
            for i, page in enumerate(reader.pages, 1):
                try: text = page.extract_text() or ''
                except Exception as exc:
                    warn(f'Page {i}: extraction failed ({type(exc).__name__})'); continue
                if not text.strip(): warn(f'Page {i}: no extractable text; OCR may be required'); continue
                yield Unit(text, f'Page {i}', i, True)
    elif ext == '.docx':
        from docx import Document
        archive_check(path)
        doc = Document(path)
        for i,p in enumerate(doc.paragraphs,1):
            yield Unit(p.text, f'Paragraph {i}')
        for t,table in enumerate(doc.tables,1):
            for r,row in enumerate(table.rows,1):
                seen = set()
                for c,cell in enumerate(row.cells,1):
                    if cell._tc in seen: continue
                    seen.add(cell._tc)
                    yield Unit(cell.text, f'Table {t}, row {r}, column {c}')
    elif ext == '.xlsx':
        from openpyxl import load_workbook
        archive_check(path)
        wb = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        try:
            for sheet in wb.worksheets:
                for row in sheet.iter_rows():
                    for cell in row:
                        if cell.value is not None:
                            yield Unit(str(cell.value), f'{sheet.title}!{cell.coordinate}')
        finally: wb.close()
    else:
        raw = path.read_bytes()
        if raw.startswith((b'\xff\xfe',b'\xfe\xff')): text = raw.decode('utf-16')
        else: text = raw.decode('utf-8-sig')
        if '\x00' in text: raise ValueError('Binary or unsupported text encoding')
        yield Unit(text, '', lines=True)


def discover(root: Path, report: Report, cancelled: Callable[[],bool]) -> list[Path]:
    import os
    if root.is_symlink(): raise ValueError('Symbolic-link root is not supported')
    if root.is_file():
        if root.suffix.lower() not in SUPPORTED: raise ValueError('Unsupported file type')
        return [root]
    if not root.is_dir(): raise ValueError('Choose an existing file or folder')
    found = []
    def onerror(err): report.issues.append(Issue(str(err.filename or root), str(err)))
    for base, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        if cancelled(): break
        dirs[:] = sorted(d for d in dirs if not Path(base,d).is_symlink() and not getattr(Path(base,d), 'is_junction', lambda:False)())
        for name in sorted(files):
            p = Path(base,name)
            if p.suffix.lower() in SUPPORTED and not p.is_symlink(): found.append(p)
    return found


def search(root: str | Path, query: str, mode: str = 'flexible', threshold: float = .85,
           cancelled: Callable[[],bool] = lambda:False,
           progress: Callable[[int,int,str],None] = lambda *_:None) -> Report:
    if mode not in {'exact','normalized','flexible','fuzzy'}: raise ValueError('Invalid search mode')
    if not query.strip() or len(query)>256 or not normalize(query,mode)[0]: raise ValueError('Enter a searchable phrase of 1–256 characters')
    if mode == 'fuzzy' and not re.findall(r'\w+',normalize(query,mode)[0]): raise ValueError('Approximate mode requires words')
    if not .7 <= threshold <= 1: raise ValueError('Threshold must be between .70 and 1')
    report = Report()
    files = discover(Path(root).expanduser().absolute(),report,cancelled)
    report.files_found = len(files)
    for path in files:
        if cancelled(): report.cancelled = True; break
        report.files_attempted += 1
        progress(report.files_attempted,len(files),str(path))
        def warn(msg): report.issues.append(Issue(str(path),msg))
        try:
            if path.stat().st_size > MAX_FILE: warn('File exceeds 50 MiB safety limit'); continue
            for unit in units(path,warn):
                if cancelled(): report.cancelled = True; break
                if len(unit.text)>MAX_UNIT: warn(f'{unit.label or "File"}: text exceeds 2 million character limit'); continue
                for a,b,score in spans(unit.text,query,mode,threshold):
                    if cancelled(): report.cancelled = True; break
                    location = unit.label
                    if unit.lines:
                        first = unit.text.count('\n',0,a)+1
                        last = unit.text.count('\n',0,b-1)+1
                        line = f'Line {first}' + (f'–{last}' if last!=first else '')
                        if not unit.page:
                            col = a-unit.text.rfind('\n',0,a)
                            line += f', column {col}'
                        location = f'{location}, {line}' if location else line
                    context = ' '.join(unit.text[max(0,a-80):min(len(unit.text),b+80)].split())
                    report.hits.append(Hit(str(path),location,unit.text[a:b],context,score,unit.page))
                    if len(report.hits)>=MAX_RESULTS: report.truncated = True; break
                if report.truncated or report.cancelled: break
        except Exception as exc: warn(f'{type(exc).__name__}: {exc}')
        if report.truncated or report.cancelled: break
    report.cancelled = report.cancelled or cancelled()
    return report


def export(report: Report, destination: str | Path) -> None:
    path = Path(destination)
    # Exclusive creation avoids accidentally overwriting an original document.
    if path.suffix.lower() == '.json':
        with path.open('x',encoding='utf-8') as f: json.dump(asdict(report),f,ensure_ascii=False,indent=2)
    elif path.suffix.lower() == '.csv':
        def safe(x):
            s = str(x)
            return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s
        with path.open('x',encoding='utf-8-sig',newline='') as f:
            w = csv.writer(f); w.writerow(['Path','Location','Matched text','Context','Similarity','Page'])
            for h in report.hits: w.writerow([safe(h.path),safe(h.location),safe(h.matched),safe(h.context),h.score,h.page or ''])
    else: raise ValueError('Choose .csv or .json')
