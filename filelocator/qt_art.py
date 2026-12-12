"""Render the FileLocator desktop glyphs and empty states with Qt."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

from .desktop_style import GLYPHS

BUTTON_GLYPHS = {
    "search": "search", "browse": "folder", "filters": "tune", "cancel": "cancel",
    "warnings": "warning", "previous": "left", "next": "right", "open": "open", "export": "export",
    "settings": "settings", "help": "help", "try_keyword": "search", "check_options": "tune",
    "verify_source": "folder", "reset_filter": "x",
}


def drawing(widget, width, height):
    scale = widget.devicePixelRatioF()
    bitmap = QPixmap(round(width * scale), round(height * scale))
    bitmap.setDevicePixelRatio(scale)
    bitmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(bitmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    return bitmap, painter


def icon(widget, key, colors, rtl):
    glyph = BUTTON_GLYPHS[key]
    if rtl and glyph in {"left", "right"}:
        glyph = "left" if glyph == "right" else "right"
    normal = colors["on_primary"] if widget.objectName() == "primary" else colors["text"]
    result = QIcon()
    for mode, color in ((QIcon.Mode.Normal, normal), (QIcon.Mode.Disabled, colors["disabled"])):
        bitmap, painter = drawing(widget, 16, 16)
        pen = QPen(QColor(color))
        pen.setWidthF(1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        for line in GLYPHS[glyph]:
            for first, second in zip(line, line[1:]):
                painter.drawLine(QPointF(*first), QPointF(*second))
        painter.end()
        result.addPixmap(bitmap, mode)
    return result


def illustration(widget, colors, *, source=False):
    bitmap, painter = drawing(widget, 64 if source else 226, 62 if source else 124)

    def paper(x, y, width, height):
        fold = width / 4
        shape = QPainterPath(QPointF(x, y))
        for point in ((x + width - fold, y), (x + width, y + fold),
                      (x + width, y + height), (x, y + height)):
            shape.lineTo(*point)
        shape.closeSubpath()
        painter.setPen(QPen(QColor(colors["art_line"]), 1.4))
        painter.setBrush(QColor(colors["surface"]))
        painter.drawPath(shape)
        painter.drawLine(QPointF(x + width - fold, y), QPointF(x + width - fold, y + fold))
        painter.drawLine(QPointF(x + width - fold, y + fold), QPointF(x + width, y + fold))
        for row, length in enumerate((.62, .52, .38) if not source else (.46,)):
            painter.drawLine(QPointF(x + 10, y + 20 + row * 9), QPointF(x + 10 + width * length, y + 20 + row * 9))

    if source:
        paper(13, 5, 38, 51)
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors["art"]))
        cloud = QPainterPath(QPointF(15, 104))
        cloud.cubicTo(1, 80, 43, 75, 58, 45)
        cloud.cubicTo(79, 4, 141, 1, 157, 40)
        cloud.cubicTo(170, 66, 217, 60, 219, 95)
        cloud.cubicTo(220, 115, 181, 111, 161, 111)
        cloud.lineTo(39, 111)
        cloud.closeSubpath()
        painter.drawPath(cloud)
        paper(67, 33, 75, 67)
        pen = QPen(QColor(colors["primary"]))
        pen.setWidth(5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(QColor(colors["art"]))
        painter.drawEllipse(QRectF(113, 63, 40, 40))
        painter.drawLine(QPointF(147, 97), QPointF(164, 115))
        for x, y, dx, dy in ((150, 25, 3, -10), (159, 29, 8, -7), (163, 36, 10, 0)):
            painter.drawLine(QPointF(x, y), QPointF(x + dx, y + dy))
    painter.end()
    return bitmap
