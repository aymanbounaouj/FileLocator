"""Qt application controller sharing Kezunor's existing search workflow."""

from datetime import date, datetime, time
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event, Thread
import sys

from PySide6.QtCore import QAbstractTableModel, QItemSelectionModel, QModelIndex, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QKeySequence, QPalette, QShortcut
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QMainWindow, QMenu, QPushButton, QToolButton

from .cache import SessionCache, remove_retired_store_cache
from .desktop_logic import GROUPS, OPENABLE, localized_location, open_file, search_task, visible_hits
from .desktop_style import THEMES
from .distribution import distribution_channel, persistent_cache_allowed
from .engine import Report, SearchInputError, SearchOptions
from .i18n import release_status, translate
from .identity import AUTHOR, PRODUCT_DISPLAY, PRODUCT_NAME, __version__
from .matching import MODES
from .ocr import OCR
from .qt_art import BUTTON_GLYPHS, icon, illustration
from .qt_dialogs import DesktopDialogs
from .qt_layout import HORIZONTAL, STYLES, THEMES as THEME_CHOICES, build
from .qt_updates import DesktopUpdates
from .states import completion_state, state_text
from .store_preferences import load_preferences, save_preferences

COLUMNS = ("source", "location", "match", "method", "score")
DISPLAY = Qt.ItemDataRole.DisplayRole


class ResultsModel(QAbstractTableModel):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.hits = []
        self.order = []

    def reset(self, hits, order):
        self.beginResetModel()
        self.hits = hits
        self.order = order
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.order)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section, orientation, role=DISPLAY):
        if orientation == HORIZONTAL and role == DISPLAY:
            return self.window.text(COLUMNS[section])
        return super().headerData(section, orientation, role)

    def data(self, index, role=DISPLAY):
        if not index.isValid() or role != DISPLAY:
            return None
        hit = self.hits[self.order[index.row()]]
        field = COLUMNS[index.column()]
        if field == "source":
            return Path(hit.path).name
        if field == "location":
            return self.window.location(hit)
        if field == "match":
            return " ".join(hit.matched.split())
        if field == "method":
            return self.window.text(hit.method)
        return f"{hit.score:.0%}"


