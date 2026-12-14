"""Settings, scheduling and a non-blocking Qt update notification dialog."""

from queue import Empty, SimpleQueue
from threading import Event, Thread
from time import monotonic, time
import webbrowser

from packaging.version import InvalidVersion, Version

from PySide6.QtCore import QDateTime, QLocale, QObject, QSettings, QTimer, Qt
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QWidget,
)

from .identity import LEGACY_UPDATE_SETTINGS_NAMESPACE, UPDATE_SETTINGS_NAMESPACE, __version__
from .distribution import PACKAGE_CACHE_NAMESPACE, distribution_channel
from .update_strings import update_text
from .updates import CHANNELS, CHECK_INTERVAL, CHECK_TIMEOUT, Result, automatic_due, check_updates


MIGRATED = "migration/update_preferences_v1"


def _settings_for(product):
    settings = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, product, "Updates")
    settings.setFallbacksEnabled(False)
    return settings


def _timestamp(value):
    try:
        seconds = int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return seconds if 0 < seconds < 4_102_444_800 else 0


def load_update_settings():
    """Copy known preferences once, leaving the legacy file available for rollback."""
    settings = _settings_for(UPDATE_SETTINGS_NAMESPACE)
    if settings.contains(MIGRATED):
        return settings
    legacy = _settings_for(LEGACY_UPDATE_SETTINGS_NAMESPACE)
    if not legacy.allKeys():
        return settings
    values = {}
    automatic = str(legacy.value("automatic", "")).lower()
    if automatic in {"true", "false"}:
        values["automatic"] = automatic == "true"
    channel = legacy.value("channel")
    if channel in CHANNELS:
        values["channel"] = channel
    for key in ("last_success", "last_automatic_attempt", "retry_after",
                *(f"remind/{channel}" for channel in CHANNELS)):
        seconds = _timestamp(legacy.value(key))
        if seconds:
            values[key] = seconds
    for channel in CHANNELS:
        key = f"skip/{channel}"
        value = legacy.value(key)
        if isinstance(value, str) and len(value) <= 50:
            try:
                values[key] = str(Version(value))
            except InvalidVersion:
                pass
    for key, value in values.items():
        if not settings.contains(key):
            settings.setValue(key, value)
    settings.setValue(MIGRATED, True)
    settings.sync()
    return settings


