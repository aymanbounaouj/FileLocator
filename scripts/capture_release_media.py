"""Capture the Qt desktop and its search flow using synthetic source files."""
import argparse
from contextlib import chdir
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from PySide6.QtCore import QRect, QSettings, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath
from PySide6.QtTest import QTest

from filelocator.identity import PRODUCT_NAME, TAGLINE
from filelocator.qt_desktop import Desktop, create_application


def wait_for_results(app, window, count):
    deadline = monotonic() + 12
    while window.busy and monotonic() < deadline:
        app.processEvents()
        sleep(.015)
    app.processEvents()
    assert not window.busy and len(window.report.hits) == count and not window.report.issues
    if count:
        assert window.preview.extraSelections()


def screenshot(app, window, output):
    app.processEvents()
    assert window.grab().save(str(output))


def social_card(output, project):
    image = QImage(1280, 640, QImage.Format.Format_RGB32)
    image.fill(QColor("#edf2ec"))
    painter = QPainter(image)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    painter.drawImage(QRect(64, 95, 76, 76), QImage(str(project / "filelocator/icon.png")))
    for words, top, size, color, weight in (
        (PRODUCT_NAME, 183, 83, "#132b23", QFont.Weight.Bold),
        ("Search inside your files.", 287, 31, "#3f6354", QFont.Weight.Normal),
        (TAGLINE, 515, 24, "#266348", QFont.Weight.DemiBold),
    ):
        font = QFont("Segoe UI")
        font.setPixelSize(size)
        font.setWeight(weight)
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(QRect(66, top, 455, size + 25), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, words)
    view = QImage(str(output / "kezunor-search.png"))
    assert not view.isNull()
    frame = QRect(523, 108, 726, round(726 * view.height() / view.width()))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#bdd1c5"))
    painter.drawRoundedRect(frame.translated(0, 11), 14, 14)
    clip = QPainterPath()
    clip.addRoundedRect(frame, 12, 12)
    painter.setClipPath(clip)
    painter.drawImage(frame, view)
    painter.end()
    assert image.save(str(output / "kezunor-social.png"))


def capture(output):
    project = Path(__file__).resolve().parents[1]
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="kezunor-synthetic-media-") as folder, chdir(folder):
        scratch = Path(folder)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(scratch / "settings"))
        document = Path("Demo notes.txt")
        document.write_text(
            "Release checklist\n\nReview the cobalt target before handoff.\n"
            "Add the backup to the delivery folder.\nConfirm the cobalt target with the review team.\n",
            encoding="utf-8",
        )
        arabic = Path("ملخص المراجعة.txt")
        arabic.write_text("مستند تجريبي\n\nاكتملت المراجعة اليوم (Q4 2026).\nرقم المرجع PDF-24.\n", encoding="utf-8")
        app = create_application()
        window = Desktop()
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        window.resize(1200, 676)
        window.show()
        window.theme_menu.setCurrentIndex(0)
        window.path.setText(document.name)
        window.query.setFocus()
        assert not window.updates.enabled
        for number in range(120):
            if number == 12:
                QTest.keyClicks(window.query, "cobalt target", delay=28)
            if number == 31:
                QTest.keyClick(window.query, Qt.Key.Key_Return)
                wait_for_results(app, window, 2)
            if number == 43:
                assert "Line 3" in window.location(window.selected())
                screenshot(app, window, output / "kezunor-search.png")
            if number == 78:
                window.next.click()
                assert "Line 5" in window.location(window.selected())
            screenshot(app, window, scratch / f"{number:03}.png")
        window.language.setCurrentIndex(1)
        window.theme_menu.setCurrentIndex(1)
        screenshot(app, window, output / "kezunor-dark-fr.png")
        window.language.setCurrentIndex(2)
        window.theme_menu.setCurrentIndex(0)
        window.path.setText(arabic.name)
        window.query.setText("المراجعة")
        window.start()
        wait_for_results(app, window, 1)
        assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
        selections = window.preview.extraSelections()
        assert window.preview.selected_source(selections[-1].cursor) == "المراجعة"
        screenshot(app, window, output / "kezunor-arabic.png")
        window.close()
        app.processEvents()
        social_card(output, project)
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "12",
            "-i", str(scratch / "%03d.png"), "-an", "-vf",
            "scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            "pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=0xedf2ec",
            "-c:v", "libx264", "-crf", "19",
            "-pix_fmt", "yuv420p", "-map_metadata", "-1", "-movflags", "+faststart",
            str(output / "kezunor-demo.mp4"),
        ], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    capture(parser.parse_args().output)
