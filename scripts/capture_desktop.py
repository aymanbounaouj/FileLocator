"""Capture the running dashboard with private-free synthetic fixture data."""
import argparse
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import tkinter as tk
from unittest.mock import patch

from PIL import ImageGrab

from benchmark import make_document
from filelocator.gui import App, create_root


def pump(window):
    window.after(25, window.quit)
    window.mainloop()


def capture(window, path):
    window.lift()
    pump(window)
    sleep(.22)
    pump(window)
    if sys.platform == "win32":
        from ctypes import WinDLL, byref, wintypes

        user32 = WinDLL("user32", use_last_error=True)
        # Map the Tk client corners from Tk coordinates to physical screen pixels.
        hwnd = wintypes.HWND(window.winfo_id())
        start = wintypes.POINT(0, 0)
        stop = wintypes.POINT(window.winfo_width(), window.winfo_height())
        for point in (start, stop):
            if not user32.ClientToScreen(hwnd, byref(point)) or not user32.LogicalToPhysicalPointForPerMonitorDPI(hwnd, byref(point)):
                raise RuntimeError("Could not locate the application client area on screen")
        box = start.x, start.y, stop.x, stop.y
    else:
        x, y = window.winfo_rootx(), window.winfo_rooty()
        box = x, y, x + window.winfo_width(), y + window.winfo_height()
    image = ImageGrab.grab(bbox=box, all_screens=True)
    image.convert("RGB").save(path, optimize=True)


def until(root, predicate, description):
    deadline = monotonic() + 25
    while not predicate() and monotonic() < deadline:
        pump(root)
    pump(root)
    if not predicate():
        raise AssertionError(f"Timed out waiting for {description}")


def theme(app, theme_index):
    app.theme_box.current(theme_index)
    app.change_theme()


def search(app, source, query, *, expect=None):
    app.path.set(str(source))
    app.query.set(query)
    app.start()
    until(app.root, lambda: not app.busy, "search completion")
    if expect is not None:
        assert len(app.report.hits) == expect and app.status_state[0] == "summary", app.status_state


def modal(app, command, output, *, ready=lambda _: True):
    before = set(app.root.winfo_children())
    app.root.attributes("-topmost", False)
    command()
    dialog, = [w for w in app.root.winfo_children() if w not in before and isinstance(w, tk.Toplevel)]
    try:
        until(app.root, lambda: ready(dialog), "dialog ready")
        capture(dialog, output)
    finally:
        dialog.destroy()
        app.root.attributes("-topmost", True)


def extra_states(app, output, corpus, arabic):
    root = app.root
    app.navigate(1)
    app.navigate(1)
    assert app.selected().page == 1
    capture(root, output / "04-pdf-highlight.png")
    activity = Path("Example research library")
    activity.mkdir()
    for number in range(10):
        make_document(activity / f"Sample appendix {number:02}.pdf", rows=2)
    app.path.set(str(activity))
    app.query.set("cobalt target")
    app.start()
    pump(root)
    assert app.busy
    capture(root, output / "05-search-in-progress.png")
    assert app.busy, "Busy screenshot must be taken while a search is running"
    app.stop_search()
    until(root, lambda: not app.busy, "cancelled")
    (corpus / "04 Unreadable sample.txt").write_bytes(b"\xff\xf8")
    search(app, corpus, "phrase outside this corpus", expect=0)
    assert app.view.state == "incomplete_empty"
    capture(root, output / "06-incomplete.png")
    search(app, Path("Missing demo document.pdf"), "cobalt")
    assert app.view.state == "invalid_path"
    capture(root, output / "07-invalid-source.png")
    app.path.set(str(corpus))
    app.view.show_options()
    capture(root, output / "08-advanced.png")
    app.filters.grid_remove()
    with patch("filelocator.gui.default_cache_path", return_value=Path("Example app data/FileLocator/extractions.sqlite3")):
        modal(app, app.settings, output / "09-privacy.png")
    with patch.dict(os.environ, {"PATH": str(Path.cwd() / "Empty demo tools")}):
        def ready(dialog):
            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)
            return any(isinstance(w, tk.Text) and "Missing or unsupported" in w.get("1.0", "end")
                       for w in descendants(dialog))
        modal(app, app.ocr_setup, output / "10-ocr.png", ready=ready)
    modal(app, app.help, output / "11-help.png")
    app.language_box.current(2)
    app.change_language()
    theme(app, 0)
    search(app, arabic, "المراجعة", expect=1)
    assert app.preview.get("highlight.first", "highlight.last") == "المراجعة"
    capture(root, output / "13-arabic.png")
    app.language_box.current(0)
    app.change_language()
    root.geometry("800x650+28+28")
    until(root, lambda: root.winfo_width() == 800 and app.view.body.winfo_width() == 800
          and app.pane.cget("orient") == "vertical"
          and app.pane.winfo_width() == app.view.workspace.winfo_width(), "compact dashboard layout")
    search(app, corpus / "01 Review notes.txt", "blueprints", expect=0)
    until(root, lambda: app.view.empty_surface.winfo_width() == app.view.table_area.winfo_width()
          and app.status_heading.winfo_rootx() + app.status_heading.winfo_width() <= root.winfo_rootx() + 800,
          "compact state placement")
    root.withdraw()
    pump(root)
    root.deiconify()
    capture(root, output / "14-compact.png")


def main(output, *, all_states=False):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    original = Path.cwd()
    with TemporaryDirectory(prefix="filelocator-demo-") as folder:
        os.chdir(Path(folder).resolve())
        try:
            corpus = Path("Example documents")
            corpus.mkdir()
            (corpus / "01 Review notes.txt").write_text(
                "Design review\n\nThe cobalt target is the sample delivery milestone.\n"
                "Confirm the scope before handoff.\n", encoding="utf-8")
            (corpus / "02 Milestones.md").write_text(
                "# Example milestones\n\n- Cobalt target confirmed for the next build.\n", encoding="utf-8")
            make_document(corpus / "03 Demo appendix.pdf", rows=2)
            arabic = Path("ملخص Q4 example.txt")
            arabic.write_text("مستند تجريبي\n\nاكتملت المراجعة اليوم (Q4 2026).\nرقم المرجع PDF-24.\n", encoding="utf-8")
            root, drop_type = create_root()
            app = App(root, drop_type=drop_type)
            try:
                width = min(1440, root.winfo_screenwidth() - 48)
                height = min(764, root.winfo_screenheight() - 65)
                root.geometry(f"{width}x{height}+24+24")
                root.attributes("-topmost", True)
                theme(app, 0)
                if all_states:
                    capture(root, output / "01-initial.png")
                search(app, corpus, "unknown sample phrase", expect=0)
                assert app.view.state == "empty"
                capture(root, output / "filelocator-empty.png")
                search(app, corpus, "cobalt target", expect=4)
                assert app.preview.get("highlight.first", "highlight.last") == "cobalt target"
                capture(root, output / "filelocator-search.png")
                theme(app, 1)
                capture(root, output / "filelocator-dark.png")
                if all_states:
                    theme(app, 0)
                    extra_states(app, output, corpus, arabic)
            finally:
                app.close()
        finally:
            os.chdir(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--all", action="store_true", help="Capture additional screenshots of dashboard states")
    args = parser.parse_args()
    main(args.output, all_states=args.all)
