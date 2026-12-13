"""Exercise the Qt desktop and verify actual mixed-direction layout geometry."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from unittest.mock import patch

from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from bidi_corpus import ARABIC, DIRECTIONAL, FILENAME, MARK, MIXED, SOURCE
from filelocator.engine import Report
from filelocator.matching import MODES
from filelocator.qt_desktop import Desktop, create_application
from filelocator.qt_preview import Preview


def wait_for(predicate, description):
    deadline = monotonic() + 18
    while monotonic() < deadline:
        QApplication.processEvents()
        if predicate():
            return
        sleep(.015)
    raise AssertionError(f"Timed out: {description}")


def selected_range(widget, start, stop):
    cursor = widget.textCursor()
    cursor.setPosition(widget.cursor_position(start))
    cursor.setPosition(widget.cursor_position(stop), QTextCursor.MoveMode.KeepAnchor)
    widget.setTextCursor(cursor)
    return cursor


def visual_layout(window, output):
    preview = Preview(window)
    preview.setWindowFlag(Qt.WindowType.Window)
    preview.setWindowTitle("Dossavio Unicode samples")
    preview.resize(620, 465)
    preview.colors = window.preview.colors
    position = SOURCE.index("المراجعة")
    preview.display(SOURCE, match=(position, position + len("المراجعة")))
    preview.show()
    QApplication.processEvents()
    document = preview.document()
    document.documentLayout().documentSize()
    assert document.characterCount() - 1 == len(preview.positions) - 1
    assert document.toRawText().replace("\u2029", "\n") == SOURCE.replace("\r\n", "\n")
    block = document.firstBlock()
    line = block.layout().lineAt(0)
    assert line.isValid()

    def x(word, offset=1):
        index = preview.cursor_position(ARABIC.index(word) + offset)
        return line.cursorToX(index)[0]

    # Logical order advances from right to left across words, while the
    # embedded Latin identifier advances from left to right.
    assert x("اكتملت") > x("المراجعة") > x("اليوم")
    assert x("Q4 2026", 1) < x("Q4 2026", 5)
    last = document.lastBlock()
    assert last.layout().lineCount() >= 2
    highlights = preview.extraSelections()
    assert preview.selected_source(highlights[-1].cursor) == "المراجعة"
    start = SOURCE.index("😀")
    stop = SOURCE.index(DIRECTIONAL) + len(DIRECTIONAL)
    selected_range(preview, start, stop)
    preview.copy()
    assert QApplication.clipboard().text() == SOURCE[start:stop]
    selected_range(preview, position, position)
    if output:
        assert preview.grab().save(str(output / "unicode-corpus.png"))
    preview.close()


def main(output=None):
    app = create_application()
    window = Desktop()
    window.show()
    raw = SOURCE.encode("utf-8")
    try:
        visual_layout(window, output)
        with TemporaryDirectory(prefix="filelocator-unicode-") as directory:
            directory = Path(directory).resolve(strict=True)
            path = Path(directory) / FILENAME
            path.write_bytes(raw)
            with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
                window.browse.menu().actions()[0].trigger()
            assert window.path.text() == str(path)
            window.path.clear()
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(path))])
            drop = QDropEvent(QPointF(1, 1), Qt.DropAction.CopyAction, mime,
                              Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
            window.path.dropEvent(drop)
            assert drop.isAccepted() and Path(window.path.text()) == path
            window.language.setCurrentIndex(2)
            QApplication.processEvents()
            assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
            assert window.sidebar.mapToGlobal(QPoint()).x() > window.split.mapToGlobal(QPoint()).x()
            window.query.setText(MARK)
            window.fields["mode"].setCurrentIndex(MODES.index("exact"))
            QTest.keyClick(window.query, Qt.Key.Key_Return)
            wait_for(lambda: not window.busy, "Arabic search completion")
            assert window.model.order, window.state
            first = window.selected()
            assert first and first.matched == MARK
            highlights = window.preview.extraSelections()
            assert window.preview.selected_source(highlights[-1].cursor) == MARK
            assert window.model.data(window.model.index(0, 0)) == FILENAME
            window.actions.menu().actions()[1].trigger()
            assert QApplication.clipboard().text() == MARK
            window.navigate(1)
            assert window.selected().start != first.start
            assert path.read_bytes() == raw
            target = Path(directory) / "synthetic-export.json"
            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "JSON (*.json)")):
                window.write_report(True, True, True)
            exported = target.read_text(encoding="utf-8")
            assert str(path.parent) not in exported and FILENAME in exported
            if output:
                window.theme_menu.setCurrentIndex(0)
                window.path.setText(FILENAME)
                QApplication.processEvents()
                assert window.grab().save(str(output / "arabic-desktop.png"))
                window.query.setText(MIXED)
                QApplication.processEvents()
                assert window.grab().save(str(output / "mixed-query.png"))
                window.query.setText(MARK)
                window.path.setText(str(path))
            window.filter.setText("not in any synthetic result")
            wait_for(lambda: window.table_stack.currentIndex() == 1, "empty filtered results")
            window.recovery["reset_filter"].click()
            wait_for(lambda: window.table_stack.currentIndex() == 0, "result filter cleared")
            window.set_private(True)
            assert window.cache_path() is None and not window.cache_box.isEnabled()
            window.set_private(False)
            cache = Path(directory) / "synthetic-cache.sqlite3"
            with (patch("filelocator.cache.cache_paths", return_value=(cache, Path(directory) / "legacy.sqlite3")),
                  patch.object(window, "confirm", return_value=True)):
                window.cache_box.click()
                assert window.cache_path() == cache
                window.start()
                wait_for(lambda: not window.busy, "cache search")
                with closing(sqlite3.connect(cache.as_uri() + "?mode=ro", uri=True)) as db:
                    assert db.execute("SELECT count(*) FROM extracts").fetchone()[0] > 0
                    window.clear_cache()
                    assert db.execute("SELECT count(*) FROM extracts").fetchone()[0] == 0
                assert window.cache_path() is None

            def cancelled(events, cancel, *_):
                if cancel.wait(5):
                    events.put(("done", Report(cancelled=True)))
                else:
                    events.put(("error", "error"))

            with patch("filelocator.qt_desktop.search_task", side_effect=cancelled):
                window.start()
                assert window.busy
                window.stop.click()
                wait_for(lambda: not window.busy, "search cancellation")
                assert window.report.cancelled
            window.reset()
            assert not window.preview.logical and not window.query.text()
            window.resize(800, 635)
            QApplication.processEvents()
            assert window.split.orientation() == Qt.Orientation.Vertical
            assert window.query.mapToGlobal(QPoint()).x() >= window.mapToGlobal(QPoint()).x()
            assert path.read_bytes() == raw
    finally:
        window.close()
    print("Qt desktop and Unicode layout, selection, highlighting, clipboard and source integrity passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    if args.capture:
        args.capture.mkdir(parents=True, exist_ok=True)
    main(args.capture)
