"""Local dialogs for the Qt Widgets frontend."""

from pathlib import Path
from queue import Empty, SimpleQueue
import sqlite3
import sys
from threading import Thread
import webbrowser

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout,
)

from .cache import SessionCache, cache_size, clear_cache, default_cache_path
from .desktop_logic import report_fields
from .engine import export
from .i18n import release_status
from .identity import ABOUT_LINKS, AUTHOR, COPYRIGHT, GIT_TAG, LICENSE, PRODUCT_DISPLAY, QT_COPYRIGHT, __version__
from .ocr import LANGUAGE_CODES, diagnose
from .qt_preview import Preview
from .states import issue_state, state_text
from .update_strings import update_text


class DesktopDialogs:
    def dialog(self, key, *, heading=True, width=520):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.text(key))
        dialog.setMinimumWidth(width)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(16, 16, 16, 16)
        if heading:
            layout.addWidget(QLabel(self.text(key), objectName="title", textFormat=Qt.TextFormat.PlainText))
        return dialog, layout

    def paragraph(self, layout, text):
        label = QLabel(text, wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        layout.addWidget(label)
        return label

    def dialog_button(self, layout, key, callback):
        button = QPushButton(self.text(key))
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def show_dialog(self, dialog, layout):
        self.dialog_button(layout, "close", dialog.close)
        dialog.show()
        return dialog

    def message(self, title, text):
        message = QMessageBox(QMessageBox.Icon.Warning, title, text, QMessageBox.StandardButton.Ok, self)
        message.setTextFormat(Qt.TextFormat.PlainText)
        message.exec()

    def confirm(self, key, message):
        box = QMessageBox(QMessageBox.Icon.Question, self.text(key), message,
                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        return box.exec() == QMessageBox.StandardButton.Yes

    def help(self):
        dialog, layout = self.dialog("help")
        for key in ("first_steps", "locations_help", "troubleshoot"):
            self.paragraph(layout, self.text(key))
        self.dialog_button(layout, "ocr_setup", self.ocr_setup)
        updates = QPushButton(update_text(self.lang, "title" if self.updates.managed else "check"))
        updates.clicked.connect(lambda: self.updates.show(manual=True))
        layout.addWidget(updates)
        self.dialog_button(layout, "about", self.about)
        return self.show_dialog(dialog, layout)

    def about(self):
        dialog, layout = self.dialog("about", heading=False)
        header = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(self.windowIcon().pixmap(QSize(48, 48)))
        header.addWidget(icon)
        brand = QVBoxLayout()
        brand.addWidget(QLabel(PRODUCT_DISPLAY, objectName="brand"))
        brand.addWidget(QLabel(release_status(self.text), objectName="muted"))
        brand.setSpacing(2)
        header.addLayout(brand, 1)
        layout.addLayout(header)
        layout.addSpacing(4)
        for message in (
            self.text("tagline"),
            self.text("author_attribution", author=AUTHOR),
            self.text("author_roles"),
            self.text("build_version", version=__version__, tag=GIT_TAG),
            COPYRIGHT,
            self.text("about_license", license=LICENSE),
            QT_COPYRIGHT,
            self.text("about_qt_license"),
            self.text("about_privacy" if self.disk_cache_allowed else "store_memory_cache"),
        ):
            self.paragraph(layout, message)
        if sys.platform == "win32" and not self.updates.managed:
            self.paragraph(layout, self.text("about_unsigned"))
        links = QGridLayout()
        for index, (key, url) in enumerate(ABOUT_LINKS.items()):
            button = QPushButton(self.text(key))
            button.clicked.connect(lambda checked=False, target=url: webbrowser.open(target))
            links.addWidget(button, *divmod(index, 2))
        layout.addLayout(links)
        return self.show_dialog(dialog, layout)

    def cache_path(self):
        return default_cache_path() if self.disk_cache_allowed and self.cache_allowed and not self.private else None

    def reset_session_cache(self):
        if self.session_cache is not None:
            self.session_cache = SessionCache()

    def set_cache(self, checked):
        self.cache_allowed = (
            checked and self.disk_cache_allowed and not self.private and not self.busy
            and self.confirm("cache", self.text("cache_notice"))
        )
        self.cache_box.setChecked(self.cache_allowed)
        if self.cache_allowed:
            self.show_state("cache_active")

    def set_private(self, checked):
        self.private = checked
        self.updates.privacy_changed(checked)
        self.cache_allowed = False
        self.cache_box.setChecked(False)
        self.update_controls()
        if checked:
            self.reset_session_cache()
        if checked and self.busy:
            self.reset()

    def clear_cache(self, reset=False):
        if self.busy or not self.confirm("cache_clear", self.text("cache_clear_confirm")):
            return
        try:
            clear_cache()
        except (ValueError, OSError, sqlite3.Error):
            self.show_state("cache_unavailable")
            return
        self.cache_allowed = False
        self.cache_box.setChecked(False)
        if reset:
            self.updates.reset_preferences()
            self.reset()
        self.show_state("cache_cleared")

    def settings(self):
        dialog, layout = self.dialog("privacy")
        if not self.disk_cache_allowed:
            self.paragraph(layout, self.text("store_memory_cache"))
            removed, failed = self.cache_cleanup
            if removed or failed:
                self.paragraph(layout, self.text("store_cache_cleanup_failed" if failed else "store_cache_removed"))
            private = QCheckBox(self.text("private"), checked=self.private)
            private.clicked.connect(self.set_private)
            layout.addWidget(private)
            updates = QPushButton(update_text(self.lang, "title"))
            updates.clicked.connect(lambda: self.updates.show())
            layout.addWidget(updates)
            self.dialog_button(layout, "reset_session", self.reset)
            return self.show_dialog(dialog, layout)
        for key in ("privacy_info", "privacy_limits"):
            self.paragraph(layout, self.text(key))
        badge = self.paragraph(layout, "")
        try:
            location = str(default_cache_path())
        except (ValueError, OSError):
            location = self.text("unavailable")
        layout.addWidget(QLineEdit(location, readOnly=True))
        private = QCheckBox(self.text("private"), checked=self.private)
        private.clicked.connect(self.set_private)
        layout.addWidget(private)
        cache = QCheckBox(self.text("cache"), checked=self.cache_allowed)
        cache.clicked.connect(self.set_cache)
        layout.addWidget(cache)
        updates = QPushButton(update_text(self.lang, "title"))
        updates.clicked.connect(lambda: self.updates.show())
        layout.addWidget(updates)
        remove = self.dialog_button(layout, "cache_clear", lambda: self.clear_cache())
        self.dialog_button(layout, "reset_session", self.reset)
        remove_data = self.dialog_button(layout, "clear_data", lambda: self.clear_cache(reset=True))

        def refresh():
            try:
                size = self.text("privacy_size", size=f"{cache_size():,} B")
            except (ValueError, OSError):
                size = self.text("unavailable")
            active = "cache_ocr_off" if self.ocr.isChecked() and self.cache_allowed else (
                "cache_on" if self.cache_allowed and not self.private else "cache_off")
            badge.setText(f"{self.text(active)}  ·  {size}")
            cache.setChecked(self.cache_allowed)
            cache.setEnabled(not self.private and not self.busy)
            remove.setEnabled(not self.busy)
            remove_data.setEnabled(not self.busy)

        timer = QTimer(dialog, interval=400)
        timer.timeout.connect(refresh)
        timer.start()
        refresh()
        return self.show_dialog(dialog, layout)

    def ocr_setup(self):
        dialog, layout = self.dialog("ocr_setup")
        self.paragraph(layout, self.text("ocr_help"))
        output = Preview()
        output.setMinimumHeight(140)
        layout.addWidget(output)
        result = SimpleQueue()
        timer = QTimer(dialog, interval=75)

        def collect():
            try:
                result.put(diagnose())
            except OSError:
                result.put({})

        def check():
            output.display(self.text("ocr_checking"))
            button.setEnabled(False)
            Thread(target=collect).start()
            timer.start()

        def update():
            try:
                values = result.get_nowait()
            except Empty:
                return
            lines = []
            for name, (path, version, okay, languages) in values.items():
                lines.append(f"{name} {version or ''} · {self.text('available' if okay else 'unavailable')}")
                if path:
                    lines.append(path)
                if name == "tesseract":
                    lines.extend(f"{code} · {self.text('available' if code in languages else 'unavailable')}"
                                 for code in LANGUAGE_CODES)
            output.display("\n".join(lines) or self.text("unavailable"))
            timer.stop()
            button.setEnabled(True)

        timer.timeout.connect(update)
        button = self.dialog_button(layout, "ocr_check", check)
        check()
        return self.show_dialog(dialog, layout)

    def warnings(self):
        dialog, layout = self.dialog("warnings")
        dialog.resize(660, 330)
        output = Preview()

        def describe(issue):
            _, title, action = state_text(self.lang, issue_state(issue.message))
            return f"{title}\n{issue.path}\n{action}\n{issue.message}"

        output.display("\n\n".join(map(describe, self.report.issues)) or self.text("no_warnings"))
        layout.addWidget(output)
        return self.show_dialog(dialog, layout)

    def save_report(self):
        if self.busy or not (self.report.hits or self.report.issues):
            return None
        dialog, layout = self.dialog("export")
        self.paragraph(layout, self.text("export_notice"))
        flags = []
        for key, value in (("redact_paths", True), ("include_text", True), ("include_context", False)):
            checkbox = QCheckBox(self.text(key), checked=value)
            flags.append(checkbox)
            layout.addWidget(checkbox)

        def proceed():
            choices = [flag.isChecked() for flag in flags]
            dialog.accept()
            self.write_report(*choices)

        self.dialog_button(layout, "continue", proceed)
        dialog.setModal(True)
        return self.show_dialog(dialog, layout)

    def write_report(self, redact, matched, context):
        name, selected_filter = QFileDialog.getSaveFileName(
            self, self.text("export"), "", f"{self.text('report_json')} (*.json);;{self.text('report_csv')} (*.csv)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if name:
            if not Path(name).suffix:
                name += ".csv" if selected_filter.endswith("(*.csv)") else ".json"
            try:
                export(self.report, name, redact_paths=redact, fields=report_fields(matched, context))
                self.show_state("saved")
            except (ValueError, OSError):
                self.show_state("export_failed")
