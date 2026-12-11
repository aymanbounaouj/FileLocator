"""Dispatch GUI startup and subprocess roles in source and frozen builds."""
import json
from pathlib import Path
import sys
from time import monotonic

from .worker import WORKER_FLAG

SMOKE_FLAG = "--filelocator-desktop-smoke"


def _desktop_smoke(folder, output):
    # Invoked by packaging verification with a generated corpus.
    from .gui import App, create_root
    import tkinter as tk

    root, drop_type = create_root()
    app = App(root, drop_type=drop_type)
    deadline = monotonic() + 35
    app.path.set(folder)
    app.query.set("portable marker")
    app.start()

    def check():
        if app.busy and monotonic() < deadline:
            root.after(50, check)
            return
        data = {"matches": len(app.report.hits), "methods": sorted(h.method for h in app.report.hits),
                "warnings": len(app.report.issues), "highlighting": False, "drag_and_drop": bool(drop_type),
                "busy": app.busy}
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


def main():
    args = sys.argv[1:]
    if args[:1] == [WORKER_FLAG]:
        from .worker import main as parse
        return parse(args[1:])
    if args[:1] == [SMOKE_FLAG] and len(args) == 3:
        return _desktop_smoke(*args[1:])
    from .gui import main as gui
    return gui()
