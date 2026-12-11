"""Exercise the real Tk event loop, with exclusively synthetic local data."""
import argparse
import sys
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import tkinter as tk

from filelocator.engine import Report
from filelocator.gui import App


def pump_until(root, condition, label):
    deadline = time.monotonic() + 15
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"Timed out: {label}")
        root.update()
        time.sleep(.015)
    root.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        directory = Path(folder)
        file = directory / "synthetic example.txt"
        original = "Overview\r\nCafé and Target.\r\nAnother TARGET appears here.\r\n".encode()
        file.write_bytes(original)
        root = tk.Tk()
        drop_type = None
        try:
            from tkinterdnd2 import DND_FILES, TkinterDnD
            TkinterDnD._require(root)
            drop_type = DND_FILES
        except (ImportError, RuntimeError):
            pass
        app = App(root, drop_type=drop_type)
        try:
            root.update()
            app.path_entry.focus_force()
            root.update()
            key = {"keycode": 0x46} if sys.platform == "win32" else {"keysym": "f"}
            app.path_entry.event_generate("<KeyPress>", state=4, when="tail", **key)
            root.update()
            assert root.focus_get() == app.query_entry
            app.query_entry.event_generate("<KeyPress>", keysym="Return", when="tail")
            root.update()
            assert app.status_state[0] == "missing_source"
            assert app.drop(SimpleNamespace(data="{" + str(file) + "}")) == "copy"
            assert app.path.get() == str(file)
            app.query.set("target")
            app.toggle_filters()
            app.extensions.set("txt")
            app.start()
            pump_until(root, lambda: len(app.tree.get_children()) == 2, "two search matches")
            assert app.tree.selection() == ("0",)
            assert app.preview.get("highlight.first", "highlight.last") == "Target"
            app.navigate(1)
            assert app.preview.get("highlight.first", "highlight.last") == "TARGET"
            assert "Line 3, column 9" in app.preview.get("1.0", "end")
            app.navigate(-1)
            assert app.preview.get("highlight.first", "highlight.last") == "Target"
            with patch("filelocator.gui.open_file") as open_source:
                app.open_selected()
                open_source.assert_called_once_with(str(file))
            app.sort_results("location")
            assert app.tree.get_children() == ("0", "1")
            app.sort_results("location")
            assert app.tree.get_children() == ("1", "0")
            app.result_filter.set("Line 3")
            pump_until(root, lambda: app.tree.get_children() == ("1",), "filtered row")
            assert app.preview.get("highlight.first", "highlight.last") == "TARGET"
            app.result_filter.set("")
            pump_until(root, lambda: len(app.tree.get_children()) == 2, "filter cleared")

            app.language_box.current(1)
            app.change_language()
            assert app.tree.heading("location")["text"] == "Emplacement"
            assert "Ligne 3, colonne 9" in app.preview.get("1.0", "end")
            app.language_box.current(2)
            app.change_language()
            assert app.query_entry.cget("justify") == "right"
            assert app.tree.heading("match")["text"] == "التطابق"
            assert "سطر 3, عمود 9" in app.preview.get("1.0", "end")
            app.language_box.current(0)
            app.change_language()
            app.theme_box.current(1)
            app.change_theme()
            assert app.preview.cget("background") == "#222a26"
            root.geometry("800x580")
            root.update()
            assert app.tree.winfo_width() > 500
            if args.capture:
                from PIL import ImageGrab

                root.geometry(f"{min(1100, root.winfo_screenwidth()-40)}x{min(760, root.winfo_screenheight()-90)}+20+20")
                root.attributes("-topmost", True)
                root.lift()
                root.update()
                args.capture.parent.mkdir(parents=True, exist_ok=True)
                if sys.platform == "win32":
                    ImageGrab.grab(window=int(root.wm_frame(), 0)).save(args.capture)
                else:
                    x, y = root.winfo_rootx(), root.winfo_rooty()
                    ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + root.winfo_height())).save(args.capture)

            entered = threading.Event()

            def wait_for_cancel(_path, _query, _mode, _threshold, cancelled, _progress, **_options):
                entered.set()
                while not cancelled():
                    time.sleep(.01)
                return Report(cancelled=True)

            with patch("filelocator.gui.search", wait_for_cancel):
                app.start()
                pump_until(root, entered.is_set, "background worker started")
                app.stop_search()
                pump_until(root, lambda: not app.busy, "cancelled")
                assert "Cancelled" in app.status.get()

            app.query.set("no-such-match")
            app.start()
            pump_until(root, lambda: not app.busy, "empty")
            assert "No matches" in app.status.get()
            damaged = directory / "damaged.txt"
            damaged.write_bytes(b"\xff\xf8")
            app.path.set(str(directory))
            app.start()
            pump_until(root, lambda: not app.busy, "incomplete")
            assert app.status_state[0] == "summary"
            assert "incomplete search" in app.status.get()
            assert app.warning_button.instate(["!disabled"])

            app.private.set(True)
            app.cache_enabled.set(True)
            assert app.options().cache_path is None
            app.reset_session()
            assert not app.path.get() and not app.query.get() and not app.report.issues
            assert not app.tree.get_children() and app.preview.get("1.0", "end-1c") == ""
            app.path.set(str(directory / "absent.txt"))
            app.query.set("source")
            app.start()
            pump_until(root, lambda: not app.busy, "error")
            assert app.status_state[0] == "invalid_path"
            assert "Source unavailable" in app.status.get()
            assert file.read_bytes() == original
            print("Desktop smoke PASS (search, highlight, navigation, filters, locales, dark theme, cancel, empty, error)")
            print(f"Native drop target loaded: {bool(drop_type)}; drop callback verified")
        finally:
            app.close()


if __name__ == "__main__":
    main()
