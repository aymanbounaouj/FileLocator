"""Desktop workflow helpers shared by the Tk and Qt frontends."""

import os
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic

from .engine import SUPPORTED, SearchInputError, is_link, require_local_path, search
from .ocr import IMAGE_TYPES

OPENABLE = {".pdf", ".docx", ".xlsx", ".txt", ".md", ".csv", ".log"}
GROUPS = {
    "document_filter": frozenset({".docx", ".pdf"}),
    "image_filter": IMAGE_TYPES,
    "sheet_filter": frozenset({".xlsx", ".csv"}),
    "text_filter": SUPPORTED - {".docx", ".pdf", ".xlsx", ".csv"},
}


def open_file(path, *, folder=False):
    source = Path(path)
    require_local_path(source)
    if any(is_link(part) for part in (source, *source.parents)) or not (source.is_dir() if folder else source.is_file()):
        raise OSError("The source is no longer available at this location.")
    if sys.platform == "win32":
        os.startfile(str(source))
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(source)])


def search_task(events, cancel, path, query, mode, threshold, options, search_backend=search):
    last = 0.0

    def progress(count, total, filename):
        nonlocal last
        now = monotonic()
        if now - last >= .08 or count == total:
            events.put(("progress", (count, total, Path(filename).name)))
            last = now

    def ocr_progress(count, total, filename):
        events.put(("ocr_progress", (count, total, Path(filename).name)))

    def page_progress(count, total, filename):
        nonlocal last
        now = monotonic()
        if count in (0, total) or now - last >= .08:
            events.put(("pdf_progress", (count, total, Path(filename).name)))
            last = now

    try:
        report = search_backend(path, query, mode, threshold, cancel.is_set, progress, options=options,
                                ocr_progress=ocr_progress, page_progress=page_progress,
                                first_match=lambda hit: events.put(("first_match", hit)))
        events.put(("done", report))
    except SearchInputError as exc:
        events.put(("error", exc.state))
    except PermissionError:
        events.put(("error", "permission"))
    except Exception:
        events.put(("error", "error"))


def visible_hits(hits, filter_text, sort_order, location, translate_method):
    term = filter_text.strip().casefold()
    visible = [i for i, hit in enumerate(hits) if not term or any(
        term in part.casefold() for part in (Path(hit.path).name, location(hit), hit.matched, translate_method(hit.method))
    )]
    if sort_order:
        column, reverse = sort_order
        sort_keys = {
            "source": lambda hit: Path(hit.path).name.casefold(),
            "location": lambda hit: (hit.path.casefold(), hit.page or 0, hit.start, hit.location),
            "match": lambda hit: hit.matched.casefold(),
            "method": lambda hit: translate_method(hit.method).casefold(),
            "score": lambda hit: hit.score,
        }
        visible.sort(key=lambda i: sort_keys[column](hits[i]), reverse=reverse)
    return visible


def localized_location(hit, lang, translate):
    if lang == "en" or hit.method == "spreadsheet":
        return hit.location
    label = hit.location
    if label.startswith("Image"):
        label = translate("document_image") + label[5:]
    return re.sub(r"\b(Page|Line|column|Paragraph|Table|row) ([0-9]+(?:–[0-9]+)?)",
                  lambda part: translate("document_" + part[1].lower(), number=part[2]), label)


def report_fields(matched, context):
    fields = ["path", "location", "method", "score", "page", "start", "end"]
    if matched:
        fields.append("matched")
    if context:
        fields.append("context")
    return fields
