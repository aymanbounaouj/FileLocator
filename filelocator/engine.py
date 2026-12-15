"""Read-only document search with decoded character offsets and bounded previews."""
from __future__ import annotations

from array import array
from bisect import bisect_right
from contextlib import ExitStack, closing
import csv
import fnmatch
import json
import os
import re
import stat
import unicodedata
from dataclasses import asdict, dataclass, field, replace
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
import sqlite3
from typing import Callable, Iterator
from zipfile import ZipFile

from .matching import matches, normalize, prepare, spans  # retain the public matching helpers
from .ocr import Cancelled, IMAGE_TYPES, MAX_OCR_PAGES, OCR, read_text
from .cache import ExtractionCache, SessionCache, fingerprint
from .distribution import persistent_cache_allowed
from .file_access import open_regular

SUPPORTED = frozenset({
    '.pdf', '.docx', '.xlsx', '.txt', '.md', '.csv', '.log', '.json', '.xml', '.html',
    '.py', '.js', '.ts', '.css', '.sql', '.yaml', '.yml', '.php',
})
MAX_FILE = 50 * 1024**2
MAX_EXPANDED = 250 * 1024**2
MAX_RESULTS = 10_000
MAX_FILES = 20_000
MAX_UNIT = 2_000_000
MAX_PDF_PAGES = 5_000
PDFIUM_MIN_PAGES = 100
MAX_UNITS = 50_000
MAX_TOTAL_TEXT = 10_000_000
MAX_MATCH_TEXT = 16_384
MAX_REPORT_CHARS = 10_000_000
_NEWLINES = re.compile(r"\r\n?|\n")


class SearchInputError(ValueError):
    def __init__(self, state, message):
        super().__init__(message)
        self.state = state


@dataclass(frozen=True)
class Hit:
    path: str
    location: str
    matched: str
    context: str
    score: float
    page: int | None = None
    start: int = 0
    end: int = 0
    preview: str = ""
    preview_start: int = 0
    method: str = "text"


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
    cache_hits: int = 0
    cache_misses: int = 0


@dataclass(frozen=True)
class Unit:
    text: str
    label: str
    page: int | None = None
    lines: bool = False
    method: str = "text"


@dataclass(frozen=True)
class SearchOptions:
    file_types: frozenset[str] = frozenset()
    filename_pattern: str = ""
    modified_after: float | None = None
    max_files: int = MAX_FILES
    max_results: int = MAX_RESULTS
    ocr: OCR | None = None
    cache_path: Path | None = None
    session_cache: SessionCache | None = None

    def __post_init__(self):
        extensions = frozenset("." + item.strip().lower().lstrip(".") for item in self.file_types)
        unsupported = extensions - (SUPPORTED | (IMAGE_TYPES if self.ocr else frozenset()))
        if unsupported:
            raise SearchInputError("unsupported", f"Unsupported search types: {', '.join(sorted(unsupported))}")
        if not 1 <= self.max_files <= MAX_FILES or not 1 <= self.max_results <= MAX_RESULTS:
            raise ValueError(f"Limits must be within 1–{MAX_FILES} files and 1–{MAX_RESULTS} results")
        object.__setattr__(self, "file_types", extensions)


def archive_check(path: Path) -> None:
    with ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > 20_000 or sum(entry.file_size for entry in entries) > MAX_EXPANDED:
            raise ValueError("Office archive exceeds the entry or expanded-size limit")


def _pdf_text_reader(source, cleanup):
    """Select the native text extractor once for the document."""
    from pypdf import PdfReader

    reader = PdfReader(source)
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("Password-protected PDF")
    pages = len(reader.pages)
    if not PDFIUM_MIN_PAGES <= pages <= MAX_PDF_PAGES:
        return pages, lambda index: reader.pages[index].extract_text()

    from pypdfium2 import PdfDocument

    source.seek(0)
    document = cleanup.enter_context(PdfDocument(source))
    if len(document) != pages:
        raise ValueError("PDF parsers disagree about the physical page count")

    def text_at(index):
        with closing(document[index]) as page, closing(page.get_textpage()) as text:
            return text.get_text_bounded()

    return pages, text_at


