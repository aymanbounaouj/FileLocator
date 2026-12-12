"""Plain-text preview with original source offsets and Qt Unicode layout."""

from bisect import bisect_left

from PySide6.QtCore import QMimeData, Qt
from PySide6.QtGui import QColor, QTextCursor, QTextOption
from PySide6.QtWidgets import QTextEdit


def utf16_boundaries(text):
    """Map Qt UTF-16 cursor positions to original Python character offsets."""
    positions = [0]
    index = 0
    while index < len(text):
        character = text[index]
        if character == "\r" and text[index:index + 2] == "\r\n":
            index += 1
        if ord(character) > 0xFFFF:
            positions.append(index)
        index += 1
        positions.append(index)
    return positions


class Preview(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setAcceptDrops(False)
        self.setAcceptRichText(False)
        self.setTabChangesFocus(True)
        self.document().setDocumentMargin(12)
        option = self.document().defaultTextOption()
        option.setTextDirection(Qt.LayoutDirection.LayoutDirectionAuto)
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.document().setDefaultTextOption(option)
        self.logical = ""
        self.positions = [0]
        self.match = None
        self.heading_end = 0
        self.colors = None

    def display(self, source, *, heading="", match=None):
        self.logical = heading + source
        self.positions = utf16_boundaries(self.logical)
        self.heading_end = len(heading)
        self.match = tuple(offset + len(heading) for offset in match) if match else None
        self.setPlainText(self.logical)
        self.paint_ranges()
        cursor = self.textCursor()
        if self.match:
            cursor.setPosition(self.cursor_position(self.match[0]))
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def cursor_position(self, offset):
        return bisect_left(self.positions, offset)

    def selected_source(self, cursor=None):
        cursor = cursor if cursor is not None else self.textCursor()
        return self.logical[self.positions[cursor.selectionStart()]:self.positions[cursor.selectionEnd()]]

    def createMimeDataFromSelection(self):
        clipboard = QMimeData()
        clipboard.setText(self.selected_source())
        return clipboard

    def paint_ranges(self):
        if self.colors is None:
            return
        ranges = []
        if self.heading_end:
            ranges.append(self.color_range(0, self.heading_end, self.colors["muted"]))
        if self.match:
            ranges.append(self.color_range(*self.match, self.colors["mark_ink"], self.colors["mark"]))
        self.setExtraSelections(ranges)

    def color_range(self, start, end, foreground, background=None):
        selection = QTextEdit.ExtraSelection()
        selection.cursor = QTextCursor(self.document())
        selection.cursor.setPosition(self.cursor_position(start))
        selection.cursor.setPosition(self.cursor_position(end), QTextCursor.MoveMode.KeepAnchor)
        selection.format.setForeground(QColor(foreground))
        if background:
            selection.format.setBackground(QColor(background))
        return selection
