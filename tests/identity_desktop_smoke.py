"""Verify the real desktop identity, layout and opt-in About links."""

import argparse
from pathlib import Path
import sys
from unittest.mock import call, patch

from filelocator.i18n import LANGUAGES, release_status
from filelocator.identity import ABOUT_LINKS, AUTHOR, GIT_TAG, PRODUCT_DISPLAY, QT_COPYRIGHT, __version__


def qt_smoke(output):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QPushButton

    from filelocator.qt_desktop import Desktop, create_application

    application = create_application()
    window = Desktop()
    window.show()
    try:
        for index, language in enumerate(LANGUAGES):
            window.language.setCurrentIndex(index)
            for theme in range(2):
                window.resize(1320 if index == 0 else 800, 680)
                window.theme_menu.setCurrentIndex(theme)
                application.processEvents()
                status = release_status(window.text)
                author = window.text("author_attribution", author=AUTHOR)
                assert window.windowTitle() == PRODUCT_DISPLAY
                assert window.footer_release.text() == f"{PRODUCT_DISPLAY} · {status}"
                assert window.footer_attribution.text() == author
                assert window.layoutDirection() == (
                    Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight)
                for widget in (window.footer_identity, window.summary, window.actions):
                    position = widget.mapTo(window, widget.rect().topLeft())
                    assert widget.isVisible() and window.rect().contains(position)
                    assert window.rect().contains(position + widget.rect().bottomRight()), widget.objectName()
                if output and theme == int(index == 2):
                    assert window.grab().save(str(output / f"qt-footer-{language}.png"))
                with patch("filelocator.qt_dialogs.webbrowser.open") as browser:
                    about = window.about()
                    application.processEvents()
                    labels = [label.text() for label in about.findChildren(QLabel)]
                    assert {PRODUCT_DISPLAY, status, author, window.text("tagline")} <= set(labels)
                    assert QT_COPYRIGHT in labels
                    assert window.text("about_qt_license") in labels
                    assert any(__version__ in label and GIT_TAG in label for label in labels)
                    assert not any(PRODUCT_DISPLAY in label and __version__ in label for label in labels)
                    browser.assert_not_called()
                    if output and theme == int(index == 2):
                        assert about.grab().save(str(output / f"qt-about-{language}.png"))
                    buttons = {button.text(): button for button in about.findChildren(QPushButton)}
                    for key in ABOUT_LINKS:
                        buttons[window.text(key)].click()
                    assert browser.call_args_list == [call(url) for url in ABOUT_LINKS.values()]
                    about.close()
                    application.processEvents()
    finally:
        window.close()
    print("Qt identity PASS (English, French, Arabic, light, dark, compact, About and explicit links)")


def tk_smoke(output):
    from tkinter import ttk

    from dashboard_smoke import settle, verify_bounds_after_resize
    from filelocator.gui import App, create_root

    def descendants(parent):
        for child in parent.winfo_children():
            yield child
            yield from descendants(child)

    root, drag_type = create_root()
    app = App(root, drop_type=drag_type)
    try:
        for index, language in enumerate(LANGUAGES):
            app.language_box.current(index)
            app.change_language()
            app.theme_box.current(int(language == "ar"))
            app.change_theme()
            root.geometry(f"{1320 if index == 0 else 820}x665+24+24")
            settle(root)
            status = release_status(app.text)
            author = app.text("author_attribution", author=AUTHOR)
            assert root.title() == PRODUCT_DISPLAY
            assert app.view.footer_product.cget("text") == PRODUCT_DISPLAY
            assert app.view.footer_release.cget("text") == status
            assert app.view.footer_author.cget("text") == AUTHOR
            assert app.view.footer_attribution.cget("text") == app.text("author_attribution", author="").strip()
            verify_bounds_after_resize(root, (app.view.footer_identity, app.view.footer_text, app.result_actions))
            if output and index == 0:
                sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
                from capture_desktop import capture

                root.attributes("-topmost", True)
                capture(root, output / "tk-footer-en.png")
                root.attributes("-topmost", False)
            with patch("filelocator.gui.webbrowser.open") as browser:
                dialog = app.about()
                settle(root, 150)
                labels = [child.cget("text") for child in descendants(dialog) if isinstance(child, ttk.Label)]
                assert {PRODUCT_DISPLAY, status, author} <= set(labels)
                assert any(__version__ in label and GIT_TAG in label for label in labels)
                browser.assert_not_called()
                if output and index == 0:
                    dialog.attributes("-topmost", True)
                    capture(dialog, output / "tk-about-en.png")
                buttons = {child.cget("text"): child for child in descendants(dialog) if isinstance(child, ttk.Button)}
                for key in ABOUT_LINKS:
                    buttons[app.text(key)].invoke()
                assert browser.call_args_list == [call(url) for url in ABOUT_LINKS.values()]
                dialog.destroy()
    finally:
        app.close()
    print("Tk identity PASS (English, French, Arabic, compact, About and explicit links)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tk", action="store_true")
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    if args.capture:
        args.capture.mkdir(parents=True, exist_ok=True)
    (tk_smoke if args.tk else qt_smoke)(args.capture)
