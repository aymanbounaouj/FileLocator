"""Check the dashboard layout and live controls using synthetic inputs."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from desktop_smoke import pump_until
from filelocator.engine import SearchInputError
from filelocator.gui import App, create_root
from filelocator.ocr import IMAGE_TYPES


VIEWPORTS = ((1024, 768), (1366, 768), (1920, 1080), (2560, 1440))


def within_window(root, widget):
    assert widget.winfo_ismapped(), str(widget)
    x = widget.winfo_rootx() - root.winfo_rootx()
    y = widget.winfo_rooty() - root.winfo_rooty()
    assert 0 <= x <= root.winfo_width() - widget.winfo_width(), (str(widget), x, widget.winfo_width())
    assert 0 <= y <= root.winfo_height() - widget.winfo_height(), (str(widget), y, widget.winfo_height())


def settle(root):
    root.after(700, root.quit)
    root.mainloop()


def verify_layout():
    for scale in (1, 1.25, 1.5, 2):
        root, drag = create_root()
        root.tk.call("tk", "scaling", scale * 96 / 72)
        app = App(root, drop_type=drag)
        try:
            root.maxsize(3500, 2500)
            settle(root)
            for width, height in VIEWPORTS:
                root.geometry(f"{width}x{height}+0+0")
                settle(root)
                actual = root.winfo_width(), root.winfo_height()
                assert actual == (width, height), (scale, (width, height), actual)
                controls = {"search": app.go, "path": app.path_entry, "query": app.query_entry,
                            "clear": app.view.clear, "warnings": app.warning_button, "previous": app.previous_button,
                            "export": app.save, "actions": app.result_actions}
                for name, widget in controls.items():
                    try:
                        within_window(root, widget)
                    except AssertionError as error:
                        print([(str(w), w.winfo_geometry(), w.winfo_ismapped(), w.winfo_reqwidth()) for w in
                               (app.view.body, app.view.main, app.view.form, app.view.query_line, widget)])
                        raise AssertionError((scale, actual, name, app.view.layout_mode)) from error
                assert app.view.results.winfo_width() > 0 and app.view.detail.winfo_width() > 0
                if app.pane.cget("orient") == "horizontal":
                    assert app.view.detail.winfo_width() > 160
            print(f"Tk layout passed at {scale:.0%} scaling across all four requested client sizes")
        finally:
            app.close()


def verify_controls():
    with TemporaryDirectory(prefix="filelocator-dashboard-smoke-") as area:
        directory = Path(area).resolve()
        source = directory / "ملخص Q4 example.txt"
        original = "ملف تجريبي\r\nاكتملت المراجعة (Q4 2026).\r\n".encode()
        source.write_bytes(original)
        root, drag = create_root()
        root.tk.call("tk", "scaling", 96 / 72)
        app = App(root, drop_type=drag)
        try:
            root.geometry("1366x768+0+0")
            settle(root)
            with patch("filelocator.gui.filedialog.askopenfilename", return_value=str(source)):
                app.view.source_menu.invoke(0)
            assert app.path.get() == str(source)
            app.query.set("demo")
            app.view.clear.invoke()
            assert app.query.get() == "" and app.view.clear.instate(["disabled"])
            app.view.mode_buttons[1].invoke()
            assert app.mode.get() == "exact" and app.mode_box.current() == 0
            app.view.group_values["image_filter"].set(True)
            app.view.toggle_group("image_filter")
            assert app.options().ocr and app.options().file_types == IMAGE_TYPES
            app.ocr.set(False)
            assert app.view.group_values["image_filter"].get()
            try:
                app.options()
            except SearchInputError as error:
                assert error.state == "unsupported"
            else:
                raise AssertionError("Turning OCR off must not broaden an image-only search")
            app.view.group_values["image_filter"].set(False)
            app.view.toggle_group("image_filter")
            app.view.group_values["text_filter"].set(True)
            app.view.toggle_group("text_filter")
            assert ".txt" in app.options().file_types and ".pdf" not in app.options().file_types
            app.language_box.current(2)
            app.change_language()
            settle(root)
            assert app.view.side.winfo_rootx() > app.view.main.winfo_rootx(), (
                app.view.side.winfo_geometry(), app.view.main.winfo_geometry(), app.view.layout_mode,
                app.view.side.grid_info(), app.view.main.grid_info())
            assert app.view.detail.winfo_rootx() < app.view.results.winfo_rootx()
            app.query.set("المراجعة")
            app.go.invoke()
            pump_until(root, lambda: not app.busy, "RTL search")
            assert app.tree.selection() == ("0",)
            assert app.preview.get("highlight.first", "highlight.last") == "المراجعة"
            assert app.selected().location == "Line 2, column 8"
            app.copy_field("matched")
            assert root.clipboard_get() == "المراجعة"
            app.result_filter.set("absent")
            pump_until(root, lambda: app.view.filtered, "result filter empty")
            app.view.actions["reset_filter"].invoke()
            pump_until(root, lambda: not app.view.filtered and app.selected() is not None, "clear result filter")
            assert source.read_bytes() == original
            app.query.set("unmatched")
            app.go.invoke()
            pump_until(root, lambda: not app.busy, "definitive empty result")
            assert app.view.state == "empty" and app.view.empty_surface.winfo_ismapped()
            app.view.actions["check_options"].invoke()
            settle(root)
            assert app.filters.winfo_ismapped()
            app.toggle_filters()
            app.language_box.current(0)
            app.change_language()
            root.geometry("800x650+0+0")
            settle(root)
            assert app.pane.cget("orient") == "vertical"
            assert app.pane.winfo_width() == app.view.workspace.winfo_width()
            for widget in (app.go, app.path_entry, app.tree, app.view.preview_heading):
                within_window(root, widget)
        finally:
            app.close()
    print("Dashboard controls, synthetic Arabic source, RTL navigation, recovery and source integrity passed")


if __name__ == "__main__":
    verify_layout()
    verify_controls()