class Desktop(QMainWindow, DesktopDialogs):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(PRODUCT_DISPLAY)
        self.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.png"))))
        self.lang = "en"
        self.theme = "light"
        self.report = Report()
        self.events = SimpleQueue()
        self.cancel = Event()
        self.busy = False
        self.closing = False
        self.clear_pending = False
        self.cache_allowed = False
        self.private = False
        self.disk_cache_allowed = persistent_cache_allowed()
        self.store = distribution_channel() == "store"
        self.session_cache = None if self.disk_cache_allowed else SessionCache()
        self.cache_cleanup = remove_retired_store_cache()
        self.updates = DesktopUpdates(self)
        self.active_mode = "flexible"
        self.sort_order = None
        self.state = ("initial", {})
        self.labels = []
        self.wide = None
        self.toolbar_wraps = None
        self.footer_wraps = None
        self.model = ResultsModel(self)
        build(self)
        if self.store:
            language, theme = load_preferences()
            self.language.setCurrentIndex(("en", "fr", "ar").index(language))
            self.theme_menu.setCurrentIndex(THEME_CHOICES.index(theme))
        self.filter_timer = QTimer(self, interval=120, singleShot=True)
        self.filter_timer.timeout.connect(self.render_results)
        self.filter.textChanged.connect(lambda: self.filter_timer.start())
        self.language.currentIndexChanged.connect(self.localize)
        self.theme_menu.currentIndexChanged.connect(self.change_theme)
        self.build_commands()
        self.localize()
        self.change_theme()
        QApplication.styleHints().colorSchemeChanged.connect(self.change_theme)
        self.poller = QTimer(self, interval=60)
        self.poller.timeout.connect(self.poll)
        self.poller.start()
        self.setMinimumSize(760, 520)
        self.resize(1320, 760)
        self.query.setFocus()

    def text(self, key, **options):
        return translate(self.lang, key, **options)

    def label(self, key, *, name=""):
        widget = QLabel(objectName=name, textFormat=Qt.TextFormat.PlainText)
        self.labels.append((widget, key))
        return widget

    def button(self, key, callback=None, *, name="", tool=False):
        widget = QToolButton(objectName=name) if tool else QPushButton(objectName=name)
        if callback is not None:
            widget.clicked.connect(callback)
        self.labels.append((widget, key))
        return widget

    def build_commands(self):
        for key, callback in (("Ctrl+F", lambda: self.focus_field(self.query)),
                              ("Ctrl+L", lambda: self.focus_field(self.path)),
                              ("Ctrl+O", lambda: self.choose(False)), ("Ctrl+Shift+O", lambda: self.choose(True)),
                              ("Esc", self.stop_search), ("Alt+Left", lambda: self.navigate(-1)),
                              ("Alt+Right", lambda: self.navigate(1)), ("F1", self.help)):
            QShortcut(QKeySequence(key), self, activated=callback)

    def localize(self):
        self.lang = self.language.currentData()
        direction = Qt.LayoutDirection.RightToLeft if self.lang == "ar" else Qt.LayoutDirection.LeftToRight
        self.setLayoutDirection(direction)
        for widget, key in self.labels:
            label = self.text(key)
            widget.setText(label)
            if not isinstance(widget, QLabel):
                widget.setAccessibleName(label)
        for key, widget in (("path", self.path), ("query", self.query), ("filter_results", self.filter),
                            ("preview", self.preview), ("language", self.language), ("theme", self.theme_menu)):
            widget.setAccessibleName(self.text(key))
        self.filter.setPlaceholderText(self.text("filter_results"))
        self.footer_release.setText(f"{PRODUCT_DISPLAY} · {release_status(self.text)}")
        self.footer_attribution.setText(self.text("author_attribution", author=AUTHOR))
        for index, key in enumerate(THEME_CHOICES):
            self.theme_menu.setItemText(index, self.text(key))
        modes = self.fields["mode"]
        modes.blockSignals(True)
        modes.clear()
        modes.addItems([self.text(key) for key in MODES])
        modes.setCurrentIndex(self.modes.checkedId())
        modes.blockSignals(False)
        self.set_menu(self.browse, (("file", lambda: self.choose(False)), ("folder", lambda: self.choose(True))))
        self.set_menu(self.actions, (("open_folder", self.open_folder), ("copy_match", lambda: self.copy("matched")),
                                     ("copy_location", lambda: self.copy("location")),
                                     ("copy_path", lambda: self.copy("path"))))
        self.render_results()
        self.paint_art()
        self.resize_toolbar()
        self.resize_footer()

    def set_menu(self, control, actions):
        previous = control.menu()
        menu = QMenu(control)
        for key, callback in actions:
            menu.addAction(QAction(self.text(key), menu, triggered=callback))
        control.setMenu(menu)
        control.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        if previous is not None:
            previous.deleteLater()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = event.size().width()
        self.sidebar.setVisible(width >= 1030)
        self.subtitle.setVisible(width >= 1130)
        self.resize_toolbar()
        self.resize_footer()
        wide = width >= 875
        if wide != self.wide:
            self.wide = wide
            self.split.setOrientation(HORIZONTAL if wide else Qt.Orientation.Vertical)
            self.split.setSizes([740, 480] if wide else [310, 180])
            self.result_columns()

    def resize_toolbar(self):
        available = self.width() - (184 if self.width() >= 1030 else 0) - 24
        wrap = available < self.search_tools.sizeHint().width() + self.result_tools.sizeHint().width() + 18
        if wrap != self.toolbar_wraps:
            self.toolbar_wraps = wrap
            self.toolbar.removeWidget(self.result_tools)
            align = Qt.AlignmentFlag.AlignLeading if wrap else Qt.AlignmentFlag.AlignTrailing
            self.toolbar.addWidget(self.result_tools, int(wrap), int(not wrap), align)

    def resize_footer(self):
        needed = self.footer_identity.sizeHint().width() + self.actions.sizeHint().width() + 420
        wrap = self.width() < needed
        if wrap != self.footer_wraps:
            self.footer_wraps = wrap
            self.footer_layout.removeWidget(self.footer_identity)
            if wrap:
                self.footer_layout.addWidget(self.footer_identity, 1, 0, 1, 4, Qt.AlignmentFlag.AlignTrailing)
            else:
                self.footer_layout.addWidget(self.footer_identity, 0, 2)

    def result_columns(self):
        for column, hidden in ((2, self.wide is not False), (4, self.active_mode != "fuzzy")):
            self.table.setColumnHidden(column, hidden)
            self.empty_header.setSectionHidden(column, hidden)

    def change_theme(self):
        selected = THEME_CHOICES[self.theme_menu.currentIndex()]
        if selected == "system":
            selected = "dark" if QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark else "light"
        self.theme = selected
        colors = THEMES[selected]
        palette = QPalette()
        for role, token in (("Window", "bg"), ("WindowText", "text"), ("Base", "field"), ("Text", "text"),
                            ("Button", "toolbar"), ("ButtonText", "text"), ("Highlight", "selected"),
                            ("HighlightedText", "text"), ("PlaceholderText", "muted")):
            palette.setColor(getattr(QPalette.ColorRole, role), QColor(colors[token]))
        QApplication.setPalette(palette)
        self.setStyleSheet(STYLES.format(**colors))
        self.preview.colors = colors
        self.preview.paint_ranges()
        self.paint_art()
        self.paint_state()

    def paint_art(self):
        colors = THEMES[self.theme]
        for widget, key in self.labels:
            if key in BUTTON_GLYPHS and isinstance(widget, (QPushButton, QToolButton)):
                widget.setIcon(icon(widget, key, colors, self.lang == "ar"))
        self.empty_art.setPixmap(illustration(self.empty_art, colors))
        self.preview_art.setPixmap(illustration(self.preview_art, colors, source=True))

    @staticmethod
    def focus_field(field):
        field.setFocus()
        field.selectAll()

    def toggle_filters(self):
        self.advanced.setVisible(not self.advanced.isVisible())

    def mode_changed(self, index):
        if index >= 0:
            self.mode_buttons[index].setChecked(True)

    def extensions(self):
        values = self.fields["extensions"].text().replace(",", " ").split()
        return {"." + value.casefold().lstrip(".") for value in values}

    def sync_groups(self):
        selected = self.extensions()
        for key, widget in self.quick.items():
            widget.setChecked(GROUPS[key] <= selected)

    def toggle_group(self, key, checked):
        selected = self.extensions()
        if checked and key == "image_filter":
            self.ocr.setChecked(True)
        selected = selected | GROUPS[key] if checked else selected - GROUPS[key]
        self.fields["extensions"].setText(", ".join(sorted(selected)))

    def choose(self, folder):
        if folder:
            choice = QFileDialog.getExistingDirectory(self, self.text("path"))
        else:
            choice, _ = QFileDialog.getOpenFileName(self, self.text("path"))
        if choice:
            self.path.setText(choice)
            self.query.setFocus()

    def location(self, hit):
        return localized_location(hit, self.lang, self.text)

    def start(self):
        if self.busy:
            return
        path, query = self.path.text().strip(), self.query.text()
        if not path or not query.strip():
            self.show_state("missing_source" if not path else "missing_query")
            (self.path if not path else self.query).setFocus()
            return
        mode = MODES[self.modes.checkedId()]
        try:
            value = self.fields["modified"].text().strip()
            modified = datetime.combine(date.fromisoformat(value), time.min).timestamp() if value else None
            threshold = float(self.fields["threshold"].text().replace(",", ".")) if mode == "fuzzy" else .85
            options = SearchOptions(frozenset(self.extensions()), self.fields["filename"].text().strip(), modified,
                                    ocr=OCR(self.fields["ocr_language"].text().strip()) if self.ocr.isChecked() else None,
                                    cache_path=self.cache_path(),
                                    session_cache=None if self.private else self.session_cache)
        except SearchInputError as error:
            self.show_state(error.state)
            return
        except (ValueError, OverflowError):
            self.show_state("error")
            return
        self.active_mode = mode
        self.result_columns()
        self.cancel.clear()
        self.busy = True
        self.clear_results()
        self.bar.setRange(0, 0)
        self.bar.show()
        self.show_state("working")
        Thread(target=search_task, args=(self.events, self.cancel, path, query, mode, threshold, options)).start()

    def stop_search(self):
        if self.busy and not self.cancel.is_set():
            self.cancel.set()
            self.show_state("cancelling")
            self.update_controls()

    def poll(self):
        for _ in range(150):
            try:
                kind, value = self.events.get_nowait()
            except Empty:
                return
            if kind == "first_match":
                if not self.cancel.is_set():
                    self.report = Report(hits=[value])
                    self.render_results()
                continue
            if kind in {"progress", "ocr_progress", "pdf_progress"}:
                if not self.cancel.is_set():
                    i, n, name = value
                    self.bar.setRange(0, max(1, n))
                    self.bar.setValue(i if kind == "pdf_progress" else i - 1)
                    self.show_state(kind, i=i, n=n, name=name)
                continue
            self.busy = False
            self.bar.hide()
            if self.closing:
                self.close()
                return
            if self.clear_pending:
                self.clear_pending = False
                self.clear_session()
            elif kind == "done":
                self.report = value
                self.show_state(completion_state(value), hits=len(value.hits))
                self.render_results()
            else:
                self.show_state(value)
            self.update_controls()

    def show_state(self, key, **values):
        self.state = key, values
        self.paint_state()

    def paint_state(self):
        key, values = self.state
        tone, title, hint = state_text(self.lang, key, **values)
        filtered = bool(self.report.hits and not self.model.order)
        self.status.setText(self.text("filter_empty_title") if filtered else title)
        self.status.setStyleSheet(f"color: {THEMES[self.theme]['warning']};" if tone == "warning" else "")
        self.hint.setText(self.text("filtered_out") if filtered else hint)
        self.notice.setText(f"{title} · {hint}" if hint else title)
        self.notice.setVisible(bool(self.model.order and key != "complete"))
        report = self.report
        footer = self.text("summary", count=self.text("done", hits=len(report.hits)), attempted=report.files_attempted,
                           found=report.files_found, warnings=len(report.issues)) if report.files_found else title
        self.summary.setText(footer)
        if filtered:
            actions = {"reset_filter"}
        elif self.busy:
            actions = set()
        elif key.startswith("ocr_"):
            actions = {"ocr_setup", "check_options"}
        elif report.issues and key != "empty":
            actions = {"warnings", "check_options"}
        elif key in {"initial", "missing_source", "invalid_path"}:
            actions = {"verify_source", "check_options"}
        else:
            actions = {"try_keyword", "check_options", "verify_source"}
        for name, widget in self.recovery.items():
            widget.setVisible(name in actions)
        self.empty_art.setVisible(not self.busy and (self.wide is not False or self.height() > 690))

    def clear_results(self):
        self.report = Report()
        self.filter.clear()
        self.filter_timer.stop()
        self.render_results()

    def clear_session(self):
        for field in (self.path, self.query, *(self.fields[key] for key in ("filename", "extensions", "modified"))):
            field.clear()
        self.clear_results()
        self.show_state("initial")
        self.path.setFocus()

    def reset(self):
        self.reset_session_cache()
        self.clear_session()
        if self.busy:
            self.clear_pending = True
            self.stop_search()

    def sort(self, index):
        key = COLUMNS[index]
        self.sort_order = key, self.sort_order == (key, False)
        self.render_results()

    def render_results(self):
        chosen = self.selected_index()
        hits = self.report.hits
        order = visible_hits(hits, self.filter.text(), self.sort_order, self.location, self.text)
        self.model.reset(hits, order)
        self.table_stack.setCurrentIndex(0 if order else 1)
        if order:
            self.select_row(order.index(chosen) if chosen in order else 0)
        else:
            self.selection_changed()
        self.paint_state()

    def select_row(self, row):
        flags = QItemSelectionModel.SelectionFlag
        self.table.selectionModel().setCurrentIndex(self.model.index(row, 0), flags.ClearAndSelect | flags.Rows)

    def selected_index(self):
        row = self.table.currentIndex().row()
        return self.model.order[row] if 0 <= row < len(self.model.order) else None

    def selected(self):
        index = self.selected_index()
        return self.model.hits[index] if index is not None else None

    def selection_changed(self, *_):
        hit = self.selected()
        self.preview_stack.setCurrentIndex(0 if hit else 1)
        if hit:
            heading = f"{Path(hit.path).name}\n{self.location(hit)}\n\n"
            self.preview.display(hit.preview, heading=heading,
                                 match=(hit.start - hit.preview_start, hit.end - hit.preview_start))
        else:
            self.preview.display("")
        self.update_controls()

    def navigate(self, step):
        row = self.table.currentIndex().row() + step
        if 0 <= row < len(self.model.order):
            self.select_row(row)
            self.table.scrollTo(self.table.currentIndex())

    def update_controls(self):
        active = self.selected_index() is not None
        row = self.table.currentIndex().row()
        self.go.setEnabled(not self.busy)
        self.stop.setEnabled(self.busy and not self.cancel.is_set())
        self.save.setEnabled(not self.busy and bool(self.report.hits or self.report.issues))
        self.warning_button.setEnabled(bool(self.report.issues))
        self.filter.setEnabled(bool(self.report.hits))
        self.open_button.setEnabled(active)
        self.actions.setEnabled(active)
        self.previous.setEnabled(active and row > 0)
        self.next.setEnabled(active and row + 1 < len(self.model.order))
        self.cache_box.setEnabled(self.disk_cache_allowed and not self.busy and not self.private)

    def open_selected(self):
        if hit := self.selected():
            try:
                if Path(hit.path).suffix.lower() not in OPENABLE:
                    raise ValueError(self.text("unsafe_open"))
                open_file(hit.path)
            except (OSError, ValueError) as error:
                self.message(self.text("open"), str(error))

    def open_folder(self):
        if hit := self.selected():
            try:
                open_file(str(Path(hit.path).parent), folder=True)
            except (OSError, ValueError):
                self.show_state("invalid_path")

    def copy(self, field):
        if hit := self.selected():
            QApplication.clipboard().setText(getattr(hit, field))

    def closeEvent(self, event):
        if self.busy:
            self.closing = True
            self.stop_search()
            event.ignore()
        else:
            if self.store:
                try:
                    save_preferences(self.lang, THEME_CHOICES[self.theme_menu.currentIndex()])
                except (OSError, ValueError):
                    pass
            self.poller.stop()
            self.updates.stop()
            super().closeEvent(event)


def create_application():
    app = QApplication.instance() or QApplication([sys.argv[0]])
    app.setApplicationName(PRODUCT_NAME)
    app.setApplicationVersion(__version__)
    app.setStyle("Fusion")
    return app


def main():
    app = create_application()
    window = Desktop()
    window.show()
    return app.exec()