class DesktopUpdates(QObject):
    def __init__(self, window, settings=None, checker=check_updates):
        super().__init__(window)
        self.window = window
        self.distribution = distribution_channel()
        self.managed = self.distribution != "desktop"
        if settings is None:
            settings = _settings_for(PACKAGE_CACHE_NAMESPACE) if self.managed else load_update_settings()
        self.settings = settings
        self.settings.setFallbacksEnabled(False)
        self.checker = checker
        self.pending = None
        self.result = Result("idle")
        self.dialog = None
        self.closed = False
        self.last_attempt = 0
        self.retry_after = 0
        self.completions = SimpleQueue()
        self.poller = QTimer(self, interval=100)
        self.poller.timeout.connect(self.collect)
        self.scheduler = QTimer(self, interval=60_000)
        self.scheduler.timeout.connect(self.schedule)
        if not self.managed:
            self.scheduler.start()

    def text(self, key):
        return update_text(self.window.lang, key)

    @property
    def channel(self):
        choice = self.settings.value("channel", "stable")
        return choice if choice in CHANNELS else "stable"

    @property
    def enabled(self):
        return str(self.settings.value("automatic", False)).lower() == "true"

    def timestamp(self, key):
        return _timestamp(self.settings.value(key))

    def save(self, key, value):
        self.settings.setValue(key, value)
        self.settings.sync()

    def schedule(self):
        if not self.closed and automatic_due(
            enabled=self.enabled, private=self.window.private, now=time(),
            last_attempt=max(self.last_attempt, self.timestamp("last_automatic_attempt")),
            last_success=self.timestamp("last_success"),
            remind_after=self.timestamp(f"remind/{self.channel}"),
        ):
            self.start(automatic=True)

    def start(self, *, automatic=False):
        if self.managed or self.closed or self.pending is not None:
            return
        if automatic and (not self.enabled or self.window.private):
            return
        if time() < max(self.retry_after, self.timestamp("retry_after")):
            self.result = Result("rate_limited")
            self.render()
            return
        cancel = Event()
        channel = self.channel
        self.last_attempt = time()
        if automatic:
            self.save("last_automatic_attempt", int(self.last_attempt))
        self.pending = (cancel, automatic, channel, monotonic() + CHECK_TIMEOUT)
        self.result = Result("checking")
        self.render()

        def fetch():
            try:
                result = self.checker(channel, cancelled=cancel.is_set)
            except Exception:
                result = Result("network_error")
            self.completions.put(result)

        Thread(target=fetch, daemon=True, name="update-check").start()
        self.poller.start()

    def collect(self):
        try:
            result = self.completions.get_nowait()
        except Empty:
            if self.pending and monotonic() >= self.pending[3] and not self.pending[0].is_set():
                self.cancel_check("timeout")
            return
        cancel, automatic, channel, _ = self.pending
        self.pending = None
        self.poller.stop()
        if cancel.is_set() or self.closed or channel != self.channel:
            self.render()
            return
        if automatic and (self.window.private or not self.enabled):
            self.result = Result("cancelled")
            self.render()
            return
        self.result = result
        if result.state == "rate_limited":
            self.retry_after = time() + (result.retry_seconds or 3600)
            if not self.window.private:
                self.save("retry_after", int(self.retry_after))
        if result.state in {"available", "up_to_date", "incompatible"} and not self.window.private:
            self.save("last_success", int(time()))
        if automatic and result.release:
            if self.settings.value(f"skip/{channel}", "") == str(result.release.version):
                self.result = Result("skipped")
            else:
                self.show()
        self.render()

    def cancel_check(self, state="cancelled"):
        if self.pending:
            self.pending[0].set()
        self.result = Result(state)
        self.render()

    def privacy_changed(self, enabled):
        if enabled and self.pending and self.pending[1]:
            self.cancel_check()
        self.render()

    def reset_preferences(self):
        self.cancel_check("idle")
        migrated = self.settings.contains(MIGRATED)
        self.settings.clear()
        if migrated:
            self.settings.setValue(MIGRATED, True)
        self.settings.sync()
        self.last_attempt = 0
        self.retry_after = 0
        if self.dialog:
            self.dialog.close()

    def stop(self):
        self.closed = True
        self.scheduler.stop()
        self.poller.stop()
        self.cancel_check()

    def set_automatic(self, enabled):
        self.save("automatic", enabled)
        if not enabled and self.pending and self.pending[1]:
            self.cancel_check()
        self.render()

    def set_channel(self, channel):
        if channel == self.channel:
            return
        self.cancel_check("idle")
        self.save("channel", channel)
        self.render()

    def remind(self):
        if self.result.release:
            self.save(f"remind/{self.channel}", int(time()) + CHECK_INTERVAL)
            self.result = Result("postponed")
            self.render()

    def skip(self):
        if self.result.release:
            self.save(f"skip/{self.channel}", str(self.result.release.version))
            self.result = Result("skipped")
            self.render()

    def open_release(self):
        if self.result.release:
            webbrowser.open(self.result.release.page)

    def show(self, *, manual=False):
        if self.dialog is not None:
            self.dialog.raise_()
            self.dialog.activateWindow()
            if manual:
                self.start()
            return self.dialog
        dialog, layout = self.window.dialog("help", heading=False, width=440)
        dialog.setWindowTitle(self.text("title"))
        dialog.setMaximumWidth(660)
        dialog.finished.connect(self.dialog_closed)
        self.dialog = dialog

        layout.addWidget(QLabel(self.text("title"), objectName="title"))
        if self.managed:
            self.window.paragraph(layout, self.text("store_managed" if self.distribution == "store" else "package_managed"))
            self.window.paragraph(layout, f"{self.text('current')} · {__version__}")
            close = self.button(layout, "close", dialog.close)
            dialog.show()
            close.setFocus()
            return dialog
        self.window.paragraph(layout, self.text("notice"))
        self.privacy_label = self.window.paragraph(layout, self.text("private"))
        self.automatic = QCheckBox(self.text("auto"), checked=self.enabled)
        self.automatic.toggled.connect(self.set_automatic)
        layout.addWidget(self.automatic)
        form = QFormLayout()
        self.channels = QComboBox()
        for channel in CHANNELS:
            self.channels.addItem(self.text(channel), channel)
        self.channels.setCurrentIndex(self.channels.findData(self.channel))
        self.channels.currentIndexChanged.connect(lambda: self.set_channel(self.channels.currentData()))
        form.addRow(self.text("channel"), self.channels)
        form.addRow(self.text("current"), QLabel(__version__, objectName="update-installed"))
        self.last = QLabel(objectName="update-last")
        form.addRow(self.text("last"), self.last)
        layout.addLayout(form)
        self.status = self.window.paragraph(layout, "")
        self.status.setObjectName("update-status")
        self.status.setAccessibleName(self.text("check"))

        self.release_details = QWidget()
        details = QFormLayout(self.release_details)
        details.setContentsMargins(0, 0, 0, 0)
        self.version = QLabel(objectName="update-available")
        details.addRow(self.text("version"), self.version)
        self.assets = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.assets.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        details.addRow(self.assets)
        self.notes = QPlainTextEdit(readOnly=True, accessibleName=self.text("notes"))
        self.notes.setMaximumHeight(110)
        self.notes.setMinimumHeight(80)
        details.addRow(self.text("notes"), self.notes)
        layout.addWidget(self.release_details)
        self.reminders = QWidget()
        reminders = QHBoxLayout(self.reminders)
        reminders.setContentsMargins(0, 0, 0, 0)
        self.later = self.button(reminders, "later", self.remind)
        self.skip_version = self.button(reminders, "skip", self.skip)
        layout.addWidget(self.reminders)
        actions = QHBoxLayout()
        self.open = self.button(actions, "open", self.open_release, name="primary")
        self.check = self.button(actions, "check", self.start, name="primary")
        self.cancel_button = self.button(actions, "cancel", self.cancel_check)
        self.button(actions, "close", dialog.close)
        layout.addLayout(actions)
        self.render()
        dialog.show()
        (self.open if self.result.release else self.check).setFocus()
        if manual:
            self.start()
        return dialog

    def button(self, layout, key, callback, *, name=""):
        button = QPushButton(self.text(key), objectName=name)
        button.clicked.connect(lambda _checked=False: callback())
        layout.addWidget(button)
        return button

    def dialog_closed(self):
        self.dialog = None
        if self.pending and not self.pending[1]:
            self.cancel_check()

    def render(self):
        if self.managed:
            return
        if not self.dialog:
            return
        self.privacy_label.setVisible(self.window.private)
        direction = Qt.LayoutDirection.RightToLeft if self.window.lang == "ar" else Qt.LayoutDirection.LeftToRight
        self.dialog.setLayoutDirection(direction)
        last = self.timestamp("last_success")
        if last:
            locale = QLocale({"fr": "fr_FR", "ar": "ar_MA"}.get(self.window.lang, "en_US"))
            self.last.setText(locale.toString(QDateTime.fromSecsSinceEpoch(last), QLocale.FormatType.ShortFormat))
        else:
            self.last.setText(self.text("never"))
        status = self.text(self.result.state)
        if self.status.text() != status:
            self.status.setText(status)
            self.status.setAccessibleName(status)
            if self.dialog.isVisible():
                QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(self.status, status))
        release = self.result.release
        for widget in (self.release_details, self.open, self.reminders):
            widget.setVisible(release is not None)
        if release:
            self.version.setText(str(release.version))
            self.assets.setText("\n".join(f"{self.text(asset.kind)}  ·  {asset.name}" for asset in release.assets))
            self.notes.setPlainText(release.notes or self.text("no_notes"))
        self.later.setVisible(self.enabled)
        self.check.setVisible(release is None)
        self.check.setEnabled(self.pending is None)
        self.cancel_button.setVisible(self.pending is not None and not self.pending[0].is_set())
        self.dialog.adjustSize()
