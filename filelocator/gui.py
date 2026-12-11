"""Tk desktop frontend. Only the UI thread accesses Tk."""
from datetime import date, datetime, time
import os
from pathlib import Path
import queue
import sqlite3
import subprocess
import sys
import threading
import time as clock
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .engine import Report, SearchOptions, export, is_link, search
from .i18n import LANGUAGES, translate
from .matching import MODES
from .ocr import OCR
from .cache import clear_cache, default_cache_path

THEMES = {
    "light": dict(bg="#f5f6f4", surface="#ffffff", text="#1d2522", muted="#4e6057",
                  edge="#bcc8c0", accent="#12624e", selected="#d9eee5", mark="#fbe3a2", mark_ink="#302100"),
    "dark": dict(bg="#171d1b", surface="#222a26", text="#edf4ef", muted="#abbdb3",
                 edge="#53635a", accent="#a5e2c9", selected="#304e42", mark="#785319", mark_ink="#fff6de"),
}
OPENABLE = {".pdf", ".docx", ".xlsx", ".txt", ".md", ".csv", ".log"}


def open_file(path):
    source = Path(path)
    if any(is_link(part) for part in (source, *source.parents)) or not source.is_file():
        raise OSError("The original file is no longer available at this location.")
    if sys.platform == "win32":
        os.startfile(str(source))
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(source)])