def units(path: Path, warn: Callable[[str], None], *, ocr=None, cancelled=lambda: False,
          on_ocr=lambda: None, on_page=lambda *_: None) -> Iterator[Unit]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        with ExitStack() as cleanup:
            source = cleanup.enter_context(open_regular(path))
            total_pages, text_at = _pdf_text_reader(source, cleanup)
            if total_pages > MAX_PDF_PAGES:
                warn(f"PDF exceeds the {MAX_PDF_PAGES}-page limit")
                return
            ocr_attempts = 0
            skipped_ocr = False
            for number in range(1, total_pages + 1):
                if cancelled():
                    raise Cancelled()
                on_page(number - 1, total_pages)
                try:
                    text = text_at(number - 1) or ""
                except Exception as exc:
                    warn(f"Page {number}: extraction failed ({type(exc).__name__})")
                    text = ""
                method = "pdf-text"
                if not text.strip() and ocr:
                    if ocr_attempts >= MAX_OCR_PAGES:
                        skipped_ocr = True
                        continue
                    ocr_attempts += 1
                    try:
                        on_ocr()
                        text = read_text(path, ocr, cancelled, page=number)
                        method = "ocr"
                    except (OSError, ValueError) as exc:
                        warn(f"Page {number}: {exc}")
                        continue
                if text.strip():
                    yield Unit(text, f"Page {number}", number, True, method)
                elif method == "ocr":
                    warn(f"Page {number}: OCR found no readable text")
                else:
                    warn(f"Page {number}: no extractable text; OCR may be required")
            on_page(total_pages, total_pages)
            if skipped_ocr:
                warn(f"Skipped additional PDF OCR after {MAX_OCR_PAGES} pages")
    elif ext == ".docx":
        from docx import Document

        archive_check(path)
        doc = Document(path)
        for number, paragraph in enumerate(doc.paragraphs, 1):
            yield Unit(paragraph.text, f"Paragraph {number}", method="document")
        for table_number, table in enumerate(doc.tables, 1):
            for row_number, row in enumerate(table.rows, 1):
                seen = set()
                for column, cell in enumerate(row.cells, 1):
                    if cell._tc in seen:
                        continue
                    seen.add(cell._tc)
                    label = f"Table {table_number}, row {row_number}, column {column}"
                    yield Unit(cell.text, label, method="document")
    elif ext == ".xlsx":
        from openpyxl import load_workbook

        archive_check(path)
        workbook = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        try:
            for sheet in workbook.worksheets:
                sheet.reset_dimensions()
                for row in sheet.iter_rows():
                    if cancelled():
                        raise Cancelled()
                    for cell in row:
                        if cell.value is not None:
                            yield Unit(str(cell.value), f"{sheet.title}!{cell.coordinate}", method="spreadsheet")
        finally:
            workbook.close()
    elif ext in IMAGE_TYPES:
        on_ocr()
        text = read_text(path, ocr, cancelled)
        if text.strip():
            yield Unit(text, "Image", lines=True, method="ocr")
        else:
            warn("Image: OCR found no readable text")
    else:
        raw = bytearray()
        with open_regular(path) as source:
            while len(raw) <= MAX_FILE:
                if cancelled():
                    raise Cancelled()
                chunk = source.read(min(64 * 1024, MAX_FILE + 1 - len(raw)))
                if not chunk:
                    break
                raw.extend(chunk)
        if len(raw) > MAX_FILE:
            raise ValueError("File exceeds the 50 MiB read limit")
        encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        text = raw.decode(encoding)
        if "\x00" in text:
            raise ValueError("Binary or unsupported text encoding")
        yield Unit(text, "", lines=True)


