"""Reference-led desktop layout. Search and persistence stay in the application controller."""

import tkinter as tk
from tkinter import ttk

from .desktop_logic import GROUPS
from .desktop_style import DesktopPanel, DesktopStyle, MIN_CONTROL, SPACE, THEMES
from .i18n import LANGUAGES, release_status
from .identity import AUTHOR, PRODUCT_DISPLAY
from .matching import MODES


class DesktopView:
    def __init__(self, app):
        self.app = app
        self.style = DesktopStyle(app.root, app.style)
        self.px = self.style.px
        self.spacing = tuple(self.px(amount) for amount in SPACE)
        self.decorations = []
        self.rtl = False
        self.narrow = False
        self.empty = True
        self.filtered = False
        self.state = "initial"
        self.layout_mode = None
        self.art_mode = None
        self.sash_manual = False
        self.sash_job = None
        self._build()

    def icon(self, widget, glyph, tone="text"):
        self.decorations.append((widget, glyph, tone))
        return widget

    def button(self, parent, key, command, glyph, *, tone="text", **kwargs):
        return self.icon(self.app.button(parent, key, command, compound="left", **kwargs), glyph, tone)

    def label(self, parent, key, glyph, **kwargs):
        return self.icon(self.app.label(parent, key, compound="left", **kwargs), glyph)

    def _build(self):
        a = self.app
        xs, sm, md, lg, xl, _ = self.spacing
        shell = ttk.Frame(a.root)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)
        self.header = ttk.Frame(shell, padding=(lg, sm), style="Chrome.TFrame")
        self.header.grid(row=0, column=0, sticky="ew")
        self._build_header()
        self.body = ttk.Frame(shell)
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.rowconfigure(0, weight=1)
        self.side = ttk.Frame(self.body, padding=(sm, md), style="Side.TFrame")
        self.side.pack_propagate(False)
        self._build_side()
        self.main = ttk.Frame(self.body, padding=(md, md, md, md))
        self.main.columnconfigure(0, weight=1)
        self.main.rowconfigure(3, weight=1)
        self._build_search()
        self._build_toolbar()
        self.workspace = ttk.Frame(self.main)
        self.workspace.grid(row=3, column=0, sticky="nsew", pady=(lg, 0))
        a.pane = tk.PanedWindow(self.workspace, orient="horizontal", sashwidth=sm, bd=0, opaqueresize=True)
        a.pane.place(relwidth=1, relheight=1)
        a.pane.bind("<Configure>", self.schedule_sash)
        a.pane.bind("<Destroy>", self.cancel_sash)
        a.pane.bind("<ButtonPress-1>", self._sash_pressed, add="+")
        self._build_results()
        self._build_preview()
        self._build_footer(shell)
        self.position(True)
        self.body.bind("<Configure>", self._resize)
        self.table_area.bind("<Configure>", self._resize_empty)

    def _build_header(self):
        a = self.app
        xs, sm, md, lg, _, _ = self.spacing
        self.brand = ttk.Frame(self.header, style="Chrome.TFrame")
        if a.icon:
            a.header_icon = a.icon.subsample(max(2, round(128 / self.px(38))))
            ttk.Label(self.brand, image=a.header_icon, style="Chrome.TLabel").pack(side="left", padx=(0, sm))
        ttk.Label(self.brand, text=PRODUCT_DISPLAY, style="Brand.TLabel").pack(side="left")
        self.subtitle = a.label(self.header, "dashboard_subtitle", style="Summary.TLabel")
        self.header_tools = ttk.Frame(self.header, style="Chrome.TFrame")
        a.language_box = ttk.Combobox(self.header_tools, values=list(LANGUAGES.values()), width=10, state="readonly")
        a.language_box.current(0)
        a.language_box.pack(side="left", padx=(0, sm))
        a.language_box.bind("<<ComboboxSelected>>", a.change_language)
        a.theme_box = ttk.Combobox(self.header_tools, width=8, state="readonly")
        a.theme_box.pack(side="left", padx=(0, md))
        a.theme_box.bind("<<ComboboxSelected>>", a.change_theme)
        self.button(self.header_tools, "settings", a.settings, "settings").pack(side="left", padx=(0, sm))
        self.button(self.header_tools, "help", a.help, "help").pack(side="left")

    def _build_side(self):
        a = self.app
        xs, sm, md, lg, _, _ = self.spacing
        active_page = self.button(self.side, "search", lambda: a.query_entry.focus_set(), "search",
                                  style="Nav.TButton")
        active_page.state(["selected"])
        active_page.pack(fill="x", pady=(0, lg))
        self.label(self.side, "search_modes", "layers", style="SidebarTitle.TLabel").pack(fill="x", padx=sm, pady=(0, xs))
        self.mode_buttons = []
        for mode in ("flexible", "exact", "normalized", "fuzzy", "regex"):
            label = a.labels.setdefault(mode, tk.StringVar(master=a.root))
            button = ttk.Radiobutton(self.side, textvariable=label, value=mode, variable=a.mode,
                                     command=self.sync_mode, style="Mode.TRadiobutton")
            button.pack(fill="x")
            self.mode_buttons.append(button)
        ttk.Separator(self.side).pack(fill="x", padx=xs, pady=md)
        self.label(self.side, "quick_filters", "filter", style="SidebarTitle.TLabel").pack(fill="x", padx=sm, pady=(0, xs))
        self.group_values = {}
        for key in GROUPS:
            value = tk.BooleanVar(master=a.root)
            self.group_values[key] = value
            label = a.labels.setdefault(key, tk.StringVar(master=a.root))
            ttk.Checkbutton(self.side, textvariable=label, variable=value, style="Side.TCheckbutton",
                            command=lambda group=key: self.toggle_group(group)).pack(fill="x", padx=xs)
        a.extensions.trace_add("write", self.sync_groups)

    def _extensions(self):
        text = self.app.extensions.get()
        return {"." + word.casefold().lstrip(".") for word in text.replace(",", " ").split()}

    def sync_groups(self, *_):
        selected = self._extensions()
        for key, values in GROUPS.items():
            self.group_values[key].set(values <= selected)

    def toggle_group(self, key):
        selected = self._extensions()
        if self.group_values[key].get():
            if key == "image_filter":
                self.app.ocr.set(True)
            selected |= GROUPS[key]
        else:
            selected -= GROUPS[key]
        self.app.extensions.set(", ".join(sorted(selected)))

    def sync_mode(self):
        self.app.mode_box.current(MODES.index(self.app.mode.get()))

    def _build_search(self):
        a = self.app
        xs, sm, md, lg, _, _ = self.spacing
        self.form = ttk.Frame(self.main)
        self.form.grid(row=0, column=0, sticky="ew")
        self.path_label = a.label(self.form, "path", style="FieldLabel.TLabel")
        self.query_label = a.label(self.form, "query", style="FieldLabel.TLabel")
        self.path_line = ttk.Frame(self.form)
        self.query_line = ttk.Frame(self.form)
        self.path_line.columnconfigure(0, weight=1)
        self.query_line.columnconfigure(0, weight=1)
        a.path_entry = ttk.Entry(self.path_line, textvariable=a.path, width=1)
        a.path_entry.grid(row=0, column=0, sticky="ew")
        self.source_menu = tk.Menu(a.root, tearoff=False)
        source_picker = ttk.Menubutton(self.path_line, menu=self.source_menu, compound="left",
                                       textvariable=a.labels.setdefault("browse", tk.StringVar(master=a.root)),
                                       takefocus=True)
        self.icon(source_picker, "folder").grid(row=0, column=1, padx=(xs, 0))
        a.query_entry = ttk.Entry(self.query_line, textvariable=a.query, width=1)
        a.query_entry.grid(row=0, column=0, sticky="ew")
        a.query_entry.bind("<Return>", lambda _: a.start())
        self.clear = self.button(self.query_line, "clear_query", self.clear_query, "x")
        self.clear.grid(row=0, column=1, padx=(xs, 0))
        a.query.trace_add("write", self.query_changed)
        self.query_changed()
        a.go = self.button(self.query_line, "search", a.start, "search", style="Accent.TButton", tone="on_primary")
        a.go.grid(row=0, column=2, padx=(sm, 0), ipadx=sm, sticky="ns")
        self._build_advanced()

    def _build_advanced(self):
        a = self.app
        xs, sm, md, _, _, _ = self.spacing
        a.filters = ttk.Frame(self.main, padding=(md, sm), style="Panel.TFrame")
        a.filters.grid(row=2, column=0, sticky="ew", pady=(sm, 0))
        a.filters.columnconfigure((0, 1, 2), weight=1, uniform="filter")
        fields = (("extensions", a.extensions), ("filename", a.name_pattern), ("modified", a.modified),
                  ("threshold", a.threshold), ("ocr_language", a.ocr_language), ("mode", None))
        for index, (key, variable) in enumerate(fields):
            row, column = divmod(index, 3)
            a.label(a.filters, key).grid(row=2 * row, column=column, sticky="w", padx=xs)
            if variable is None:
                widget = a.mode_box = ttk.Combobox(a.filters, width=8, state="readonly")
                widget.bind("<<ComboboxSelected>>", a.change_mode)
            else:
                widget = ttk.Entry(a.filters, textvariable=variable, width=7)
                widget.bind("<Return>", lambda _: a.start())
            widget.grid(row=2 * row + 1, column=column, sticky="ew", padx=xs, pady=(xs, sm))
        ttk.Checkbutton(a.filters, variable=a.ocr,
                        textvariable=a.labels.setdefault("ocr", tk.StringVar(master=a.root))
                        ).grid(row=4, column=2, sticky="w", padx=xs)
        a.cache_box = ttk.Checkbutton(a.filters, variable=a.cache_enabled, command=a.confirm_cache,
                                     textvariable=a.labels.setdefault("cache", tk.StringVar(master=a.root)))
        a.cache_box.grid(row=4, column=0, sticky="w", padx=xs)
        a.button(a.filters, "ocr_setup", a.ocr_setup).grid(row=4, column=1, sticky="w", padx=xs)
        a.filters.grid_remove()

    def _build_toolbar(self):
        a = self.app
        xs, _, _, lg, _, _ = self.spacing
        self.toolbar = ttk.Frame(self.main)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(lg, 0))
        self.toolbar_left = ttk.Frame(self.toolbar)
        self.toolbar_right = ttk.Frame(self.toolbar)
        left, right = self.toolbar_left, self.toolbar_right
        self.advanced = self.button(left, "filters", a.toggle_filters, "tune")
        a.stop = self.button(left, "cancel", a.stop_search, "cancel", state="disabled")
        a.warning_button = self.button(left, "warnings", a.warnings, "warning", state="disabled")
        a.previous_button = self.button(right, "previous", lambda: a.navigate(-1), "left", state="disabled")
        a.next_button = self.button(right, "next", lambda: a.navigate(1), "right", state="disabled")
        a.open_button = self.button(right, "open", a.open_selected, "open", state="disabled")
        a.save = self.button(right, "export", a.save_report, "export", state="disabled")
        for group in (left, right):
            for index, widget in enumerate(group.winfo_children()):
                widget.grid(row=0, column=index, padx=(0 if index == 0 else xs, 0))

    def _build_results(self):
        a = self.app
        _, sm, md, lg, _, _ = self.spacing
        self.results = DesktopPanel(a.pane, self.px)
        card = self.results.content
        card.columnconfigure(0, weight=1)
        card.rowconfigure(2, weight=1)
        self.result_header = ttk.Frame(card, style="Surface.TFrame", padding=(md, sm))
        self.result_header.grid(row=0, column=0, sticky="ew")
        self.result_title = self.label(self.result_header, "results", "list", style="CardTitle.TLabel")
        self.result_title.pack(side="left")
        self.filter_group = ttk.Frame(self.result_header, style="Surface.TFrame")
        self.filter_group.pack(side="right")
        a.filter_entry = ttk.Entry(self.filter_group, textvariable=a.result_filter, width=23, state="disabled")
        a.filter_entry.pack(side="left")
        self.filter_hint = self.label(self.filter_group, "filter_results", "filter", style="Placeholder.TLabel")
        self.filter_hint.bind("<Button-1>", lambda _: a.filter_entry.focus_set())
        a.filter_entry.bind("<FocusIn>", self.filter_display)
        a.filter_entry.bind("<FocusOut>", self.filter_display)
        a.result_filter.trace_add("write", self.filter_display)
        self.filter_display()
        self.notice = ttk.Label(card, textvariable=a.status, padding=(md, sm), style="PanelNote.TLabel")
        self.notice.grid(row=1, column=0, sticky="ew")
        self.notice.grid_remove()
        self.table_area = ttk.Frame(card, style="Surface.TFrame")
        self.table_area.grid(row=2, column=0, sticky="nsew")
        self.table_area.columnconfigure(0, weight=1)
        self.table_area.rowconfigure(0, weight=1)
        columns = ("source", "location", "match", "method", "score")
        a.tree = ttk.Treeview(self.table_area, columns=columns, show="headings", selectmode="browse", height=4)
        a.tree.grid(row=0, column=0, sticky="nsew")
        for name, width, minimum in zip(columns, (246, 170, 185, 110, 60), (95, 105, 115, 78, 45)):
            a.tree.column(name, width=self.px(width), minwidth=self.px(minimum), stretch=name in ("source", "match"))
            a.tree.heading(name, command=lambda column=name: a.sort_results(column), anchor="w")
        self.scrollbar(self.table_area, a.tree, "vertical", row=0, column=1, sticky="ns")
        self.scrollbar(self.table_area, a.tree, "horizontal", row=1, column=0, sticky="ew")
        a.tree.bind("<<TreeviewSelect>>", a.details)
        a.tree.bind("<Double-1>", lambda _: a.open_selected())
        a.tree.bind("<Return>", lambda _: a.open_selected())
        self._build_empty()

    @staticmethod
    def scrollbar(parent, widget, direction, **grid):
        axis = "y" if direction == "vertical" else "x"
        bar = ttk.Scrollbar(parent, orient=direction, command=getattr(widget, axis + "view"))
        bar.grid(**grid)
        widget.configure(**{axis + "scrollcommand": bar.set})

    def _build_empty(self):
        a = self.app
        xs, sm, md, lg, _, _ = self.spacing
        self.empty_surface = ttk.Frame(self.table_area, style="Surface.TFrame")
        self.empty_surface.rowconfigure(0, weight=1)
        self.empty_surface.columnconfigure(0, weight=1)
        self.empty_content = ttk.Frame(self.empty_surface, style="Surface.TFrame", padding=(md, sm))
        self.empty_content.grid(row=0, column=0)
        self.illustration = tk.Canvas(self.empty_content, width=self.px(226), height=self.px(122), highlightthickness=0,
                                      bd=0, takefocus=False)
        self.illustration.grid(row=0, column=0)
        a.status_heading = ttk.Label(self.empty_content, textvariable=a.status, justify="center", anchor="center",
                                     style="neutral.Heading.TLabel")
        a.status_heading.grid(row=1, column=0, pady=(xs, 0))
        a.status_guidance = ttk.Label(self.empty_content, textvariable=a.guidance, justify="center", anchor="center",
                                      style="PanelNote.TLabel", wraplength=self.px(395))
        a.status_guidance.grid(row=2, column=0, pady=(sm, 0))
        self.recovery = ttk.Frame(self.empty_content, style="Surface.TFrame")
        self.recovery.grid(row=3, column=0, pady=(md, 0))
        self.actions = {
            "try_keyword": self.button(self.recovery, "try_keyword", self.focus_query, "search"),
            "check_options": self.button(self.recovery, "check_options", self.show_options, "tune"),
            "verify_source": self.button(self.recovery, "verify_source", self.focus_source, "folder"),
            "warnings": self.button(self.recovery, "warnings", a.warnings, "warning"),
            "ocr_setup": self.button(self.recovery, "ocr_setup", a.ocr_setup, "tune"),
            "reset_filter": self.button(self.recovery, "reset_filter", lambda: a.result_filter.set(""), "x"),
        }

    def _build_preview(self):
        a = self.app
        xs, sm, md, _, _, _ = self.spacing
        self.detail = DesktopPanel(a.pane, self.px)
        card = self.detail.content
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)
        header = ttk.Frame(card, style="Surface.TFrame", padding=(md, sm))
        header.grid(row=0, column=0, sticky="ew")
        self.preview_title = self.label(header, "preview", "file", style="CardTitle.TLabel")
        self.preview_title.pack(side="left")
        self.preview_board = ttk.Frame(card, style="Surface.TFrame")
        self.preview_board.grid(row=1, column=0, sticky="nsew")
        self.preview_board.columnconfigure(0, weight=1)
        self.preview_board.rowconfigure(0, weight=1)
        a.preview = tk.Text(self.preview_board, width=1, height=3, wrap="word", state="disabled",
                            padx=md, pady=md, relief="flat", highlightthickness=1, font="TkDefaultFont",
                            takefocus=True)
        a.preview.grid(row=0, column=0, sticky="nsew")
        self.scrollbar(self.preview_board, a.preview, "vertical", row=0, column=1, sticky="ns")
        self.preview_empty = ttk.Frame(self.preview_board, style="Surface.TFrame")
        self.preview_empty.columnconfigure(0, weight=1)
        self.preview_empty.rowconfigure(0, weight=1)
        box = ttk.Frame(self.preview_empty, style="Surface.TFrame", padding=(sm, xs))
        box.grid(row=0, column=0)
        self.preview_icon = tk.Canvas(box, width=self.px(70), height=self.px(68), bd=0, highlightthickness=0)
        self.preview_heading = a.label(box, "preview_empty", style="PreviewTitle.TLabel", justify="center")
        self.preview_icon.pack(pady=(0, xs))
        self.preview_heading.pack()
        self.preview_note = a.label(box, "preview_empty_hint", style="PanelNote.TLabel",
                                    justify="center", wraplength=self.px(240))
        self.preview_note.pack(pady=(xs, 0))
        self.preview_board.bind("<Configure>", self.resize_preview_placeholder)
        self.show_preview(False)

    def resize_preview_placeholder(self, event):
        if event.height >= self.px(155):
            self.preview_icon.pack(before=self.preview_heading, pady=(0, self.px(4)))
        else:
            self.preview_icon.pack_forget()
        if event.height >= self.px(82):
            self.preview_note.pack(pady=(self.px(4), 0))
        else:
            self.preview_note.pack_forget()

    def _build_footer(self, shell):
        a = self.app
        xs, sm, md, lg, _, _ = self.spacing
        self.footer = ttk.Frame(shell, style="Chrome.TFrame", padding=(lg, xs))
        self.footer.grid(row=2, column=0, sticky="ew")
        self.footer.columnconfigure(0, weight=1)
        self.status_line = tk.StringVar(master=a.root)
        self.footer_text = ttk.Label(self.footer, textvariable=self.status_line, compound="left", style="Summary.TLabel")
        self.icon(self.footer_text, "info").grid(row=0, column=0, sticky="w")
        a.bar = ttk.Progressbar(self.footer, mode="determinate", length=self.px(98))
        a.bar.grid(row=0, column=1, padx=sm)
        a.bar.grid_remove()
        a.result_menu = tk.Menu(a.root, tearoff=False)
        a.result_actions = ttk.Menubutton(self.footer, textvariable=a.labels.setdefault("actions", tk.StringVar()),
                                          menu=a.result_menu, state="disabled", takefocus=True)
        a.result_actions.grid(row=0, column=2, sticky="e")
        self.footer_identity = ttk.Frame(self.footer, style="Chrome.TFrame")
        self.footer_identity.grid(row=1, column=0, columnspan=3, sticky="e")
        self.footer_product = ttk.Label(self.footer_identity, text=PRODUCT_DISPLAY, style="Summary.TLabel")
        self.footer_release = ttk.Label(self.footer_identity, style="Summary.TLabel")
        self.footer_attribution = ttk.Label(self.footer_identity, style="Summary.TLabel")
        self.footer_author = ttk.Label(self.footer_identity, text=AUTHOR, style="Summary.TLabel")
        for variable in (a.statistics, a.status):
            variable.trace_add("write", self.footer_state)

    def footer_state(self, *_):
        self.status_line.set(self.app.statistics.get() or self.app.status.get())

    def clear_query(self):
        self.app.query.set("")
        self.app.query_entry.focus_set()

    def query_changed(self, *_):
        self.clear.state(["!disabled"] if self.app.query.get() else ["disabled"])

    def filter_display(self, *_):
        if self.app.result_filter.get() or self.app.root.focus_get() is self.app.filter_entry:
            self.filter_hint.place_forget()
        elif self.rtl:
            self.filter_hint.place(relx=1, x=-self.px(10), rely=.5, anchor="e")
        else:
            self.filter_hint.place(x=self.px(10), rely=.5, anchor="w")

    def focus_query(self):
        self.app.query_entry.focus_set()
        self.app.query_entry.selection_range(0, "end")

    def focus_source(self):
        self.app.path_entry.focus_set()
        self.app.path_entry.selection_range(0, "end")

    def show_options(self):
        self.app.filters.grid()
        self.app.mode_box.focus_set()

    def update_locale(self):
        self.rtl = self.app.lang == "ar"
        self.source_menu.delete(0, "end")
        for key, folder in (("file", False), ("folder", True)):
            self.source_menu.add_command(label=self.app.text(key), command=lambda pick=folder: self.app.choose(pick))
        direction = "right" if self.rtl else "left"
        self.footer_release.configure(text=release_status(self.app.text))
        self.footer_attribution.configure(text=self.app.text("author_attribution", author="").strip())
        for label in (self.footer_product, self.footer_release, self.footer_attribution, self.footer_author):
            label.pack_forget()
            label.pack(side=direction, padx=(0, self.px(5)))
        self.app.path_entry.configure(justify=direction)
        self.app.filter_entry.configure(justify=direction)
        self.filter_display()
        self.app.preview.tag_configure("rtl", justify=direction)
        for widget, group in ((self.result_title, self.result_header),
                              (self.preview_title, self.preview_title.master)):
            widget.pack_configure(side=direction)
        self.filter_group.pack_configure(side="left" if self.rtl else "right")
        self.position(True)

    def _resize(self, _event):
        self.position()

    def position(self, force=False):
        a = self.app
        p = self.px
        width = max(self.body.winfo_width(), 1)
        rtl = self.rtl
        sidebar = width >= p(980)
        sidebar_width = p(184 if width >= p(1200) else 158)
        available = width - (sidebar_width if sidebar else 0) - p(24)
        toolbar_width = self.toolbar_left.winfo_reqwidth() + self.toolbar_right.winfo_reqwidth()
        compact = available < max(p(590), toolbar_width + p(8))
        wide = available >= p(810)
        subtitle = width >= p(1180)
        layout = (rtl, sidebar, compact, wide, subtitle, sidebar_width)
        if not force and layout == self.layout_mode:
            return
        prior = self.layout_mode
        self.layout_mode = layout
        start, end = (1, 0) if rtl else (0, 1)
        left_anchor = "e" if rtl else "w"
        right_anchor = "w" if rtl else "e"
        self.body.columnconfigure(start, weight=0)
        self.body.columnconfigure(end, weight=1)
        self.main.grid(row=0, column=end, sticky="nsew")
        if sidebar:
            self.side.configure(width=sidebar_width)
            self.side.grid(row=0, column=start, sticky="ns")
        else:
            self.side.grid_remove()
        for row, title, line in ((0, self.path_label, self.path_line), (1, self.query_label, self.query_line)):
            title.grid(row=row, column=start, sticky=left_anchor, padx=(p(12), p(12)), pady=(0, p(7)))
            line.grid(row=row, column=end, sticky="ew", pady=(0, p(7)))
        self.form.columnconfigure(start, weight=0)
        self.form.columnconfigure(end, weight=1)
        head_start, head_end = (2, 0) if rtl else (0, 2)
        self.header.columnconfigure(1, weight=1)
        self.brand.grid(row=0, column=head_start, sticky=left_anchor, padx=(0, p(8)))
        self.header_tools.grid(row=0, column=head_end, sticky=right_anchor)
        if subtitle:
            self.subtitle.grid(row=0, column=1, sticky=left_anchor, padx=p(20))
        else:
            self.subtitle.grid_remove()
            self.header.columnconfigure(1, weight=1)
        self.toolbar.columnconfigure(start, weight=1)
        self.toolbar.columnconfigure(end, weight=0)
        self.toolbar_left.grid(row=0, column=start, sticky=left_anchor)
        self.toolbar_right.grid(row=1 if compact else 0, column=start if compact else end,
                                sticky=left_anchor if compact else right_anchor, pady=(p(5), 0) if compact else 0)
        if not prior or prior[0] != rtl or prior[3] != wide:
            self._position_panes(wide, rtl)
        a.update_columns()

    def _position_panes(self, wide, rtl):
        pane, p = self.app.pane, self.px
        for child in pane.panes():
            pane.forget(child)
        pane.configure(orient="horizontal" if wide else "vertical")
        ordered = (self.detail, self.results) if wide and rtl else (self.results, self.detail)
        for child in ordered:
            minimum = (285 if child is self.results else 225) if wide else (130 if child is self.results else 90)
            pane.add(child, minsize=p(minimum), stretch="always")

        self.sash_manual = False
        self.schedule_sash()

    def _sash_pressed(self, event):
        if self.app.pane.identify(event.x, event.y):
            self.sash_manual = True

    def cancel_sash(self, _event=None):
        if self.sash_job is not None:
            self.app.pane.after_cancel(self.sash_job)
            self.sash_job = None

    def schedule_sash(self, _event=None):
        self.cancel_sash()
        self.sash_job = self.app.pane.after(40, self._balance_sash)

    def _balance_sash(self):
        self.sash_job = None
        if self.sash_manual or not self.app.pane.winfo_ismapped():
            return
        pane = self.app.pane
        if pane.cget("orient") == "horizontal":
            if pane.winfo_width() < self.px(520):
                return
            pane.sash_place(0, round(pane.winfo_width() * (.39 if self.rtl else .61)), 0)
        else:
            if pane.winfo_height() < self.px(220):
                return
            pane.sash_place(0, 0, round(pane.winfo_height() * .60))

    def paint_status(self, state):
        self.state = state
        self.update_empty()

    def show_filtered(self, filtered):
        self.filtered = filtered
        self.update_empty()

    def update_empty(self):
        a = self.app
        self.empty = not a.report.hits or self.filtered
        if self.empty:
            header_height = self.px(MIN_CONTROL)
            self.empty_surface.place(x=0, y=header_height, relwidth=1, relheight=1, height=-header_height)
            self.empty_surface.lift()
            self.notice.grid_remove()
        else:
            self.empty_surface.place_forget()
            if self.state not in {"complete", "progress"}:
                self.notice.grid()
            else:
                self.notice.grid_remove()
        self._resize_empty()

    def _resize_empty(self, _event=None):
        a, p = self.app, self.px
        width = self.table_area.winfo_width()
        height = max(0, self.table_area.winfo_height() - p(MIN_CONTROL))
        layout = width, height, self.state, self.filtered, a.lang
        if layout == self.art_mode:
            return
        self.art_mode = layout
        a.status_heading.configure(wraplength=max(p(180), width - p(25)))
        a.status_guidance.configure(wraplength=min(p(490), max(p(175), width - p(33))))
        if height >= p(290) and self.state not in {"working", "progress", "ocr_progress", "cancelling"}:
            self.illustration.grid()
        else:
            self.illustration.grid_remove()
        for action in self.actions.values():
            action.grid_forget()
        keys = self.recovery_actions()
        if self.filtered:
            a.status_heading.configure(textvariable="", text=a.text("filter_empty_title"))
            a.status_guidance.configure(textvariable="", text=a.text("filtered_out"))
        else:
            a.status_heading.configure(textvariable=a.status)
            a.status_guidance.configure(textvariable=a.guidance)
        if height >= p(185):
            per_row = 3 if width >= p(620 if a.lang == "en" else 695) else 2 if width >= p(460) else 1
            if height < p(260):
                keys = keys[:per_row]
            for index, action in enumerate(keys):
                row, column = divmod(index, per_row)
                self.actions[action].grid(row=row, column=column, padx=p(3), pady=p(2))
        if height < p(115):
            a.status_guidance.grid_remove()
        else:
            a.status_guidance.grid()

    def recovery_actions(self):
        if self.filtered:
            return ("reset_filter",)
        if self.state in {"working", "progress", "ocr_progress", "cancelling"}:
            return ()
        if self.state in {"initial", "missing_source", "invalid_path"}:
            return ("verify_source", "check_options")
        if self.state.startswith("ocr_"):
            return ("ocr_setup", "check_options")
        if self.app.report.issues and self.state != "empty":
            return ("warnings", "check_options", "verify_source")
        return ("try_keyword", "check_options", "verify_source")

    def show_preview(self, selected):
        self.app.preview.configure(takefocus=selected)
        if selected:
            self.preview_empty.place_forget()
        else:
            self.preview_empty.place(relwidth=1, relheight=1)
            self.preview_empty.lift()

    def apply_theme(self, theme):
        c = THEMES[theme]
        self.style.apply(theme)
        for panel in (self.results, self.detail):
            panel.apply(c)
        for widget, icon, tone in self.decorations:
            rendered = self.style.glyph(theme, icon, tone)
            if isinstance(widget, (ttk.Button, ttk.Menubutton)):
                rendered = (rendered, "disabled", self.style.glyph(theme, icon, "disabled"))
            widget.configure(image=rendered)
        self.app.pane.configure(background=c["bg"], sashrelief="flat", sashwidth=self.px(10))
        self._draw_illustration(c)
        self._draw_placeholder(c)
        self.app.root.after_idle(self.position)

    def _draw_illustration(self, c):
        canvas = self.illustration
        canvas.delete("all")
        canvas.configure(background=c["surface"])
        p = self.px
        def coords(*values):
            return tuple(map(p, values))
        canvas.create_polygon(*coords(12, 98, 33, 80, 65, 31, 94, 14, 124, 11, 146, 25, 169, 57,
                                      198, 67, 218, 95, 204, 108, 37, 108), smooth=True, fill=c["art"])
        for offset, fill, border in ((3, c["shadow"], c["shadow"]), (0, c["surface"], c["edge"])):
            points = [67, 36, 129, 36, 144, 51, 144, 101, 67, 101]
            canvas.create_polygon(*coords(*(v + offset for v in points)), fill=fill, outline=border,
                                  width=p(1), joinstyle="round")
        canvas.create_line(*coords(129, 36, 129, 51, 144, 51), fill=c["edge"], width=p(1))
        for y, end in ((52, 117), (63, 127), (74, 106), (85, 98)):
            canvas.create_line(*coords(80, y, end, y), fill=c["art_line"], width=p(4), capstyle="round")
        canvas.create_oval(*coords(116, 66, 157, 107), fill=c["art"], outline=c["primary"], width=p(5))
        for points in ((151, 101, 169, 118), (153, 24, 157, 14), (161, 28, 170, 21), (166, 35, 177, 35)):
            canvas.create_line(*coords(*points), fill=c["primary"], width=p(4), capstyle="round")

    def _draw_placeholder(self, c):
        canvas = self.preview_icon
        canvas.delete("all")
        canvas.configure(background=c["surface"])
        p = self.px
        for points in ((15, 5, 43, 5, 56, 18, 56, 59, 15, 59, 15, 5), (43, 5, 43, 18, 56, 18),
                       (27, 37, 43, 37)):
            canvas.create_line(*map(p, points), fill=c["art_line"], width=p(2), joinstyle="round", capstyle="round")
