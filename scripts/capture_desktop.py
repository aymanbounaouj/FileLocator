"""Capture FileLocator itself on a generated demonstration corpus."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from PIL import ImageGrab

from benchmark import make_document
from filelocator.gui import App, create_root


def capture(root, path):
    root.lift()
    root.update()
    sleep(.12)
    root.update()
    if sys.platform == "win32":
        image = ImageGrab.grab(window=int(root.wm_frame(), 0))
    else:
        x, y = root.winfo_rootx(), root.winfo_rooty()
        image = ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + root.winfo_height()))
    image.convert("RGB").save(path, optimize=True)


def main(output):
    output = output.resolve()
    original = Path.cwd()
    with TemporaryDirectory(prefix="filelocator-demo-") as folder:
        os.chdir(folder)
        try:
            corpus = Path("Example documents")
            corpus.mkdir()
            (corpus / "01 Review notes.txt").write_text(
                "Design review\n\nThe cobalt target is the sample delivery milestone.\n"
                "Confirm the scope and add the checklist before handoff.\n", encoding="utf-8")
            (corpus / "02 Milestones.md").write_text(
                "# Example milestones\n\n- Cobalt target confirmed for the next build.\n", encoding="utf-8")
            make_document(corpus / "03 Demo appendix.pdf", rows=2)
            root, drop_type = create_root()
            app = App(root, drop_type=drop_type)
            try:
                root.geometry("1120x700+30+30")
                root.attributes("-topmost", True)
                app.theme_box.current(0)
                app.change_theme()
                app.path.set(str(corpus))
                app.query.set("cobalt target")
                app.start()
                end = monotonic() + 15
                while (app.busy or len(app.tree.get_children()) != 4) and monotonic() < end:
                    root.update()
                    sleep(.02)
                assert len(app.tree.get_children()) == 4 and app.selected()
                assert app.preview.get("highlight.first", "highlight.last") == "cobalt target"
                capture(root, output / "filelocator-search.png")
                app.theme_box.current(1)
                app.change_theme()
                capture(root, output / "filelocator-dark.png")
                app.query.set("phrase outside this corpus")
                app.start()
                while app.busy and monotonic() < end:
                    root.update()
                    sleep(.02)
                assert not app.busy and app.status.get() == "No matches found"
                capture(root, output / "filelocator-empty.png")
            finally:
                app.close()
        finally:
            os.chdir(original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output)
