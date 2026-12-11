"""Tk desktop frontend. Only the UI thread accesses Tk."""
from datetime import date, datetime, time
import os
from pathlib import Path
import queue
import re
import sqlite3
import subprocess
import sys
import threading
import time as clock
import tkinter as tk
from tkinter import filedialog, font, messagebox, ttk
import webbrowser

from . import __version__
from .engine import Report, SearchInputError, SearchOptions, export, is_link, require_local_path, search
from .i18n import LANGUAGES, translate
from .matching import MODES
from .ocr import LANGUAGE_CODES, OCR, diagnose
from .cache import cache_size, clear_cache, default_cache_path
from .states import completion_state, issue_state, state_text

THEMES = {
    "light": dict(bg="#f5f6f4", surface="#ffffff", text="#1d2522", muted="#4e6057",
                  edge="#bcc8c0", accent="#12624e", selected="#d9eee5", mark="#fbe3a2", mark_ink="#302100"),
    "dark": dict(bg="#171d1b", surface="#222a26", text="#edf4ef", muted="#abbdb3",
                 edge="#53635a", accent="#a5e2c9", selected="#304e42", mark="#785319", mark_ink="#fff6de"),
}
OPENABLE = {".pdf", ".docx", ".xlsx", ".txt", ".md", ".csv", ".log"}
PROJECT = "https://github.com/aymanbounaouj/FileLocator"


def open_file(path, *, folder=False):
    source = Path(path)
    require_local_path(source)
    if any(is_link(part) for part in (source, *source.parents)) or not (source.is_dir() if folder else source.is_file()):
        raise OSError("The source is no longer available at this location.")
    if sys.platform == "win32":
        os.startfile(str(source))
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(source)])


