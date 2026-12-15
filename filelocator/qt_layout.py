"""Kezunor's desktop composition using standard Qt Widgets."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QProgressBar, QRadioButton, QSplitter, QStackedLayout, QTableView,
    QSizePolicy, QToolButton, QVBoxLayout,
)
from pathlib import Path

from .desktop_logic import GROUPS
from .engine import SearchInputError, require_local_path
from .i18n import LANGUAGES
from .identity import PRODUCT_DISPLAY
from .matching import MODES
from .qt_preview import Preview

THEMES = ("light", "dark", "system")
ALIGN = Qt.AlignmentFlag
HORIZONTAL = Qt.Orientation.Horizontal


def frame(layout=QVBoxLayout, *, name="", margins=12, spacing=8):
    widget = QFrame(objectName=name)
    arrangement = layout(widget)
    arrangement.setContentsMargins(margins, margins, margins, margins)
    arrangement.setSpacing(spacing)
    return widget, arrangement


class SourceEntry(QLineEdit):
    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        if not event.mimeData().hasUrls():
            super().dropEvent(event)
            return
        for url in event.mimeData().urls():
            if not url.isLocalFile():
                continue
            source = url.toLocalFile()
            try:
                require_local_path(source)
                if Path(source).exists():
                    self.setText(source)
                    event.acceptProposedAction()
                    return
            except (SearchInputError, OSError):
                pass
        event.ignore()


def build(window):
    w = window
    content, page = frame(margins=0, spacing=0)
    w.setCentralWidget(content)
    header, title = frame(QHBoxLayout, name="chrome", margins=12)
    icon = QLabel()
    icon.setPixmap(w.windowIcon().pixmap(QSize(36, 36)))
    title.addWidget(icon)
    title.addWidget(QLabel(PRODUCT_DISPLAY, objectName="brand"))
    w.subtitle = w.label("dashboard_subtitle", name="muted")
    title.addWidget(w.subtitle)
    title.addStretch()
    w.language = QComboBox()
    for code, label in LANGUAGES.items():
        w.language.addItem(label, code)
    title.addWidget(w.language)
    w.theme_menu = QComboBox()
    w.theme_menu.addItems(THEMES)
    w.theme_menu.setCurrentIndex(2)
    title.addWidget(w.theme_menu)
    title.addWidget(w.button("settings", w.settings))
    title.addWidget(w.button("help", w.help))
    page.addWidget(header)
    body, body_layout = frame(QHBoxLayout, margins=0, spacing=0)
    w.sidebar, side = frame(name="sidebar")
    side.addWidget(w.button("search", lambda: w.query.setFocus(), name="section"))
    side.addWidget(w.label("search_modes", name="group"))
    w.modes = QButtonGroup(w)
    w.mode_buttons = {}
    for mode in ("flexible", "exact", "normalized", "fuzzy", "regex"):
        radio = QRadioButton()
        w.labels.append((radio, mode))
        index = MODES.index(mode)
        w.modes.addButton(radio, index)
        w.mode_buttons[index] = radio
        side.addWidget(radio)
    w.mode_buttons[MODES.index("flexible")].setChecked(True)
    side.addSpacing(8)
    side.addWidget(w.label("quick_filters", name="group"))
    w.quick = {}
    for key in GROUPS:
        box = QCheckBox()
        w.labels.append((box, key))
        side.addWidget(box)
        w.quick[key] = box
        box.clicked.connect(lambda checked, group=key: w.toggle_group(group, checked))
    side.addStretch()
    w.sidebar.setFixedWidth(184)
    body_layout.addWidget(w.sidebar)
    main, main_layout = frame(spacing=12)
    body_layout.addWidget(main, 1)
    page.addWidget(body, 1)
    build_form(w, main_layout)
    build_workspace(w, main_layout)
    footer, w.footer_layout = frame(QGridLayout, name="chrome", margins=8, spacing=6)
    w.footer_layout.setColumnStretch(0, 1)
    w.summary = QLabel(textFormat=Qt.TextFormat.PlainText)
    w.summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    w.footer_layout.addWidget(w.summary, 0, 0)
    w.bar = QProgressBar(maximumWidth=114, textVisible=False)
    w.bar.hide()
    w.footer_layout.addWidget(w.bar, 0, 1)
    w.actions = w.button("actions", tool=True)
    w.footer_layout.addWidget(w.actions, 0, 3)
    w.footer_identity, identity = frame(QHBoxLayout, margins=0, spacing=8)
    w.footer_release = QLabel(objectName="muted", textFormat=Qt.TextFormat.PlainText)
    w.footer_attribution = QLabel(objectName="muted", textFormat=Qt.TextFormat.PlainText)
    identity.addWidget(w.footer_release)
    identity.addWidget(w.footer_attribution)
    w.footer_layout.addWidget(w.footer_identity, 0, 2)
    page.addWidget(footer)


def build_form(w, layout):
    form, grid = frame(QGridLayout, margins=0)
    w.path = SourceEntry()
    w.query = QLineEdit(clearButtonEnabled=True)
    for row, (field, key) in enumerate(((w.path, "path"), (w.query, "query"))):
        field.returnPressed.connect(w.start)
        label = w.label(key, name="group")
        label.setBuddy(field)
        grid.addWidget(label, row, 0)
        grid.addWidget(field, row, 1)
    w.browse = w.button("browse", tool=True)
    grid.addWidget(w.browse, 0, 2)
    w.go = w.button("search", w.start, name="primary")
    grid.addWidget(w.go, 1, 2)
    grid.setColumnStretch(1, 1)
    layout.addWidget(form)
    toolbar, w.toolbar = frame(QGridLayout, margins=0, spacing=6)
    w.search_tools, search_tools = frame(QHBoxLayout, margins=0, spacing=6)
    w.result_tools, result_tools = frame(QHBoxLayout, margins=0, spacing=6)
    search_tools.addWidget(w.button("filters", w.toggle_filters))
    w.stop = w.button("cancel", w.stop_search)
    w.warning_button = w.button("warnings", w.warnings)
    search_tools.addWidget(w.stop)
    search_tools.addWidget(w.warning_button)
    w.previous = w.button("previous", lambda: w.navigate(-1))
    w.next = w.button("next", lambda: w.navigate(1))
    w.open_button = w.button("open", w.open_selected)
    w.save = w.button("export", w.save_report)
    for widget in (w.previous, w.next, w.open_button, w.save):
        result_tools.addWidget(widget)
    w.toolbar.addWidget(w.search_tools, 0, 0, ALIGN.AlignLeading)
    w.toolbar.addWidget(w.result_tools, 0, 1, ALIGN.AlignTrailing)
    w.toolbar.setColumnStretch(0, 1)
    layout.addWidget(toolbar)
    w.advanced, advanced = frame(QGridLayout, name="card", margins=8)
    w.fields = {}
    for i, key in enumerate(("extensions", "filename", "modified", "threshold", "ocr_language", "mode")):
        label = w.label(key)
        field = QComboBox() if key == "mode" else QLineEdit()
        label.setBuddy(field)
        column, row = i % 3, 2 * (i // 3)
        advanced.addWidget(label, row, column)
        advanced.addWidget(field, row + 1, column)
        w.fields[key] = field
    w.fields["threshold"].setText("0.85")
    w.fields["ocr_language"].setText("eng")
    w.fields["extensions"].textChanged.connect(w.sync_groups)
    w.fields["mode"].currentIndexChanged.connect(w.mode_changed)
    w.modes.idClicked.connect(w.fields["mode"].setCurrentIndex)
    w.ocr = QCheckBox()
    w.cache_box = QCheckBox()
    w.labels.extend(((w.ocr, "ocr"), (w.cache_box, "cache")))
    w.cache_box.clicked.connect(w.set_cache)
    advanced.addWidget(w.cache_box, 4, 0)
    w.cache_box.setVisible(w.disk_cache_allowed)
    advanced.addWidget(w.button("ocr_setup", w.ocr_setup), 4, 1)
    advanced.addWidget(w.ocr, 4, 2)
    layout.addWidget(w.advanced)
    w.advanced.hide()


def build_workspace(w, layout):
    w.split = QSplitter(HORIZONTAL, childrenCollapsible=False)
    layout.addWidget(w.split, 1)
    card, results = frame(name="card", margins=8)
    heading, heading_layout = frame(QHBoxLayout, margins=3)
    heading_layout.addWidget(w.label("results", name="title"))
    heading_layout.addStretch()
    w.filter = QLineEdit(clearButtonEnabled=True, maximumWidth=250)
    heading_layout.addWidget(w.filter)
    results.addWidget(heading)
    w.notice = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText, objectName="muted")
    w.notice.hide()
    results.addWidget(w.notice)
    w.table_stack = QStackedLayout()
    results.addLayout(w.table_stack, 1)
    w.table = QTableView()
    w.table.setModel(w.model)
    w.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
    w.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
    w.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
    w.table.setShowGrid(False)
    w.table.verticalHeader().hide()
    w.table.horizontalHeader().setSectionsClickable(True)
    w.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    w.table.horizontalHeader().setStretchLastSection(True)
    for column, width in enumerate((230, 150, 165)):
        w.table.setColumnWidth(column, width)
    w.table.selectionModel().currentRowChanged.connect(w.selection_changed)
    w.table.horizontalHeader().sectionClicked.connect(w.sort)
    w.table.activated.connect(lambda _: w.open_selected())
    w.table_stack.addWidget(w.table)
    no_results, empty = frame(name="empty")
    w.empty_header = QHeaderView(HORIZONTAL)
    w.empty_header.setModel(w.model)
    w.empty_header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    w.empty_header.setFixedHeight(32)
    empty.addWidget(w.empty_header)
    empty.addStretch()
    w.empty_art = QLabel(alignment=ALIGN.AlignCenter)
    empty.addWidget(w.empty_art)
    w.status = QLabel(wordWrap=True, alignment=ALIGN.AlignCenter, textFormat=Qt.TextFormat.PlainText,
                      objectName="statusTitle")
    w.hint = QLabel(wordWrap=True, alignment=ALIGN.AlignCenter, textFormat=Qt.TextFormat.PlainText,
                    objectName="muted")
    empty.addWidget(w.status)
    empty.addWidget(w.hint)
    actions, action_row = frame(QHBoxLayout, margins=0)
    action_row.addStretch()
    w.recovery = {
        "try_keyword": w.button("try_keyword", lambda: w.focus_field(w.query)),
        "verify_source": w.button("verify_source", lambda: w.focus_field(w.path)),
        "check_options": w.button("check_options", w.advanced.show),
        "warnings": w.button("warnings", w.warnings),
        "ocr_setup": w.button("ocr_setup", w.ocr_setup),
        "reset_filter": w.button("reset_filter", w.filter.clear),
    }
    for widget in w.recovery.values():
        action_row.addWidget(widget)
    action_row.addStretch()
    empty.addWidget(actions)
    empty.addStretch()
    w.table_stack.addWidget(no_results)
    w.split.addWidget(card)
    detail, detail_box = frame(name="card", margins=8)
    detail_box.addWidget(w.label("preview", name="title"))
    w.preview_stack = QStackedLayout()
    w.preview = Preview()
    w.preview_stack.addWidget(w.preview)
    blank, placeholder = frame(name="empty")
    placeholder.addStretch()
    w.preview_art = QLabel(alignment=ALIGN.AlignCenter)
    placeholder.addWidget(w.preview_art)
    title = w.label("preview_empty", name="title")
    hint = w.label("preview_empty_hint", name="muted")
    hint.setWordWrap(True)
    for label in (title, hint):
        label.setAlignment(ALIGN.AlignCenter)
        placeholder.addWidget(label)
    placeholder.addStretch()
    w.preview_stack.addWidget(blank)
    detail_box.addLayout(w.preview_stack, 1)
    w.split.addWidget(detail)
    w.split.setStretchFactor(0, 3)
    w.split.setStretchFactor(1, 2)
    w.split.setSizes([740, 480])


STYLES = """
QMainWindow {{ background: {bg}; }}
QFrame#chrome {{ background: {chrome}; }}
QFrame#sidebar {{ background: {sidebar}; }}
QFrame#card {{ background: {surface}; border: 1px solid {edge}; border-radius: 12px; }}
QFrame#empty {{ background: {surface}; }}
QLabel#brand, QLabel#statusTitle {{ font-size: 22px; font-weight: 700; }}
QLabel#title {{ font-size: 15px; font-weight: 650; }}
QLabel#group {{ font-weight: 650; }}
QLabel#muted {{ color: {muted}; }}
QPushButton, QToolButton, QComboBox, QLineEdit {{ border: 1px solid {edge}; border-radius: 7px;
  padding: 5px 9px; min-height: 20px; }}
QPushButton, QToolButton, QComboBox {{ background: {toolbar}; }}
QLineEdit {{ background: {field}; }}
QPushButton:hover, QToolButton:hover {{ background: {hover}; }}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus {{ border: 1px solid {accent}; }}
QPushButton:disabled, QToolButton:disabled {{ color: {disabled}; background: {bg}; }}
QPushButton#primary {{ background: {primary}; color: {on_primary}; font-weight: 650; }}
QPushButton#primary:hover {{ background: {primary_hover}; }}
QPushButton#primary:disabled {{ background: {bg}; color: {disabled}; }}
QPushButton#section {{ background: {selected}; font-weight: 650; }}
QTableView, QTextEdit {{ background: {surface}; border: 1px solid {edge}; border-radius: 5px; }}
QTableView::item:selected {{ background: {selected}; color: {text}; }}
QHeaderView::section {{ color: {text}; background: {table}; border: 0; border-bottom: 1px solid {edge}; padding: 8px; }}
QSplitter::handle {{ background: {bg}; }}
QSplitter::handle:hover {{ background: {edge}; }}
"""
