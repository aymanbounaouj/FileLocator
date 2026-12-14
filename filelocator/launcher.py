"""Dispatch GUI startup and subprocess roles in source and frozen builds."""
import json
from importlib.util import find_spec
from pathlib import Path
import sys
from time import monotonic

from .worker import WORKER_FLAG
from .distribution import distribution_channel, managed_updates
from .cache import cache_paths
from .store_probe import PROBE_FLAG

SMOKE_FLAG = "--filelocator-desktop-smoke"


def _desktop_smoke(folder, output, *, ocr=False):
    # Invoked by packaging verification with a generated corpus.
    from .gui import App, create_root
    import tkinter as tk

    root, drop_type = create_root()
    app = App(root, drop_type=drop_type)
    deadline = monotonic() + 35
    app.path.set(folder)
    app.query.set("portable marker")
    app.ocr.set(ocr)
    app.start()

    def check():
        if app.busy and monotonic() < deadline:
            root.after(50, check)
            return
        data = {"matches": len(app.report.hits), "methods": sorted(h.method for h in app.report.hits),
                "warnings": len(app.report.issues), "highlighting": False, "drag_and_drop": bool(drop_type),
                "busy": app.busy, "backend": "tk",
                "pages": sorted(hit.page for hit in app.report.hits if hit.page is not None),
                "distribution": distribution_channel(), "updates_managed": managed_updates(),
                "cache_namespaces": [path.parent.name for path in cache_paths()]}
        if app.tree.exists("0"):
            app.tree.selection_set("0")
            app.details()
            try:
                data["highlighting"] = app.preview.get("highlight.first", "highlight.last") == "portable marker"
            except tk.TclError:
                pass
        if data["distribution"] == "store":
            data["desktop_quality"] = _store_tk_quality(app)
        try:
            with Path(output).open("x", encoding="utf-8") as receipt:
                json.dump(data, receipt)
        finally:
            app.close()

    root.after(50, check)
    root.mainloop()
    return 0


def _store_tk_quality(app):
    """Measure the real frozen preview without changing the user's preferences."""
    labels = []
    for language in ("en", "fr", "ar"):
        app.lang = language
        app._localize()
        labels.append(app.text("search"))
    sample = "البحث المحلي (Q4 2026)."
    preview = app.preview
    preview.configure(state="normal")
    preview.delete("1.0", "end")
    preview.insert("1.0", sample, "rtl")
    preview.configure(state="disabled")
    preview.see("1.0")
    app.root.update_idletasks()
    indexes = (0, 2, 4, sample.index("Q"), sample.index("Q") + 1)
    positions = [preview.bbox(f"1.{offset}") for offset in indexes]
    x = [box[0] if box else None for box in positions]
    rtl = None not in x and x[0] > x[1] > x[2] and x[3] < x[4]
    core = {str(widget) for widget in (app.path_entry, app.query_entry, app.go)}
    current = app.path_entry.tk_focusNext()
    seen = set()
    while current is not None and str(current) not in seen:
        seen.add(str(current))
        current = current.tk_focusNext()
    return {"localized_search_labels": len(set(labels)), "arabic_preview_rtl": rtl,
            "arabic_mixed_run_x": x, "logical_preview_preserved": preview.get("1.0", "end-1c") == sample,
            "all_core_fields_in_focus_cycle": core <= seen}


def _qt_smoke(folder, output, *, ocr=False):
    from PySide6.QtCore import QTimer

    from .desktop_style import THEMES
    from .qt_desktop import Desktop, create_application
    from .qt_preview import Preview

    application = create_application()
    window = Desktop()
    window.show()
    window.path.setText(folder)
    window.query.setText("portable marker")
    window.ocr.setChecked(ocr)
    window.start()
    deadline = monotonic() + 35

    def check():
        if window.busy and monotonic() < deadline:
            QTimer.singleShot(50, check)
            return
        ranges = window.preview.extraSelections()
        highlighted = bool(ranges and window.preview.selected_source(ranges[-1].cursor) == "portable marker")
        sample = Preview()
        sample.colors = THEMES["light"]
        sample.display("اكتملت المراجعة اليوم (Q4 2026).", match=(7, 15))
        sample.document().setTextWidth(430)
        sample.document().documentLayout().documentSize()
        line = sample.document().firstBlock().layout().lineAt(0)
        bidi = line.isValid() and line.cursorToX(1)[0] > line.cursorToX(8)[0] > line.cursorToX(16)[0]
        data = {"matches": len(window.report.hits), "methods": sorted(hit.method for hit in window.report.hits),
                "warnings": len(window.report.issues), "highlighting": highlighted, "drag_and_drop": True,
                "busy": window.busy, "backend": "qt", "bidi": bidi,
                "pages": sorted(hit.page for hit in window.report.hits if hit.page is not None),
                "distribution": distribution_channel(), "updates_managed": window.updates.managed,
                "cache_namespaces": [path.parent.name for path in cache_paths()]}
        try:
            with Path(output).open("x", encoding="utf-8") as receipt:
                json.dump(data, receipt)
        except OSError:
            application.exit(1)
        finally:
            window.close()

    QTimer.singleShot(50, check)
    return application.exec()


def main():
    args = sys.argv[1:]
    if args[:1] == [WORKER_FLAG]:
        from .worker import main as parse
        return parse(args[1:])
    if args[:1] == [PROBE_FLAG] and len(args) == 4 and args[-1] in ("seed", "retained", "reinstalled", "ocr"):
        from .store_probe import read_probe

        return read_probe(*args[1:])
    fallback = args[:1] == ["--tk"]
    if fallback:
        args = args[1:]
    use_qt = not fallback and find_spec("PySide6") is not None
    if args[:1] == [SMOKE_FLAG] and (len(args) == 3 or args[3:] == ["--ocr"]):
        smoke = _qt_smoke if use_qt else _desktop_smoke
        return smoke(*args[1:3], ocr=len(args) == 4)
    if use_qt:
        from .qt_desktop import main as gui
        return gui()
    from .gui import main as gui
    return gui()
