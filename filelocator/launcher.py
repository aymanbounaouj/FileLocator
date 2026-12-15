"""Dispatch GUI startup and subprocess roles in source and frozen builds."""
import json
from importlib.util import find_spec
from pathlib import Path
import sys
from time import monotonic

from .worker import WORKER_FLAG
from .distribution import distribution_channel, managed_updates
from .cache import cache_paths, remove_retired_store_cache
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
        try:
            with Path(output).open("x", encoding="utf-8") as receipt:
                json.dump(data, receipt)
        finally:
            app.close()

    root.after(50, check)
    root.mainloop()
    return 0


def _qt_smoke(folder, output, *, ocr=False, capture=None):
    from PySide6.QtCore import QEvent, Qt, QTimer
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication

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
        bidi = True
        for text in ("اكتملت المراجعة اليوم (Q4 2026).", "Q4 \u2067اكتملت المراجعة اليوم\u2069 (2026).",
                     "Report: اكتملت المراجعة اليوم [٢٠٢٦]."):
            sample = Preview()
            sample.colors = THEMES["light"]
            begin = text.index("المراجعة")
            end = begin + len("المراجعة")
            sample.display(text, match=(begin, end))
            sample.document().setTextWidth(430)
            sample.document().documentLayout().documentSize()
            line = sample.document().firstBlock().layout().lineAt(0)
            selections = sample.extraSelections()
            bidi &= bool(line.isValid() and line.cursorToX(begin + 1)[0] > line.cursorToX(end - 1)[0]
                         and selections and sample.selected_source(selections[-1].cursor) == text[begin:end])
        window.path.setFocus()
        focused = set()
        if capture:
            for _ in range(40):
                target = QApplication.focusWidget()
                if target is None or target in focused:
                    break
                focused.add(target)
                QApplication.sendEvent(target, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Tab,
                                                         Qt.KeyboardModifier.NoModifier))
            window.path.setText("Demo documents")
            if not window.grab().save(capture):
                application.exit(1)
                window.close()
                return
        data = {"matches": len(window.report.hits), "methods": sorted(hit.method for hit in window.report.hits),
                "warnings": len(window.report.issues), "highlighting": highlighted, "drag_and_drop": True,
                "busy": window.busy, "backend": "qt", "bidi": bidi,
                "keyboard": {window.path, window.query, window.go}.issubset(focused),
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
    if fallback and distribution_channel() == "store":
        return 2
    if fallback:
        args = args[1:]
    use_qt = not fallback and find_spec("PySide6") is not None
    if use_qt and len(args) == 5 and args[:1] == [SMOKE_FLAG] and args[3] == "--capture":
        return _qt_smoke(*args[1:3], capture=args[4])
    if args[:1] == [SMOKE_FLAG] and (len(args) == 3 or args[3:] == ["--ocr"]):
        smoke = _qt_smoke if use_qt else _desktop_smoke
        return smoke(*args[1:3], ocr=len(args) == 4)
    if use_qt:
        from .qt_desktop import main as gui
        return gui()
    if distribution_channel() == "store":
        remove_retired_store_cache()
        return 2
    from .gui import main as gui
    return gui()
