"""Exercise the real Qt update dialog with an isolated settings file and fake transport."""

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from unittest.mock import patch

from packaging.version import Version
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton

from filelocator.identity import LEGACY_UPDATE_SETTINGS_NAMESPACE, PROJECT_URL, UPDATE_SETTINGS_NAMESPACE
from filelocator.qt_desktop import Desktop, create_application
from filelocator.qt_updates import load_update_settings
from filelocator.update_strings import update_text
from filelocator.updates import Asset, Release, Result


def wait(app, condition, timeout=4):
    deadline = monotonic() + timeout
    while not condition() and monotonic() < deadline:
        app.processEvents()
        sleep(.02)
    assert condition()


def verify_migration(folder):
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, folder)

    def settings(product):
        result = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, product, "Updates")
        result.setFallbacksEnabled(False)
        return result

    legacy = settings(LEGACY_UPDATE_SETTINGS_NAMESPACE)
    for key, value in {
        "automatic": True, "channel": "preview", "last_success": 1_800_000_000,
        "retry_after": "invalid", "remind/preview": 1_800_000_100,
        "skip/preview": "0.4.0rc1", "search_query": "synthetic private field",
    }.items():
        legacy.setValue(key, value)
    legacy.sync()
    before = Path(legacy.fileName()).read_bytes()
    current = settings(UPDATE_SETTINGS_NAMESPACE)
    current.setValue("channel", "stable")
    current.sync()
    migrated = load_update_settings()
    assert migrated.value("channel") == "stable"
    assert migrated.value("automatic", type=bool)
    assert migrated.value("last_success", type=int) == 1_800_000_000
    assert migrated.value("remind/preview", type=int) == 1_800_000_100
    assert migrated.value("skip/preview") == "0.4.0rc1"
    assert not migrated.contains("retry_after") and not migrated.contains("search_query")
    window = Desktop()
    try:
        window.updates.reset_preferences()
    finally:
        window.close()
    restarted = load_update_settings()
    assert not restarted.contains("automatic") and not restarted.contains("channel")
    assert Path(legacy.fileName()).read_bytes() == before


def main():
    app = create_application()
    with TemporaryDirectory(prefix="dossavio-settings-migration-") as folder:
        verify_migration(folder)
    with TemporaryDirectory(prefix="filelocator-update-test-") as folder:
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, folder)
        window = Desktop()
        window.resize(760, 520)
        updater = window.updates
        fake_calls = []
        started = Event()
        saw_cancellation = Event()
        running = Event()
        page = f"{PROJECT_URL}/releases/tag/v1.0.0"
        update = Result("available", Release(Version("1.0.0"), page, "Arabic مرحبا · HTML <b>literal</b>", (
            Asset("installer", "Dossavio-1.0.0-windows-x86_64-setup.exe"),
            Asset("portable", "Dossavio-1.0.0-windows-x86_64.zip"),
        )))

        def checker(channel, *, cancelled):
            fake_calls.append(channel)
            if running.is_set():
                started.set()
                deadline = monotonic() + 3
                while not cancelled() and monotonic() < deadline:
                    sleep(.02)
                if cancelled():
                    saw_cancellation.set()
                    return Result("cancelled")
                return Result("timeout")
            return update

        updater.checker = checker
        window.show()
        assert not updater.enabled and updater.channel == "stable"
        updater.schedule()
        assert not fake_calls
        assert not Path(updater.settings.fileName()).exists()
        settings = window.settings()
        next(button for button in settings.findChildren(QPushButton)
             if button.text() == update_text("en", "title")).click()
        dialog = updater.dialog
        assert dialog.isVisible() and not fake_calls
        assert dialog.width() <= 660
        assert updater.status.accessibleName() == update_text("en", "idle")
        QTest.keyClick(updater.check, Qt.Key.Key_Space)
        wait(app, lambda: updater.result.state == "available")
        assert fake_calls == ["stable"]
        assert updater.notes.toPlainText() == update.release.notes
        assert updater.version.text() == "1.0.0" and updater.timestamp("last_success")
        with patch("filelocator.qt_updates.webbrowser.open") as opened:
            opened.assert_not_called()
            updater.open.click()
            opened.assert_called_once_with(page)
        updater.skip_version.click()
        assert updater.settings.value("skip/stable") == "1.0.0"
        assert updater.result.state == "skipped"
        updater.check.click()
        wait(app, lambda: updater.result.state == "available")
        assert updater.result.release == update.release
        updater.automatic.click()
        assert updater.enabled
        updater.later.click()
        assert updater.timestamp("remind/stable") > updater.timestamp("last_success")
        before = len(fake_calls)
        window.set_private(True)
        updater.schedule()
        assert len(fake_calls) == before
        window.set_private(False)
        updater.channels.setCurrentIndex(updater.channels.findData("preview"))
        assert updater.channel == "preview"
        updater.settings.remove("last_success")
        updater.last_attempt = 0
        running.set()
        updater.schedule()
        wait(app, started.is_set)
        window.set_private(True)
        wait(app, saw_cancellation.is_set)
        wait(app, lambda: updater.pending is None)
        assert fake_calls[-1] == "preview" and updater.result.state == "cancelled"
        assert not updater.timestamp("last_success")
        assert updater.timestamp("last_automatic_attempt")
        running.clear()
        dialog.close()
        settings.close()
        window.set_private(False)
        for language in ("fr", "ar"):
            window.language.setCurrentIndex(window.language.findData(language))
            help_dialog = window.help()
            next(button for button in help_dialog.findChildren(QPushButton)
                 if button.text() == update_text(language, "check")).click()
            wait(app, lambda: updater.result.state == "available")
            dialog = updater.dialog
            assert dialog.windowTitle() == update_text(language, "title")
            assert dialog.height() <= 520
            if language == "ar":
                assert dialog.layoutDirection() == Qt.LayoutDirection.RightToLeft
            dialog.close()
            help_dialog.close()
        updater.reset_preferences()
        assert not updater.enabled and not updater.timestamp("last_success")
        window.close()
    print("Qt update smoke PASS: settings and Help entry points, keyboard, locales, explicit browser action, "
          "consent, private cancellation, reminders, and safe settings reset")


if __name__ == "__main__":
    main()
