"""Exercise the installed Tk preview with generated multilingual search results."""
from csv import DictReader
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import TclError

from .engine import export, search


CASES = (
    ("arabic-leading", "قائمة (Q4-2026).txt", "البحث المحلي (Q4 2026)."),
    ("latin-leading", "Report-قائمة [2026].txt", "Report Q4: البحث المحلي (٢٠٢٦)."),
    ("isolated-latin", "نتيجة ١٢ (Q4).txt", "البحث المحلي (\u2066Q4 2026\u2069) [١٢]."),
)
MATCH = "البحث"


def _mixed_preview(app, folder, case, check_clipboard):
    name, filename, sample = case
    source = folder / filename
    original = sample.encode("utf-8")
    source.write_bytes(original)
    report = search(source, MATCH, "exact")
    if len(report.hits) != 1 or report.issues or report.cancelled or report.truncated:
        raise ValueError(f"Unexpected document search result in the synthetic {name} fixture")
    hit, = report.hits
    app.report = report
    app.render_results()
    preview = app.preview
    body_start = preview.index("highlight.first linestart")
    preview.see(body_start)
    app.root.update_idletasks()

    offsets = hit.start == sample.index(MATCH) and sample[hit.start:hit.end] == MATCH
    highlight = preview.get("highlight.first", "highlight.last") == MATCH
    preview.tag_add("sel", "highlight.first", "highlight.last")
    copied = None
    if check_clipboard:
        preview.event_generate("<<Copy>>")
        try:
            copied = app.root.clipboard_get() == MATCH
        except TclError:
            copied = False
    preview.tag_remove("sel", "1.0", "end")
    latin = sample.index("Q4")
    boxes = [preview.bbox(f"{body_start}+{offset}c")
             for offset in (hit.start, hit.start + 2, hit.start + 4, latin, latin + 1)]
    x = [box[0] if box is not None else None for box in boxes]
    ordered = (None not in x and len({box[1] for box in boxes}) == 1 and x[0] > x[1] > x[2] and x[3] < x[4])

    exported = folder / f"{name}.csv"
    export(report, exported, fields=("path", "matched"), redact_paths=True)
    with exported.open(encoding="utf-8-sig", newline="") as stream:
        row, = DictReader(stream)
    values = dict(app.tree.item("0"))
    return {"name": name, "x_positions": x, "rtl_arabic_ltr_latin": ordered,
            "source_offsets": offsets, "highlight": highlight, "copy": copied,
            "logical_preview": preview.get(body_start, "end-1c") == sample,
            "logical_filename": values["values"][0] == filename,
            "export": row["Matched text"] == MATCH and row["Path"] == filename,
            "unchanged": source.read_bytes() == original}


def _capture_preview(app, destination):
    from ctypes import wintypes, windll
    from PIL import ImageGrab

    app.path.set(Path(app.report.hits[0].path).name)
    app.query.set(MATCH)
    app.root.update_idletasks()
    ancestor = windll.user32.GetAncestor
    ancestor.argtypes = (wintypes.HWND, wintypes.UINT)
    ancestor.restype = wintypes.HWND
    handle = ancestor(app.root.winfo_id(), 2)
    if not handle:
        return False
    try:
        with ImageGrab.grab(window=handle) as image, destination.open("xb") as target:
            image.save(target, format="PNG")
        return True
    except OSError:
        return False


def assess_tk_preview(app, *, check_clipboard=True, snapshot=None):
    labels = []
    for language in ("en", "fr", "ar"):
        app.lang = language
        app._localize()
        labels.append(app.text("search"))

    with TemporaryDirectory(prefix="kezunor-mixed-review-") as directory:
        samples = [_mixed_preview(app, Path(directory), case, check_clipboard) for case in CASES]

    core = {str(widget) for widget in (app.path_entry, app.query_entry, app.go)}
    current = app.path_entry
    seen = set()
    while current is not None and str(current) not in seen:
        seen.add(str(current))
        current = current.tk_focusNext()
    photographed = snapshot is not None and os.name == "nt" and _capture_preview(app, snapshot)
    return {"tk_version": app.root.tk.call("package", "require", "Tk"),
            "tk_scaling": float(app.root.tk.call("tk", "scaling")),
            "localized_search_labels": len(set(labels)), "mixed_script_cases": samples,
            "synthetic_preview_screenshot": photographed,
            "arabic_preview_rtl": all(case["rtl_arabic_ltr_latin"] for case in samples),
            "logical_preview_preserved": all(case["logical_preview"] and case["logical_filename"] for case in samples),
            "all_core_fields_in_focus_cycle": core <= seen}