class App:
    def __init__(self, root, *, drop_type=None):
        self.root = root
        root.title("FileLocator")
        width, height = min(1100, root.winfo_screenwidth() - 40), min(760, root.winfo_screenheight() - 90)
        root.geometry(f"{width}x{height}")
        root.minsize(min(780, width), min(550, height))
        self.path = tk.StringVar()
        self.query = tk.StringVar()
        self.mode = tk.StringVar(value="flexible")
        self.lang = "en"
        self.theme = "light"
        self.status = tk.StringVar()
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
        self.render_epoch = 0
        self.labels = {}
        self.status_state = ("initial", {})
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self._build()
        self._apply_theme()
        self._localize()
        self.query_entry.focus_set()
        if drop_type:
            self.path_entry.drop_target_register(drop_type)
            self.path_entry.dnd_bind("<<Drop>>", self.drop)
        root.bind("<Control-f>", lambda _: self.query_entry.focus_set())
        root.bind("<Control-l>", lambda _: self.path_entry.focus_set())
        root.bind("<Control-o>", lambda _: self.choose(False))
        root.bind("<Control-Shift-O>", lambda _: self.choose(True))
        root.bind("<Escape>", lambda _: self.stop_search())
        root.bind("<Alt-Left>", lambda _: self.navigate(-1))
        root.bind("<Alt-Right>", lambda _: self.navigate(1))
        self.poll_id = root.after(60, self.poll)
        root.protocol("WM_DELETE_WINDOW", self.close)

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
        ttk.Label(header, text="FileLocator", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.language_box = ttk.Combobox(header, values=list(LANGUAGES.values()), width=11, state="readonly")
        self.language_box.current(0)
        self.language_box.grid(row=0, column=1, padx=(4, 6))
        self.language_box.bind("<<ComboboxSelected>>", self.change_language)
        self.theme_box = ttk.Combobox(header, width=8, state="readonly")
        self.theme_box.grid(row=0, column=2)
        self.theme_box.bind("<<ComboboxSelected>>", self.change_theme)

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
        self.mode_box = ttk.Combobox(form, width=19, state="readonly")
        self.mode_box.grid(row=1, column=2, sticky="ew", padx=6)
        self.mode_box.bind("<<ComboboxSelected>>", self.change_mode)
        self.go = self.button(form, "search", self.start, style="Accent.TButton")
        self.go.grid(row=1, column=3, sticky="ew")
        self.filters = ttk.Frame(main, padding=(8, 4, 8, 8))
        self.filters.grid(row=2, column=0, sticky="ew")
        self.filters.columnconfigure((0, 1, 2), weight=1)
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
        ttk.Checkbutton(self.filters, textvariable=ocr_label, variable=self.ocr).grid(row=3, column=2, sticky="w", padx=4)
        cache_label = self.labels.setdefault("cache", tk.StringVar())
        self.cache_box = ttk.Checkbutton(self.filters, textvariable=cache_label, variable=self.cache_enabled,
                                         command=self.confirm_cache)
        self.cache_box.grid(row=4, column=0, sticky="w", padx=4)
        self.cache_clear = self.button(self.filters, "cache_clear", self.clear_cache)
        self.cache_clear.grid(row=4, column=1, sticky="w", padx=4)
        self.filters.grid_remove()

        tools = ttk.Frame(main)
        tools.grid(row=3, column=0, sticky="ew", pady=(2, 10))
        left = ttk.Frame(tools)
        left.pack(side="left")
        self.button(left, "filters", self.toggle_filters).grid(row=0, column=0, padx=(0, 5))
        self.stop = self.button(left, "cancel", self.stop_search, state="disabled")
        self.stop.grid(row=0, column=1, padx=(0, 5))
        self.button(left, "warnings", self.warnings).grid(row=0, column=2)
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

        pane = ttk.Panedwindow(main, orient="vertical")
        pane.grid(row=4, column=0, sticky="nsew")
        table = ttk.Frame(pane)
        pane.add(table, weight=3)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        columns = ("source", "location", "match", "method", "score")
        self.tree = ttk.Treeview(table, columns=columns, show="headings", selectmode="browse")
        self.tree.grid(row=0, column=0, sticky="nsew")
        for name, width, minimum in zip(columns, (205, 180, 290, 105, 65), (100, 120, 175, 80, 60)):
            self.tree.column(name, width=width, minwidth=minimum, stretch=name in ("source", "match"))
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(xscrollcommand=horizontal.set)
        self.tree.bind("<<TreeviewSelect>>", self.details)
        self.tree.bind("<Double-1>", lambda _: self.open_selected())
        self.tree.bind("<Return>", lambda _: self.open_selected())

        detail = ttk.Frame(pane, padding=(0, 8, 0, 0))
        pane.add(detail, weight=2)
        detail.columnconfigure(0, weight=1)
        detail.rowconfigure(1, weight=1)
        self.label(detail, "preview", style="Preview.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.preview = tk.Text(detail, height=6, wrap="word", state="disabled", padx=10, pady=8,
                               relief="flat", highlightthickness=1, font="TkDefaultFont", takefocus=True)
        self.preview.grid(row=1, column=0, sticky="nsew")
        preview_scroll = ttk.Scrollbar(detail, orient="vertical", command=self.preview.yview)
        preview_scroll.grid(row=1, column=1, sticky="ns")
        self.preview.configure(yscrollcommand=preview_scroll.set)
        status = ttk.Frame(main)
        status.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        status.columnconfigure(0, weight=1)
        ttk.Label(status, textvariable=self.status, style="Status.TLabel", wraplength=670).grid(row=0, column=0, sticky="w")
        self.bar = ttk.Progressbar(status, mode="determinate", length=117)
        self.bar.grid(row=0, column=1, sticky="e", padx=(8, 0))

    def _apply_theme(self):
        color = THEMES[self.theme]
        self.root.configure(bg=color["bg"])
        self.style.configure(".", background=color["bg"], foreground=color["text"], font="TkDefaultFont",
                             bordercolor=color["edge"], focuscolor=color["accent"])
        self.style.configure("Title.TLabel", font=("TkDefaultFont", 21, "bold"))
        self.style.configure("Preview.TLabel", font=("TkDefaultFont", 10, "bold"))
        self.style.configure("Status.TLabel", foreground=color["muted"])
        self.style.configure("TButton", padding=(8, 4))
        primary_bg = "#12624e" if self.theme == "light" else "#304e42"
        self.style.configure("Accent.TButton", background=primary_bg, foreground="#ffffff")
        self.style.map("Accent.TButton", background=[("active", "!disabled", "#235c4b")],
                       foreground=[("disabled", color["muted"]), ("!disabled", "#ffffff")])
        self.style.configure("TEntry", fieldbackground=color["surface"], insertcolor=color["text"], padding=(6, 4))
        self.style.configure("TCombobox", fieldbackground=color["surface"], padding=(4, 3))
        self.style.map("TCombobox", fieldbackground=[("readonly", color["surface"])])
        self.style.configure("Treeview", background=color["surface"], fieldbackground=color["surface"],
                             foreground=color["text"], rowheight=27)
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
        self.theme_box.configure(values=[self.text("light"), self.text("dark")])
        self.theme_box.current(0 if self.theme == "light" else 1)
        self.query_entry.configure(justify="right" if self.lang == "ar" else "left")
        key, values = self.status_state
        if key == "summary":
            self._summary()
        else:
            self.set_status(key, **values)
        for row in self.tree.get_children():
            self.tree.set(row, "method", self.text(self.report.hits[int(row)].method))

    def change_language(self, _event=None):
        self.lang = tuple(LANGUAGES)[self.language_box.current()]
        self._localize()

    def change_theme(self, _event=None):
        self.theme = ("light", "dark")[self.theme_box.current()]
        self._apply_theme()

    def change_mode(self, _event=None):
        self.mode.set(MODES[self.mode_box.current()])

    def set_status(self, key, **values):
        self.status_state = key, values
        self.status.set(self.text(key, **values))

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
            cache_path=default_cache_path() if self.cache_enabled.get() else None,
        )

    def confirm_cache(self):
        if self.cache_enabled.get() and not messagebox.askyesno(
                self.text("cache"), self.text("cache_notice"), parent=self.root):
            self.cache_enabled.set(False)

    def clear_cache(self):
        if self.busy:
            return
        if messagebox.askyesno(self.text("cache_clear"), self.text("cache_clear_confirm"), parent=self.root):
            try:
                clear_cache()
                self.cache_enabled.set(False)
                self.set_status("cache_cleared")
            except (ValueError, OSError, sqlite3.Error) as exc:
                messagebox.showerror(self.text("cache_clear"), str(exc), parent=self.root)

    def start(self):
        if self.busy:
            return
        path, query, mode = self.path.get().strip(), self.query.get(), self.mode.get()
        if not path or not query.strip():
            self.set_status("missing")
            (self.path_entry if not path else self.query_entry).focus_set()
            return
        try:
            options = self.options()
            threshold = float(self.threshold.get().replace(",", ".")) if mode == "fuzzy" else .85
        except (ValueError, OverflowError) as exc:
            self.status.set(f"{self.text('error')} · {exc}")
            return
        self.cancel.clear()
        self.report = Report()
        self.render_epoch += 1
        self.tree.delete(*self.tree.get_children())
        self.show_text("")
        self.go.state(["disabled"])
        self.stop.state(["!disabled"])
        self.save.state(["disabled"])
        self.cache_clear.state(["disabled"])
        self._navigation_state()
        self.bar["value"] = 0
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
            try:
                report = search(path, query, mode, threshold, self.cancel.is_set, progress, options=options)
                self.q.put(("done", report))
            except Exception as exc:
                self.q.put(("error", str(exc)))

        self.worker = threading.Thread(target=run, daemon=True)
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
                if kind == "progress":
                    i, n, name = data
                    self.bar.configure(maximum=max(n, 1), value=i - 1)
                    if not self.cancel.is_set():
                        self.set_status("progress", i=i, n=n, name=name)
                else:
                    self.busy = False
                    self.go.state(["!disabled"])
                    self.stop.state(["disabled"])
                    self.cache_clear.state(["!disabled"])
                    if kind == "error":
                        self.set_status("error")
                        self.status.set(f"{self.status.get()} · {data}")
                    else:
                        self.report = data
                        self._render_rows(self.render_epoch)
                        self.save.state(["!disabled"])
                        self._summary()
                        self.bar.configure(value=data.files_attempted)
        except queue.Empty:
            pass
        self.poll_id = self.root.after(60, self.poll)

    def _render_rows(self, epoch, first=0):
        if epoch != self.render_epoch:
            return
        stop = min(first + 250, len(self.report.hits))
        for i in range(first, stop):
            hit = self.report.hits[i]
            self.tree.insert("", "end", iid=str(i), values=(
                Path(hit.path).name, hit.location, " ".join(hit.matched.split()), self.text(hit.method), f"{hit.score:.0%}",
            ))
        self._navigation_state()
        if stop < len(self.report.hits):
            self.root.after(1, self._render_rows, epoch, stop)

    def _summary(self):
        report = self.report
        count = self.text("done", hits=len(report.hits)) if report.hits else self.text("empty")
        self.status_state = ("summary", {})
        text = self.text("summary", count=count, attempted=report.files_attempted,
                         found=report.files_found, warnings=len(report.issues))
        if report.cancelled:
            text += " · " + self.text("cancelled")
        if report.truncated:
            text += " · " + self.text("limited")
        self.status.set(text)

    def selected(self):
        selected = self.tree.selection()
        return self.report.hits[int(selected[0])] if selected else None

    def _navigation_state(self):
        selected = self.tree.selection()
        index = int(selected[0]) if selected else -1
        self.open_button.state(["!disabled"] if index >= 0 else ["disabled"])
        self.previous_button.state(["!disabled"] if index > 0 else ["disabled"])
        self.next_button.state(["!disabled"] if self.tree.exists(str(index + 1)) else ["disabled"])

    def navigate(self, step):
        selected = self.tree.selection()
        target = int(selected[0]) + step if selected else 0
        if self.tree.exists(str(target)):
            self.tree.selection_set(str(target))
            self.tree.focus(str(target))
            self.tree.see(str(target))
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
        self.show_text(f"{hit.path}\n{hit.location}" if hit else "", hit)
        self._navigation_state()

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

    def warnings(self):
        dialog = tk.Toplevel(self.root)
        dialog.title(self.text("warnings"))
        dialog.geometry("720x340")
        dialog.transient(self.root)
        view = tk.Text(dialog, wrap="word", padx=12, pady=12)
        view.pack(fill="both", expand=True)
        view.insert("end", "\n\n".join(f"{issue.path}\n{issue.message}" for issue in self.report.issues)
                    or self.text("no_warnings"))
        view.configure(state="disabled")
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        view.focus_set()

    def save_report(self):
        name = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".json",
            filetypes=[(self.text("report_json"), "*.json"), (self.text("report_csv"), "*.csv")],
            confirmoverwrite=False,
        )
        if name:
            try:
                export(self.report, name)
                self.set_status("saved")
            except (ValueError, OSError) as exc:
                messagebox.showerror(self.text("export"), str(exc), parent=self.root)

    def close(self):
        self.cancel.set()
        self.root.after_cancel(self.poll_id)
        if self.worker and self.worker.is_alive():
            self.worker.join(timeout=.30)
        self.root.destroy()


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