class App:
    def __init__(self, root, *, drop_type=None):
        self.root = root
        root.title("FileLocator")
        try:
            icon_file = Path(__file__).with_name("icon.png")
            self.icon = tk.PhotoImage(master=root, file=icon_file)
            root.iconphoto(True, self.icon)
        except tk.TclError:
            self.icon = None
        width, height = min(1100, root.winfo_screenwidth() - 40), min(760, root.winfo_screenheight() - 90)
        root.geometry(f"{width}x{height}")
        root.minsize(min(780, width), min(550, height))
        self.path = tk.StringVar()
        self.query = tk.StringVar()
        self.mode = tk.StringVar(value="flexible")
        self.lang = "en"
        self.theme = "light"
        self.theme_choice = "system"
        self.status = tk.StringVar()
        self.guidance = tk.StringVar()
        self.statistics = tk.StringVar()
        self.result_filter = tk.StringVar()
        self.private = tk.BooleanVar()
        self.name_pattern = tk.StringVar()
        self.extensions = tk.StringVar()
        self.modified = tk.StringVar()
        self.threshold = tk.StringVar(value="0.85")
        self.ocr = tk.BooleanVar()
        self.ocr_language = tk.StringVar(value="eng")
        self.cache_enabled = tk.BooleanVar()
        self.q = queue.SimpleQueue()
        self.cancel = threading.Event()
        self.report = Report()
        self.worker = None
        self.busy = False
        self.reset_requested = False
        self.closing = False
        self.sort_order = None
        self.filter_id = None
        self.active_mode = "flexible"
        self.render_epoch = 0
        self.labels = {}
        self.status_state = ("initial", {})
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self._build()
        self._localize()
        self.change_theme()
        self.result_filter.trace_add("write", self.schedule_filter)
        self.query_entry.focus_set()
        if drop_type:
            self.path_entry.drop_target_register(drop_type)
            self.path_entry.dnd_bind("<<Drop>>", self.drop)
        self.bind_shortcuts()
        self.poll_id = root.after(60, self.poll)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<FocusIn>", self.refresh_system_theme, add="+")

    def bind_shortcuts(self):
        tag = "FileLocatorShortcuts"

        def attach(widget):
            widget.bindtags((tag, *widget.bindtags()))
            for child in widget.winfo_children():
                attach(child)

        # Tk entry widgets handle some Ctrl keys before their toplevel sees them.
        shortcuts = {
            "<Control-f>": self.query_entry.focus_set,
            "<Control-l>": self.path_entry.focus_set,
            "<Control-o>": lambda: self.choose(False),
            "<Control-Shift-O>": lambda: self.choose(True),
            "<Escape>": self.stop_search,
            "<Alt-Left>": lambda: self.navigate(-1),
            "<Alt-Right>": lambda: self.navigate(1),
            "<F1>": self.help,
        }
        for sequence, action in shortcuts.items():
            def invoke(_event, command=action):
                command()
                return "break"

            self.root.bind_class(tag, sequence, invoke)
        if sys.platform == "win32":
            def windows_control(event):
                # Some keyboard layouts leave Tk without a Latin keysym for these virtual keys.
                keys = {0x46: "<Control-f>", 0x4C: "<Control-l>", 0x4F: "<Control-o>"}
                key = keys.get(event.keycode)
                if event.keycode == 0x4F and event.state & 1:
                    key = "<Control-Shift-O>"
                if key:
                    shortcuts[key]()
                    return "break"

            self.root.bind_class(tag, "<Control-KeyPress>", windows_control)
        attach(self.root)

    def text(self, key, **values):
        return translate(self.lang, key, **values)

    def label(self, parent, key, **options):
        variable = self.labels.setdefault(key, tk.StringVar())
        return ttk.Label(parent, textvariable=variable, **options)

    def button(self, parent, key, command, **options):
        variable = self.labels.setdefault(key, tk.StringVar())
        return ttk.Button(parent, textvariable=variable, command=command, **options)

    def _build(self):
        main = ttk.Frame(self.root, padding=(22, 16))
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(4, weight=1)
        header = ttk.Frame(main)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.columnconfigure(0, weight=1)
        if self.icon:
            self.header_icon = self.icon.subsample(4)
        else:
            self.header_icon = ""
        ttk.Label(header, text="FileLocator", image=self.header_icon, compound="left",
                  style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.language_box = ttk.Combobox(header, values=list(LANGUAGES.values()), width=11, state="readonly")
        self.language_box.current(0)
        self.language_box.grid(row=0, column=1, padx=(4, 6))
        self.language_box.bind("<<ComboboxSelected>>", self.change_language)
        self.theme_box = ttk.Combobox(header, width=8, state="readonly")
        self.theme_box.grid(row=0, column=2)
        self.theme_box.bind("<<ComboboxSelected>>", self.change_theme)
        self.button(header, "settings", self.settings).grid(row=0, column=3, padx=(8, 0))
        self.button(header, "help", self.help).grid(row=0, column=4, padx=(6, 0))

        form = ttk.Frame(main)
        form.grid(row=1, column=0, sticky="ew")
        form.columnconfigure(1, weight=1)
        self.label(form, "path").grid(row=0, column=0, sticky="w", padx=(0, 14))
        self.path_entry = ttk.Entry(form, textvariable=self.path)
        self.path_entry.grid(row=0, column=1, sticky="ew")
        self.button(form, "file", lambda: self.choose(False)).grid(row=0, column=2, sticky="ew", padx=6)
        self.button(form, "folder", lambda: self.choose(True)).grid(row=0, column=3, sticky="ew")

        self.label(form, "query").grid(row=1, column=0, sticky="w", pady=8, padx=(0, 14))
        self.query_entry = ttk.Entry(form, textvariable=self.query)
        self.query_entry.grid(row=1, column=1, sticky="ew")
        self.query_entry.bind("<Return>", lambda _: self.start())
        self.query_entry.grid_configure(columnspan=2, padx=(0, 6))
        self.go = self.button(form, "search", self.start, style="Accent.TButton")
        self.go.grid(row=1, column=3, sticky="ew")
        self.filters = ttk.Frame(main, padding=(8, 4, 8, 8))
        self.filters.grid(row=2, column=0, sticky="ew")
        self.filters.columnconfigure((0, 1, 2), weight=1)
        self.label(self.filters, "mode").grid(row=2, column=2, sticky="w", padx=4)
        self.mode_box = ttk.Combobox(self.filters, width=16, state="readonly")
        self.mode_box.grid(row=3, column=2, sticky="ew", padx=4)
        self.mode_box.bind("<<ComboboxSelected>>", self.change_mode)
        fields = [
            ("extensions", self.extensions), ("filename", self.name_pattern), ("modified", self.modified),
            ("threshold", self.threshold), ("ocr_language", self.ocr_language),
        ]
        for number, (key, variable) in enumerate(fields):
            row, column = divmod(number, 3)
            self.label(self.filters, key).grid(row=row * 2, column=column, sticky="w", padx=4)
            field = ttk.Entry(self.filters, textvariable=variable, width=14)
            field.grid(row=row * 2 + 1, column=column, sticky="ew", padx=4, pady=(1, 4))
            field.bind("<Return>", lambda _: self.start())
        ocr_label = self.labels.setdefault("ocr", tk.StringVar())
        ttk.Checkbutton(self.filters, textvariable=ocr_label, variable=self.ocr).grid(row=4, column=2, sticky="w", padx=4)
        cache_label = self.labels.setdefault("cache", tk.StringVar())
        self.cache_box = ttk.Checkbutton(self.filters, textvariable=cache_label, variable=self.cache_enabled,
                                         command=self.confirm_cache)
        self.cache_box.grid(row=4, column=0, sticky="w", padx=4)
        self.button(self.filters, "ocr_setup", self.ocr_setup).grid(row=4, column=1, sticky="w", padx=4)
        self.filters.grid_remove()

        tools = ttk.Frame(main)
        tools.grid(row=3, column=0, sticky="ew", pady=(2, 10))
        left = ttk.Frame(tools)
        left.pack(side="left")
        self.button(left, "filters", self.toggle_filters).grid(row=0, column=0, padx=(0, 5))
        self.stop = self.button(left, "cancel", self.stop_search, state="disabled")
        self.stop.grid(row=0, column=1, padx=(0, 5))
        self.warning_button = self.button(left, "warnings", self.warnings, state="disabled")
        self.warning_button.grid(row=0, column=2)
        right = ttk.Frame(tools)
        right.pack(side="right")
        self.save = self.button(right, "export", self.save_report, state="disabled")
        self.save.grid(row=0, column=3, padx=(5, 0))
        self.open_button = self.button(right, "open", self.open_selected, state="disabled")
        self.open_button.grid(row=0, column=2, padx=(5, 0))
        self.previous_button = self.button(right, "previous", lambda: self.navigate(-1), state="disabled")
        self.previous_button.grid(row=0, column=0)
        self.next_button = self.button(right, "next", lambda: self.navigate(1), state="disabled")
        self.next_button.grid(row=0, column=1, padx=(5, 0))

        content = ttk.Frame(main)
        content.grid(row=4, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(1, weight=1)
        banner = ttk.Frame(content, padding=(12, 8))
        banner.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.status_heading = ttk.Label(banner, textvariable=self.status, style="neutral.Heading.TLabel")
        self.status_heading.pack(anchor="w")
        self.status_guidance = ttk.Label(banner, textvariable=self.guidance, style="Status.TLabel", wraplength=680)
        self.status_guidance.pack(anchor="w", pady=(2, 0))

        self.pane = tk.PanedWindow(content, orient="vertical", sashwidth=8, bd=0, opaqueresize=True)
        self.pane.grid(row=1, column=0, sticky="nsew")
        table = ttk.Frame(self.pane)
        self.pane.add(table, minsize=110, stretch="always")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(1, weight=1)
        filter_bar = ttk.Frame(table)
        filter_bar.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        self.label(filter_bar, "filter_results").pack(side="left", padx=(0, 8))
        self.filter_entry = ttk.Entry(filter_bar, textvariable=self.result_filter, width=20, state="disabled")
        self.filter_entry.pack(side="left", fill="x", expand=True)
        columns = ("source", "location", "match", "method", "score")
        self.tree = ttk.Treeview(table, columns=columns, show="headings", selectmode="browse")
        self.tree.grid(row=1, column=0, sticky="nsew")
        for name, width, minimum in zip(columns, (174, 162, 240, 93, 59), (95, 120, 150, 75, 55)):
            self.tree.column(name, width=width, minwidth=minimum, stretch=name in ("source", "match"))
            self.tree.heading(name, command=lambda column=name: self.sort_results(column))
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        horizontal.grid(row=2, column=0, sticky="ew")
        self.tree.configure(xscrollcommand=horizontal.set)
        self.tree.bind("<<TreeviewSelect>>", self.details)
        self.tree.bind("<Double-1>", lambda _: self.open_selected())
        self.tree.bind("<Return>", lambda _: self.open_selected())

        detail = ttk.Frame(self.pane)
        self.pane.add(detail, minsize=100, stretch="always")
        detail.columnconfigure(0, weight=1)
        detail.rowconfigure(1, weight=1)
        self.label(detail, "preview", style="Preview.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.result_menu = tk.Menu(self.root, tearoff=False)
        self.result_actions = ttk.Menubutton(detail, textvariable=self.labels.setdefault("actions", tk.StringVar()),
                                             menu=self.result_menu, state="disabled")
        self.result_actions.grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.preview = tk.Text(detail, height=6, wrap="word", state="disabled", padx=10, pady=8,
                               relief="flat", highlightthickness=1, font="TkDefaultFont", takefocus=True)
        self.preview.grid(row=1, column=0, sticky="nsew")
        preview_scroll = ttk.Scrollbar(detail, orient="vertical", command=self.preview.yview)
        preview_scroll.grid(row=1, column=1, sticky="ns")
        self.preview.configure(yscrollcommand=preview_scroll.set)
        status = ttk.Frame(main)
        status.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        status.columnconfigure(0, weight=1)
        ttk.Label(status, textvariable=self.statistics, style="Status.TLabel").grid(row=0, column=0, sticky="w")
        self.bar = ttk.Progressbar(status, mode="determinate", length=117)
        self.bar.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.bar.grid_remove()
        content.bind("<Configure>", self.resize_content)

    def update_columns(self):
        columns = ("source", "location", "method") if self.pane.cget("orient") == "horizontal" else (
            "source", "location", "match", "method")
        self.tree.configure(displaycolumns=(*columns, "score") if self.active_mode == "fuzzy" else columns)

    def resize_content(self, event):
        scale = float(self.root.tk.call("tk", "scaling"))
        wide = event.width >= 690 * scale
        orientation = "horizontal" if wide else "vertical"
        self.status_guidance.configure(wraplength=max(280, event.width - 32))
        if self.pane.cget("orient") != orientation:
            self.pane.configure(orient=orientation)
            self.update_columns()
            for child, minimum in zip(self.pane.panes(), (350, 250) if wide else (110, 100)):
                self.pane.paneconfigure(child, minsize=minimum)
            self.root.after_idle(self.pane.sash_place, 0, int(event.width * .54) if wide else 0,
                                 0 if wide else max(100, int(event.height * .48)))

    def _apply_theme(self):
        color = THEMES[self.theme]
        self.root.configure(bg=color["bg"])
        self.style.configure(".", background=color["bg"], foreground=color["text"], font="TkDefaultFont",
                             bordercolor=color["edge"], focuscolor=color["accent"], lightcolor=color["edge"],
                             darkcolor=color["edge"], troughcolor=color["surface"], arrowcolor=color["text"])
        family = font.nametofont("TkDefaultFont", root=self.root).actual("family")
        self.style.configure("Title.TLabel", font=(family, 21, "bold"))
        self.style.configure("Preview.TLabel", font=(family, 10, "bold"))
        self.style.configure("Status.TLabel", foreground=color["muted"])
        for kind, ink in (("neutral", color["text"]), ("success", color["accent"]),
                          ("warning", "#805019" if self.theme == "light" else "#ffcb8a")):
            self.style.configure(kind + ".Heading.TLabel", font=(family, 13, "bold"), foreground=ink)
        self.pane.configure(background=color["bg"], sashrelief="groove")
        self.style.configure("TButton", padding=(8, 4))
        for style in ("TButton", "TMenubutton"):
            self.style.map(style, background=[("disabled", color["bg"]), ("active", color["selected"])],
                           foreground=[("disabled", color["muted"])])
        primary_bg = "#12624e" if self.theme == "light" else "#304e42"
        self.style.configure("Accent.TButton", background=primary_bg, foreground="#ffffff")
        self.style.map("Accent.TButton", background=[("active", "!disabled", "#235c4b")],
                       foreground=[("disabled", color["muted"]), ("!disabled", "#ffffff")])
        self.style.configure("TEntry", fieldbackground=color["surface"], insertcolor=color["text"], padding=(6, 4))
        self.style.configure("TCombobox", fieldbackground=color["surface"], padding=(4, 3))
        self.style.map("TCombobox", fieldbackground=[("readonly", color["surface"])])
        self.style.configure("Treeview", background=color["surface"], fieldbackground=color["surface"],
                             foreground=color["text"],
                             rowheight=font.nametofont("TkDefaultFont", root=self.root).metrics("linespace") + 10)
        self.style.map("Treeview", background=[("selected", color["selected"])],
                       foreground=[("selected", color["text"])])
        self.style.configure("Treeview.Heading", padding=(6, 5))
        self.style.configure("Horizontal.TProgressbar", background=color["accent"])
        self.preview.configure(background=color["surface"], foreground=color["text"],
                               selectbackground=color["selected"], selectforeground=color["text"],
                               highlightbackground=color["edge"], highlightcolor=color["accent"])
        self.preview.tag_configure("highlight", background=color["mark"], foreground=color["mark_ink"])
        self.preview.tag_configure("source", foreground=color["muted"])

    def _localize(self):
        for key, variable in self.labels.items():
            variable.set(self.text(key))
        for column in self.tree["columns"]:
            self.tree.heading(column, text=self.text(column))
        self.mode_box.configure(values=[self.text(key) for key in MODES])
        self.mode_box.current(MODES.index(self.mode.get()))
        self.theme_box.configure(values=[self.text(key) for key in ("light", "dark", "system")])
        self.theme_box.current(("light", "dark", "system").index(self.theme_choice))
        self.query_entry.configure(justify="right" if self.lang == "ar" else "left")
        self.result_menu.delete(0, "end")
        for key, command in (
            ("open_folder", self.open_folder), ("copy_match", lambda: self.copy_field("matched")),
            ("copy_location", lambda: self.copy_field("location")), ("copy_path", lambda: self.copy_field("path")),
        ):
            self.result_menu.add_command(label=self.text(key), command=command)
        key, values = self.status_state
        if key == "summary":
            self._summary()
        else:
            self.set_status(key, **values)
        for row in self.tree.get_children():
            hit = self.report.hits[int(row)]
            self.tree.set(row, "method", self.text(hit.method))
            self.tree.set(row, "location", self.location(hit))
        self.update_columns()
        if self.tree.selection():
            self.details()

    def change_language(self, _event=None):
        self.lang = tuple(LANGUAGES)[self.language_box.current()]
        self._localize()

    def change_theme(self, _event=None):
        self.theme_choice = ("light", "dark", "system")[self.theme_box.current()]
        self.theme = self.theme_choice if self.theme_choice != "system" else "light"
        if self.theme_choice == "system" and sys.platform == "win32":
            import winreg

            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                    if winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0:
                        self.theme = "dark"
            except OSError:
                pass
        self._apply_theme()

    def refresh_system_theme(self, event):
        if event.widget is self.root and self.theme_choice == "system" and sys.platform == "win32":
            self.change_theme()

    def change_mode(self, _event=None):
        self.mode.set(MODES[self.mode_box.current()])

    def set_status(self, key, **values):
        self.status_state = key, values
        self.paint_status(key, **values)

    def paint_status(self, key, **values):
        color, title, guidance = state_text(self.lang, key, **values)
        self.status_heading.configure(style=color + ".Heading.TLabel")
        self.status.set(title)
        self.guidance.set(guidance)

    def toggle_filters(self):
        if self.filters.winfo_ismapped():
            self.filters.grid_remove()
        else:
            self.filters.grid()

    def choose(self, folder):
        options = {"parent": self.root, "title": self.text("path")}
        chosen = filedialog.askdirectory(**options) if folder else filedialog.askopenfilename(**options)
        if chosen:
            self.path.set(chosen)
            self.query_entry.focus_set()

    def drop(self, event):
        try:
            paths = self.root.tk.splitlist(event.data)
        except tk.TclError:
            return "refuse_drop"
        try:
            if paths:
                require_local_path(paths[0])
        except SearchInputError:
            self.set_status("invalid_path")
            return "refuse_drop"
        if paths and Path(paths[0]).exists():
            self.path.set(paths[0])
            self.query_entry.focus_set()
            return "copy"
        return "refuse_drop"

    def options(self):
        value = self.modified.get().strip()
        modified = datetime.combine(date.fromisoformat(value), time.min).timestamp() if value else None
        return SearchOptions(
            frozenset(self.extensions.get().replace(",", " ").split()),
            self.name_pattern.get().strip(), modified,
            ocr=OCR(self.ocr_language.get().strip()) if self.ocr.get() else None,
            cache_path=default_cache_path() if self.cache_enabled.get() and not self.private.get() else None,
        )

    def confirm_cache(self):
        if self.private.get() or self.busy:
            self.cache_enabled.set(False)
            return
        if self.cache_enabled.get() and not messagebox.askyesno(
                self.text("cache"), self.text("cache_notice"), parent=self.root):
            self.cache_enabled.set(False)
        if self.cache_enabled.get():
            self.set_status("cache_active")

    def clear_cache(self):
        if self.busy:
            return False
        if messagebox.askyesno(self.text("cache_clear"), self.text("cache_clear_confirm"), parent=self.root):
            try:
                require_local_path(default_cache_path())
                clear_cache()
                self.cache_enabled.set(False)
                self.set_status("cache_cleared")
                return True
            except (ValueError, OSError, sqlite3.Error) as exc:
                self.set_status("cache_unavailable")
                self.guidance.set(f"{self.guidance.get()} · {exc}")
        return False

    def start(self):
        if self.busy:
            return
        path, query, mode = self.path.get().strip(), self.query.get(), self.mode.get()
        if not path or not query.strip():
            self.set_status("missing_source" if not path else "missing_query")
            (self.path_entry if not path else self.query_entry).focus_set()
            return
        try:
            options = self.options()
            threshold = float(self.threshold.get().replace(",", ".")) if mode == "fuzzy" else .85
        except SearchInputError as exc:
            self.set_status(exc.state)
            return
        except (ValueError, OverflowError):
            self.set_status("error")
            return
        self.cancel.clear()
        self.clear_results()
        self.go.state(["disabled"])
        self.stop.state(["!disabled"])
        self.cache_box.state(["disabled"])
        self.active_mode = mode
        self.update_columns()
        self.bar.grid()
        self.set_status("working")
        self.busy = True

        def run():
            last = 0.0

            def progress(count, total, filename):
                nonlocal last
                now = clock.monotonic()
                if now - last >= .08 or count == total:
                    self.q.put(("progress", (count, total, Path(filename).name)))
                    last = now

            def ocr_progress(count, total, filename):
                self.q.put(("ocr_progress", (count, total, Path(filename).name)))

            try:
                report = search(path, query, mode, threshold, self.cancel.is_set, progress, options=options,
                                ocr_progress=ocr_progress)
                self.q.put(("done", report))
            except SearchInputError as exc:
                self.q.put(("error", exc.state))
            except PermissionError:
                self.q.put(("error", "permission"))
            except Exception:
                self.q.put(("error", "error"))

        self.worker = threading.Thread(target=run)
        self.worker.start()

    def stop_search(self):
        if self.busy:
            self.cancel.set()
            self.stop.state(["disabled"])
            self.set_status("cancelling")

    def poll(self):
        try:
            for _ in range(150):
                kind, data = self.q.get_nowait()
                if kind in ("progress", "ocr_progress"):
                    i, n, name = data
                    self.bar.configure(maximum=max(n, 1), value=i - 1)
                    if not self.cancel.is_set():
                        self.set_status(kind, i=i, n=n, name=name)
                else:
                    self.busy = False
                    self.go.state(["!disabled"])
                    self.stop.state(["disabled"])
                    self.cache_box.state(["disabled" if self.private.get() else "!disabled"])
                    self.bar.grid_remove()
                    if self.closing:
                        self.finish_close()
                        return
                    if self.reset_requested:
                        self.reset_requested = False
                        self.clear_session()
                    elif kind == "error":
                        self.set_status(data)
                    else:
                        self.report = data
                        self.render_results()
                        self.save.state(["!disabled"] if data.hits or data.issues else ["disabled"])
                        self.warning_button.state(["!disabled"] if data.issues else ["disabled"])
                        self.filter_entry.state(["!disabled"] if data.hits else ["disabled"])
                        self._summary()
                        self.bar.configure(value=data.files_attempted)
        except queue.Empty:
            pass
        self.poll_id = self.root.after(60, self.poll)

    def sort_results(self, column):
        reverse = self.sort_order == (column, False)
        self.sort_order = column, reverse
        self.render_results()

    def schedule_filter(self, *_):
        if getattr(self, "filter_id", None):
            self.root.after_cancel(self.filter_id)
        self.filter_id = self.root.after(120, self.render_results)

    def render_results(self):
        self.filter_id = None
        self.render_epoch += 1
        chosen = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        hits = self.report.hits
        term = self.result_filter.get().strip().casefold()
        visible = [i for i, hit in enumerate(hits) if not term or any(
            term in part.casefold() for part in (Path(hit.path).name, self.location(hit), hit.matched, self.text(hit.method))
        )]
        if self.sort_order:
            column, reverse = self.sort_order
            sort_keys = {
                "source": lambda hit: Path(hit.path).name.casefold(),
                "location": lambda hit: (hit.path.casefold(), hit.page or 0, hit.start, hit.location),
                "match": lambda hit: hit.matched.casefold(),
                "method": lambda hit: self.text(hit.method).casefold(),
                "score": lambda hit: hit.score,
            }
            visible.sort(key=lambda i: sort_keys[column](hits[i]), reverse=reverse)
        preferred = int(chosen[0]) if chosen and int(chosen[0]) in visible else next(iter(visible), None)
        self._render_rows(self.render_epoch, visible, preferred)
        if not visible:
            self.show_text(self.text("filtered_out") if hits else "")

    def _render_rows(self, epoch, visible, preferred, first=0):
        if epoch != self.render_epoch:
            return
        stop = min(first + 180, len(visible))
        for i in visible[first:stop]:
            hit = self.report.hits[i]
            self.tree.insert("", "end", iid=str(i), values=(
                Path(hit.path).name, self.location(hit), " ".join(hit.matched.split()), self.text(hit.method),
                f"{hit.score:.0%}" if self.active_mode == "fuzzy" else "—",
            ))
        if preferred is not None and self.tree.exists(str(preferred)) and not self.tree.selection():
            self.tree.selection_set(str(preferred))
            self.tree.focus(str(preferred))
            self.tree.see(str(preferred))
            self.details()
        self._navigation_state()
        if stop < len(visible):
            self.root.after(1, self._render_rows, epoch, visible, preferred, stop)

    def _summary(self):
        report = self.report
        self.status_state = ("summary", {})
        self.paint_status(completion_state(report), hits=len(report.hits))
        self.statistics.set(self.text("summary", count=self.text("done", hits=len(report.hits)),
                         attempted=report.files_attempted,
                         found=report.files_found, warnings=len(report.issues))
        )

    def selected(self):
        selected = self.tree.selection()
        return self.report.hits[int(selected[0])] if selected else None

    def _navigation_state(self):
        selected = self.tree.selection()
        row = selected[0] if selected else ""
        self.open_button.state(["!disabled"] if row else ["disabled"])
        self.result_actions.state(["!disabled"] if row else ["disabled"])
        self.previous_button.state(["!disabled"] if row and self.tree.prev(row) else ["disabled"])
        self.next_button.state(["!disabled"] if row and self.tree.next(row) else ["disabled"])

    def navigate(self, step):
        selected = self.tree.selection()
        if selected:
            target = (self.tree.next if step > 0 else self.tree.prev)(selected[0])
        else:
            target = next(iter(self.tree.get_children()), "")
        if target:
            self.tree.selection_set(target)
            self.tree.focus(target)
            self.tree.see(target)
            self.details()

    def show_text(self, text, hit=None):
        widget = self.preview
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        if hit:
            widget.insert("end", text + "\n\n", "source")
            start = hit.start - hit.preview_start
            end = start + hit.end - hit.start
            widget.insert("end", hit.preview[:start])
            widget.insert("end", hit.preview[start:end], "highlight")
            widget.insert("end", hit.preview[end:])
            widget.see("highlight.first")
        else:
            widget.insert("end", text)
        widget.configure(state="disabled")

    def details(self, _event=None):
        hit = self.selected()
        self.show_text(f"{Path(hit.path).name}\n{self.location(hit)}" if hit else "", hit)
        self._navigation_state()

    def location(self, hit):
        if self.lang == "en" or hit.method == "spreadsheet":
            return hit.location
        label = hit.location
        if label.startswith("Image"):
            label = self.text("document_image") + label[5:]
        return re.sub(r"\b(Page|Line|column|Paragraph|Table|row) ([0-9]+(?:–[0-9]+)?)",
                      lambda part: self.text("document_" + part[1].lower(), number=part[2]), label)

    def open_selected(self):
        hit = self.selected()
        if not hit:
            return
        try:
            if Path(hit.path).suffix.lower() not in OPENABLE:
                raise ValueError(self.text("unsafe_open"))
            open_file(hit.path)
        except (OSError, ValueError) as exc:
            messagebox.showerror(self.text("open"), str(exc), parent=self.root)

    def open_folder(self):
        if hit := self.selected():
            try:
                open_file(str(Path(hit.path).parent), folder=True)
            except (OSError, ValueError):
                self.set_status("invalid_path")

    def copy_field(self, field):
        if hit := self.selected():
            self.root.clipboard_clear()
            self.root.clipboard_append(getattr(hit, field))

    def dialog(self, key):
        dialog = tk.Toplevel(self.root)
        dialog.title(self.text(key))
        dialog.transient(self.root)
        dialog.configure(background=THEMES[self.theme]["bg"])
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.text(key), style="neutral.Heading.TLabel").pack(anchor="w", pady=(0, 10))
        return dialog, frame

    def paragraph(self, parent, key, **values):
        ttk.Label(parent, text=self.text(key, **values), wraplength=480,
                  justify="right" if self.lang == "ar" else "left").pack(fill="x", pady=(0, 8))

    def close_dialog(self, dialog, frame):
        ttk.Button(frame, text=self.text("close"), command=dialog.destroy).pack(anchor="e", pady=(8, 0))

    def help(self):
        dialog, frame = self.dialog("help")
        for key in ("first_steps", "locations_help", "troubleshoot"):
            self.paragraph(frame, key)
        controls = ttk.Frame(frame)
        controls.pack(fill="x")
        ttk.Button(controls, text=self.text("ocr_setup"), command=self.ocr_setup).pack(side="left")
        ttk.Button(controls, text=self.text("about"), command=self.about).pack(side="left", padx=6)
        self.close_dialog(dialog, frame)

    def about(self):
        dialog, frame = self.dialog("about")
        ttk.Label(frame, text=f"FileLocator {__version__}  ·  MIT").pack(anchor="w", pady=(0, 6))
        for key, suffix in (("repository", ""), ("downloads", "/releases"), ("report_security", "/security")):
            ttk.Button(frame, text=self.text(key), command=lambda path=suffix: webbrowser.open(PROJECT + path)
                       ).pack(fill="x", pady=(0, 4))
        self.close_dialog(dialog, frame)

    def settings(self):
        dialog, frame = self.dialog("privacy")
        self.paragraph(frame, "privacy_info")
        self.paragraph(frame, "privacy_limits")
        badge = tk.StringVar(master=dialog)
        location = default_cache_path()
        ttk.Label(frame, textvariable=badge, style="Preview.TLabel").pack(anchor="w")
        entry = ttk.Entry(frame)
        entry.insert(0, str(location))
        entry.state(["readonly"])
        entry.pack(fill="x", pady=(5, 10))
        controls = []

        def refresh():
            if not dialog.winfo_exists():
                return
            try:
                require_local_path(location)
                size = self.text("privacy_size", size=f"{cache_size(location):,} B")
            except (ValueError, OSError):
                size = self.text("unavailable")
            active = "cache_ocr_off" if self.ocr.get() and self.cache_enabled.get() else (
                "cache_on" if self.cache_enabled.get() and not self.private.get() else "cache_off")
            badge.set(f"{self.text(active)}  ·  {size}")
            cache_toggle.state(["disabled" if self.private.get() or self.busy else "!disabled"])
            for control in controls:
                control.state(["disabled" if self.busy else "!disabled"])
            dialog.after(400, refresh)

        def private_changed():
            self.cache_enabled.set(False)
            self.cache_box.state(["disabled" if self.private.get() or self.busy else "!disabled"])
            if self.private.get() and self.busy:
                self.reset_session()

        ttk.Checkbutton(frame, text=self.text("private"), variable=self.private,
                        command=private_changed).pack(anchor="w")
        cache_toggle = ttk.Checkbutton(frame, text=self.text("cache"), variable=self.cache_enabled,
                                       command=self.confirm_cache)
        cache_toggle.pack(anchor="w", pady=(6, 0))
        clear_button = ttk.Button(frame, text=self.text("cache_clear"), command=self.clear_cache)
        clear_button.pack(fill="x", pady=(6, 0))
        controls.append(clear_button)
        ttk.Button(frame, text=self.text("reset_session"), command=self.reset_session).pack(fill="x", pady=(6, 0))

        def clear_data():
            if self.clear_cache():
                self.reset_session()
                self.set_status("cache_cleared")

        clear_data_button = ttk.Button(frame, text=self.text("clear_data"), command=clear_data)
        clear_data_button.pack(fill="x", pady=(6, 0))
        controls.append(clear_data_button)
        self.close_dialog(dialog, frame)
        refresh()

    def ocr_setup(self):
        dialog, frame = self.dialog("ocr_setup")
        self.paragraph(frame, "ocr_help")
        output = tk.Text(frame, width=62, height=8, wrap="word", padx=8, pady=8, state="disabled",
                         font="TkDefaultFont", background=THEMES[self.theme]["surface"],
                         foreground=THEMES[self.theme]["text"])
        output.pack(fill="both", expand=True, pady=(0, 8))

        def display(value):
            output.configure(state="normal")
            output.delete("1.0", "end")
            output.insert("end", value)
            output.configure(state="disabled")

        def check():
            result = queue.SimpleQueue()
            display(self.text("ocr_checking"))
            button.state(["disabled"])

            def collect():
                try:
                    result.put(diagnose())
                except OSError:
                    result.put({})

            threading.Thread(target=collect).start()

            def update():
                try:
                    values = result.get_nowait()
                except queue.Empty:
                    dialog.after(75, update)
                    return
                lines = []
                for name, (path, version, okay, languages) in values.items():
                    lines.append(f"{name} {version or ''} · {self.text('available' if okay else 'unavailable')}")
                    if path:
                        lines.append(path)
                    if name == "tesseract":
                        lines.extend(f"{code} · {self.text('available' if code in languages else 'unavailable')}"
                                     for code in LANGUAGE_CODES)
                display("\n".join(lines) or self.text("unavailable"))
                button.state(["!disabled"])

            dialog.after(75, update)

        button = ttk.Button(frame, text=self.text("ocr_check"), command=check)
        button.pack(anchor="w")
        self.close_dialog(dialog, frame)
        check()

    def warnings(self):
        dialog = tk.Toplevel(self.root)
        dialog.title(self.text("warnings"))
        dialog.geometry("720x340")
        dialog.transient(self.root)
        view = tk.Text(dialog, wrap="word", padx=12, pady=12)
        view.pack(fill="both", expand=True)
        def describe(issue):
            _, title, action = state_text(self.lang, issue_state(issue.message))
            return f"{title}\n{issue.path}\n{action}\n{issue.message}"

        view.insert("end", "\n\n".join(map(describe, self.report.issues)) or self.text("no_warnings"))
        view.configure(state="disabled")
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        view.focus_set()

    def save_report(self):
        if self.busy or not (self.report.hits or self.report.issues):
            return
        dialog, frame = self.dialog("export")
        dialog.grab_set()
        self.paragraph(frame, "export_notice")
        flags = [tk.BooleanVar(master=dialog, value=value) for value in (True, True, False)]
        for key, flag in zip(("redact_paths", "include_text", "include_context"), flags):
            ttk.Checkbutton(frame, text=self.text(key), variable=flag).pack(anchor="w", pady=(0, 4))

        def proceed():
            redact, matched, context = (flag.get() for flag in flags)
            dialog.destroy()
            self.write_report(redact, matched, context)

        ttk.Button(frame, text=self.text("continue"), command=proceed, style="Accent.TButton").pack(anchor="w")
        self.close_dialog(dialog, frame)

    def write_report(self, redact, matched, context):
        name = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".json",
            filetypes=[(self.text("report_json"), "*.json"), (self.text("report_csv"), "*.csv")],
            confirmoverwrite=False,
        )
        if name:
            try:
                fields = ["path", "location", "method", "score", "page", "start", "end"]
                if matched:
                    fields.append("matched")
                if context:
                    fields.append("context")
                export(self.report, name, redact_paths=redact, fields=fields)
                self.set_status("saved")
            except (ValueError, OSError):
                self.set_status("export_failed")

    def clear_results(self):
        if self.filter_id:
            self.root.after_cancel(self.filter_id)
            self.filter_id = None
        self.report = Report()
        self.render_epoch += 1
        self.tree.delete(*self.tree.get_children())
        self.result_filter.set("")
        self.show_text("")
        for button in (self.save, self.warning_button, self.filter_entry):
            button.state(["disabled"])
        self._navigation_state()
        self.bar["value"] = 0
        self.statistics.set("")

    def clear_session(self):
        self.path.set("")
        self.query.set("")
        self.name_pattern.set("")
        self.extensions.set("")
        self.modified.set("")
        self.clear_results()
        self.set_status("initial")
        self.path_entry.focus_set()

    def reset_session(self):
        self.clear_session()
        if self.busy:
            self.reset_requested = True
            self.stop_search()

    def finish_close(self):
        self.root.after_cancel(self.poll_id)
        self.root.destroy()

    def close(self):
        self.closing = True
        self.cancel.set()
        if self.busy:
            self.stop_search()
        else:
            self.finish_close()


def create_root():
    root = tk.Tk()
    drop_type = None
    try:
        from tkinterdnd2 import DND_FILES, TkinterDnD
        TkinterDnD._require(root)  # Load the optional native extension into this interpreter.
        drop_type = DND_FILES
    except (ImportError, RuntimeError, tk.TclError):
        pass
    return root, drop_type


def main():
    root, drop_type = create_root()
    App(root, drop_type=drop_type)
    root.mainloop()
