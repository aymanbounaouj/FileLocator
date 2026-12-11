"""Run with a graphical display: python -m tests.gui_smoke (or python tests/gui_smoke.py after install)."""
import tempfile
import time
from pathlib import Path
import tkinter as tk
from filelocator.gui import App

with tempfile.TemporaryDirectory() as folder:
    Path(folder,'sample.txt').write_text('hello world',encoding='utf-8')
    root=tk.Tk()
    app=App(root)
    try:
        app.path.set(folder); app.query.set('world'); app.start()
        deadline=time.monotonic()+8
        while time.monotonic()<deadline and not app.tree.get_children():
            root.update(); time.sleep(.03)
        assert len(app.tree.get_children())==1,app.status.get()
        app.tree.selection_set('0'); app.details()
        assert 'Line 1, column 7' in app.preview.get('1.0','end')
        print('GUI smoke PASS')
    finally: app.close()