def is_link(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def require_local_path(path):
    """Reject Windows network paths before touching the filesystem."""
    if os.name == "nt":
        from ctypes import windll

        anchor = Path(path).absolute().anchor
        if re.fullmatch(r"\\\\\?\\[a-zA-Z]:\\", anchor):
            anchor = anchor[4:]
        if anchor.startswith("\\\\") or windll.kernel32.GetDriveTypeW(anchor) == 4:
            raise SearchInputError("invalid_path", "Choose a local drive rather than a network location")


def discover(root: Path, report: Report, cancelled: Callable[[], bool], options=None) -> list[Path]:
    options = options or SearchOptions()
    supported = SUPPORTED | (IMAGE_TYPES if options.ocr else frozenset())

    def include(path):
        if path.suffix.lower() not in (options.file_types or supported):
            return False
        if options.filename_pattern and not fnmatch.fnmatchcase(
                path.name.casefold(), options.filename_pattern.casefold()):
            return False
        try:
            return not is_link(path) and path.is_file() and (
                options.modified_after is None or path.stat().st_mtime >= options.modified_after
            )
        except OSError as exc:
            report.issues.append(Issue(str(path), str(exc)))
            return False

    require_local_path(root)
    try:
        if any(is_link(part) for part in (root, *root.parents)):
            raise SearchInputError("invalid_path", "Symbolic-link or junction roots are not supported")
    except FileNotFoundError as exc:
        raise SearchInputError("invalid_path", "Choose an existing file or folder") from exc
    if root.is_file():
        if root.suffix.lower() in IMAGE_TYPES and not options.ocr:
            raise SearchInputError("ocr_required", "Enable local OCR to search images")
        if root.suffix.lower() not in supported:
            raise SearchInputError("unsupported", "Unsupported file type")
        return [root] if include(root) else []
    if not root.is_dir():
        raise SearchInputError("invalid_path", "Choose an existing file or folder")

    def on_error(error):
        report.issues.append(Issue(str(error.filename or root), str(error)))

    found = []
    for base, directories, names in os.walk(root, followlinks=False, onerror=on_error):
        if cancelled():
            break
        safe_directories = []
        for directory in sorted(directories):
            try:
                if not is_link(Path(base, directory)):
                    safe_directories.append(directory)
            except OSError as exc:
                on_error(exc)
        directories[:] = safe_directories
        for name in sorted(names):
            if cancelled():
                return found
            path = Path(base, name)
            if include(path):
                found.append(path)
                if len(found) > options.max_files:
                    return found
    return found


def _location(unit, line_starts, start, end):
    if not unit.lines:
        return unit.label
    first = bisect_right(line_starts, start)
    last = bisect_right(line_starts, end - 1)
    lines = str(first) if first == last else f"{first}–{last}"
    label = f"Line {lines}"
    if not unit.page:
        label += f", column {start - line_starts[first - 1] + 1}"
    return f"{unit.label}, {label}" if unit.label else label


def _extracted(path, warn, options, cancelled, on_ocr=lambda: None, on_page=lambda *_: None):
    total = 0
    with closing(units(path, warn, ocr=options.ocr, cancelled=cancelled, on_ocr=on_ocr, on_page=on_page)) as extracted:
        for number, unit in enumerate(extracted, 1):
            if cancelled():
                raise Cancelled()
            if number > MAX_UNITS or total + len(unit.text) > MAX_TOTAL_TEXT:
                warn("Extraction stopped at the per-file text or unit limit")
                break
            if len(unit.text) > MAX_UNIT:
                warn(f"{unit.label or 'File'}: text exceeds 2 million character limit")
                continue
            total += len(unit.text)
            yield unit


@lru_cache(maxsize=1)
def _extraction_signature():
    packages = ("pypdf", "pypdfium2", "python-docx", "openpyxl", "lxml", "defusedxml")
    return "3:" + ":".join(version(name) for name in packages)


def _source_units(path, warn, options, cancelled, on_ocr=None, on_page=None):
    if path.suffix.lower() in {".pdf", ".docx", ".xlsx"} | IMAGE_TYPES:
        from .worker import iter_extract

        with closing(iter_extract(path, options, cancelled, warn, on_ocr=on_ocr, on_page=on_page)) as records:
            for record in records:
                yield Unit(**record)
    else:
        yield from _extracted(path, warn, options, cancelled)


def _cached_units(path, warn, options, cancelled, cache, report, on_ocr, on_page):
    if cache is None:
        yield from _source_units(path, warn, options, cancelled, on_ocr, on_page)
        return
    digest = None
    touched = False
    try:
        digest = fingerprint(path, cancelled, MAX_FILE)
        records = cache.get(path, _extraction_signature(), digest)
        if records is not None:
            from .worker import _unit_is_valid

            if (not isinstance(records, list) or len(records) > MAX_UNITS
                    or not all(_unit_is_valid(record) for record in records)
                    or sum(len(record["text"]) for record in records) > MAX_TOTAL_TEXT):
                raise ValueError("Invalid cached extraction")
            if path.suffix.lower() == ".pdf" and any(
                record["page"] != page or record["label"] != f"Page {page}"
                or not record["lines"] or record["method"] != "pdf-text"
                for page, record in enumerate(records, 1)
            ):
                raise ValueError("Invalid cached PDF page coverage")
            cached = [Unit(**record) for record in records]
            report.cache_hits += 1
            yield from cached
            return
    except (OSError, sqlite3.Error, ValueError, TypeError, RecursionError) as exc:
        warn(f"Cache unavailable for this file ({type(exc).__name__}); scanning source")
        digest = None
    report.cache_misses += 1

    def extraction_warning(message):
        nonlocal touched
        touched = True
        warn(message)

    records = []
    with closing(_source_units(path, extraction_warning, options, cancelled, on_ocr, on_page)) as extracted:
        for unit in extracted:
            if digest:
                records.append(asdict(unit))
            yield unit
    if digest and not touched and not cancelled():
        try:
            if fingerprint(path, cancelled, MAX_FILE) == digest:
                cache.put(path, _extraction_signature(), digest, records)
        except (OSError, sqlite3.Error, ValueError) as exc:
            warn(f"Could not save extraction to cache ({type(exc).__name__})")


def search(root: str | Path, query: str, mode: str = "flexible", threshold: float = .85,
           cancelled: Callable[[], bool] = lambda: False,
           progress: Callable[[int, int, str], None] = lambda *_: None,
           *, options: SearchOptions | None = None,
           ocr_progress: Callable[[int, int, str], None] | None = None,
           page_progress: Callable[[int, int, str], None] | None = None,
           first_match: Callable[[Hit], None] | None = None) -> Report:
    try:
        target = prepare(query, mode, threshold)
    except ValueError as exc:
        if mode == "regex" and query.strip():
            raise SearchInputError("invalid_regex", str(exc)) from exc
        raise
    options = options or SearchOptions(max_files=MAX_FILES, max_results=MAX_RESULTS)
    report = Report()
    files = discover(Path(root).expanduser().absolute(), report, cancelled, options)
    cache = options.session_cache if options.ocr is None else None
    disk_cache = None
    if persistent_cache_allowed() and options.cache_path is not None and options.ocr is None and files:
        try:
            require_local_path(options.cache_path)
            cache = disk_cache = ExtractionCache(options.cache_path)
        except (OSError, sqlite3.Error, ValueError) as exc:
            report.issues.append(Issue(str(root), f"Cache unavailable ({type(exc).__name__}); scanning source"))
    try:
        return _search_files(root, files, target, mode, threshold, cancelled, progress, options, cache, report,
                             ocr_progress, page_progress, first_match)
    finally:
        if disk_cache is not None:
            disk_cache.close()


def _search_files(root, files, target, mode, threshold, cancelled, progress, options, cache, report,
                  ocr_progress, page_progress, first_match):
    stopped_discovery = len(files) > options.max_files
    if stopped_discovery:
        files = files[:options.max_files]
        report.issues.append(Issue(str(root), f"Reached the {options.max_files}-file discovery limit"))
    report.files_found = len(files)
    report_chars = 0
    for path in files:
        if cancelled():
            break
        report.files_attempted += 1
        progress(report.files_attempted, len(files), str(path))

        def warn(message):
            report.issues.append(Issue(str(path), message))

        def ocr_started():
            ocr_progress(report.files_attempted, len(files), str(path))

        def pdf_page(count, total):
            page_progress(count, total, str(path))

        try:
            if is_link(path) or not path.is_file():
                warn("File changed after discovery")
                continue
            if path.stat().st_size > MAX_FILE:
                warn("File exceeds 50 MiB safety limit")
                continue
            units_for_file = _cached_units(path, warn, options, cancelled, cache, report,
                                           ocr_started if ocr_progress else None,
                                           pdf_page if page_progress else None)
            with closing(units_for_file):
                for unit in units_for_file:
                    line_starts = array("I", [0])
                    if unit.lines:
                        line_starts.extend(match.end() for match in _NEWLINES.finditer(unit.text))
                    try:
                        for start, end, score in matches(unit.text, target, mode, threshold, cancelled):
                            if cancelled():
                                raise Cancelled()
                            preview_start, preview_end = max(0, start - 160), min(len(unit.text), end + 160)
                            if end - start > MAX_MATCH_TEXT:
                                warn("Match exceeded the 16,384-character reporting limit")
                                continue
                            report_chars += 3 * (end - start) + 480
                            if report_chars > MAX_REPORT_CHARS:
                                warn("Reached the report text limit")
                                report.truncated = True
                                break
                            report.hits.append(Hit(
                                str(path), _location(unit, line_starts, start, end), unit.text[start:end],
                                " ".join(unit.text[max(0, start - 80):end + 80].split()), score,
                                unit.page, start, end, unit.text[preview_start:preview_end], preview_start, unit.method,
                            ))
                            if first_match and len(report.hits) == 1:
                                first_match(report.hits[0])
                            if len(report.hits) >= min(options.max_results, MAX_RESULTS):
                                report.truncated = True
                                break
                    except TimeoutError:
                        warn(f"{unit.label or 'File'}: regular expression timed out")
                    if report.truncated:
                        break
        except Cancelled:
            report.cancelled = True
            break
        except Exception as exc:
            warn(f"{type(exc).__name__}: {exc}")
        if report.truncated:
            break
    report.cancelled = report.cancelled or cancelled()
    report.truncated = report.truncated or stopped_discovery
    return report


_CSV_FIELDS = dict(path="Path", location="Location", matched="Matched text", context="Context",
                   score="Similarity", page="Page", start="Start", end="End", method="Extraction")
EXPORT_FIELDS = (*_CSV_FIELDS, "preview", "preview_start")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


def _safe_csv(value):
    if not isinstance(value, str):
        return value
    normalized = unicodedata.normalize("NFKC", value)
    first = next((char for char in normalized if not char.isspace() and unicodedata.category(char) != "Cf"), "")
    return "'" + value if first in _FORMULA_PREFIXES or normalized.startswith(_FORMULA_PREFIXES) else value


def export(report: Report, destination: str | Path, *, redact_paths=False, fields=None) -> None:
    """Write a new report. Redacted exports omit diagnostic strings that may embed paths."""
    path = Path(destination)
    require_local_path(path)
    selected = tuple(fields) if fields is not None else None
    if selected is not None and (not selected or set(selected).difference(EXPORT_FIELDS)):
        raise ValueError("Choose at least one valid export field")
    if redact_paths:
        report = replace(report, hits=[replace(hit, path=Path(hit.path).name) for hit in report.hits], issues=[])
    if path.suffix.lower() == ".json":
        payload = asdict(report)
        if selected is not None:
            payload["hits"] = [{field: hit[field] for field in selected} for hit in payload["hits"]]
        with path.open("x", encoding="utf-8") as output:
            json.dump(payload, output, ensure_ascii=False, indent=2)
    elif path.suffix.lower() == ".csv":
        columns = tuple(_CSV_FIELDS) if selected is None else selected
        with path.open("x", encoding="utf-8-sig", newline="") as output:
            writer = csv.writer(output)
            writer.writerow([_CSV_FIELDS.get(field, field) for field in columns])
            for hit in report.hits:
                writer.writerow([_safe_csv(getattr(hit, field)) for field in columns])
    else:
        raise ValueError("Choose .csv or .json")
