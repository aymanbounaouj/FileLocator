"""Palette and Tk drawing primitives for the FileLocator desktop."""

from base64 import b64encode
from math import hypot
import struct
import tkinter as tk
from tkinter import font, ttk
import zlib


THEMES = {
    "light": dict(bg="#f5f7f6", chrome="#e8efeb", sidebar="#edf3ef", surface="#ffffff", field="#ffffff",
                  toolbar="#fafcfb", table="#f2f5f3", text="#182420", muted="#45554e", edge="#ccd8d1",
                  accent="#22693b", primary="#246f3c", primary_hover="#195a30", selected="#dceee0",
                  hover="#edf5ef", shadow="#e0e8e3", warning="#855014", mark="#fbe3a2", mark_ink="#302100",
                  art="#edf6ee", art_line="#a0bcaa", disabled="#687a70", on_primary="#ffffff"),
    "dark": dict(bg="#192321", chrome="#202d28", sidebar="#202c26", surface="#222a26", field="#1c2521",
                 toolbar="#26322c", table="#2b3831", text="#edf5f0", muted="#b3c5bb", edge="#4b6355",
                 accent="#a9dfb7", primary="#25673e", primary_hover="#1b5431", selected="#355641",
                 hover="#34473e", shadow="#17201b", warning="#ffd096", mark="#785319", mark_ink="#fff6de",
                 art="#2b4234", art_line="#749b81", disabled="#a1b2a8", on_primary="#ffffff"),
}

SPACE = (4, 8, 12, 16, 20, 24)
PANEL_RADIUS = 13
MIN_CONTROL = 34

# The same 16-unit stroke grid is used throughout the dashboard.
GLYPHS = {
    "search": (((4, 4), (7, 3), (10, 4), (11, 7), (10, 10), (7, 11), (4, 10), (3, 7), (4, 4)),
               ((10, 10), (14, 14))),
    "folder": (((2, 5), (2, 13), (14, 13), (14, 5), (8, 5), (6, 3), (2, 3), (2, 5)),),
    "file": (((4, 2), (10, 2), (13, 5), (13, 14), (4, 14), (4, 2)),
             ((10, 2), (10, 5), (13, 5)), ((6, 8), (11, 8)), ((6, 11), (9, 11))),
    "layers": (((2, 6), (8, 2), (14, 6), (8, 10), (2, 6)), ((2, 9), (8, 13), (14, 9))),
    "filter": (((2, 3), (14, 3), (10, 8), (10, 13), (6, 11), (6, 8), (2, 3)),),
    "tune": (((2, 4), (14, 4)), ((2, 8), (14, 8)), ((2, 12), (14, 12)),
             ((5, 2), (5, 6)), ((10, 6), (10, 10)), ((7, 10), (7, 14))),
    "list": (((6, 4), (14, 4)), ((6, 8), (14, 8)), ((6, 12), (14, 12)),
             ((2, 4), (3, 4)), ((2, 8), (3, 8)), ((2, 12), (3, 12))),
    "warning": (((8, 2), (14, 13), (2, 13), (8, 2)), ((8, 6), (8, 9)), ((8, 11), (8, 11.3))),
    "cancel": (((5, 2), (11, 2), (14, 5), (14, 11), (11, 14), (5, 14), (2, 11), (2, 5), (5, 2)),
               ((4, 12), (12, 4))),
    "left": (((10, 3), (5, 8), (10, 13)),),
    "right": (((6, 3), (11, 8), (6, 13)),),
    "x": (((4, 4), (12, 12)), ((12, 4), (4, 12))),
    "open": (((8, 3), (14, 3), (14, 9)), ((14, 3), (8, 9)),
             ((6, 4), (3, 4), (3, 13), (12, 13), (12, 10))),
    "export": (((3, 8), (3, 14), (13, 14), (13, 8)), ((8, 10), (8, 2)), ((5, 5), (8, 2), (11, 5))),
    "settings": (((6, 2), (10, 2), (11, 4), (13, 5), (14, 8), (12, 10), (12, 12), (9, 14),
                  (7, 13), (4, 13), (3, 10), (2, 8), (3, 5), (5, 4), (6, 2)),
                 ((6, 8), (8, 6), (10, 8), (8, 10), (6, 8))),
    "help": (((5, 2), (11, 2), (14, 5), (14, 11), (11, 14), (5, 14), (2, 11), (2, 5), (5, 2)),
             ((6, 6), (7, 5), (9, 5), (10, 6), (8, 8), (8, 9)), ((8, 11), (8, 11.3))),
    "info": (((5, 2), (11, 2), (14, 5), (14, 11), (11, 14), (5, 14), (2, 11), (2, 5), (5, 2)),
             ((8, 7), (8, 11)), ((8, 5), (8, 5.3))),
}


def _png(size, pixels):
    def chunk(name, content):
        payload = name + content
        return struct.pack(">I", len(content)) + payload + struct.pack(">I", zlib.crc32(payload))

    rows = b"".join(b"\x00" + bytes(channel for x in range(size) for channel in pixels(x, y))
                   for y in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b64encode(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows))
                     + chunk(b"IEND", b""))


def _rgb(color):
    return tuple(bytes.fromhex(color[1:]))


class DesktopPanel(tk.Canvas):
    """Rounded panel chrome with native child controls."""

    def __init__(self, parent, px):
        super().__init__(parent, bd=0, highlightthickness=0, width=1, height=1, takefocus=False)
        self.px = px
        self.content = ttk.Frame(self, style="Surface.TFrame")
        self.shadow = self.create_polygon(0, 0, 1, 1, smooth=True, splinesteps=16)
        self.border = self.create_polygon(0, 0, 1, 1, smooth=True, splinesteps=16)
        self.window = self.create_window(px(7), px(6), window=self.content, anchor="nw")
        self.bind("<Configure>", self.resize)

    @staticmethod
    def outline(x, y, right, bottom, radius):
        return (x + radius, y, right - radius, y, right, y, right, y + radius,
                right, bottom - radius, right, bottom, right - radius, bottom,
                x + radius, bottom, x, bottom, x, bottom - radius, x, y + radius, x, y)

    def resize(self, event):
        w, h = event.width, event.height
        p = self.px
        radius = min(p(PANEL_RADIUS), w // 2, h // 2)
        self.coords(self.shadow, *self.outline(2, 2, w - 1, h - 1, radius))
        self.coords(self.border, *self.outline(1, 1, w - 3, h - 3, radius))
        self.itemconfigure(self.window, width=max(1, w - 2 * p(7)), height=max(1, h - 2 * p(7)))

    def apply(self, colors):
        self.configure(background=colors["bg"])
        self.itemconfigure(self.shadow, fill=colors["shadow"])
        self.itemconfigure(self.border, fill=colors["surface"], outline=colors["edge"])


class DesktopStyle:
    def __init__(self, root, style):
        self.root = root
        self.style = style
        self.factor = float(root.tk.call("tk", "scaling")) * .75
        self.images = {}

    def px(self, value):
        return round(value * self.factor)

    def glyph(self, theme, name, role="text"):
        key = theme, name, role
        if key in self.images:
            return self.images[key]
        size = max(13, self.px(16))
        ink = _rgb(THEMES[theme][role])
        segments = [(*first, second[0] - first[0], second[1] - first[1])
                    for line in GLYPHS[name] for first, second in zip(line, line[1:])]

        def pixel(x, y):
            x, y = (x + .5) * 16 / size, (y + .5) * 16 / size
            best = 2
            for x0, y0, dx, dy in segments:
                step = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
                best = min(best, hypot(x - x0 - step * dx, y - y0 - step * dy))
            opacity = round(255 * max(0, min(1, 1.22 - best)))
            return (*ink, opacity)

        self.images[key] = tk.PhotoImage(master=self.root, data=_png(size, pixel))
        return self.images[key]

    def apply(self, theme):
        c, style, p = THEMES[theme], self.style, self.px
        style.configure(".", background=c["bg"], foreground=c["text"], font="TkDefaultFont",
                        bordercolor=c["edge"], lightcolor=c["edge"], darkcolor=c["edge"],
                        troughcolor=c["table"], insertcolor=c["text"], arrowcolor=c["text"])
        self.root.configure(bg=c["bg"])
        family = font.nametofont("TkDefaultFont", root=self.root).actual("family")
        body = font.nametofont("TkDefaultFont", root=self.root)
        body.configure(size=10)
        style.configure("Brand.TLabel", font=(family, 20, "bold"), foreground=c["text"])
        style.configure("Summary.TLabel", foreground=c["muted"])
        style.configure("CardTitle.TLabel", font=(family, 12, "bold"), background=c["surface"])
        style.configure("PanelNote.TLabel", foreground=c["muted"], background=c["surface"])
        style.configure("Placeholder.TLabel", foreground=c["muted"], background=c["field"])
        style.configure("PreviewTitle.TLabel", font=(family, 14), background=c["surface"])
        style.configure("Status.TLabel", foreground=c["muted"])
        for name, foreground in (("neutral", c["text"]), ("success", c["accent"]), ("warning", c["warning"])):
            style.configure(f"{name}.Heading.TLabel", font=(family, 20, "bold"), foreground=foreground,
                            background=c["surface"])
        for role, color in (("Chrome", c["chrome"]), ("Side", c["sidebar"]), ("Surface", c["surface"])):
            style.configure(role + ".TFrame", background=color)
            style.configure(role + ".TLabel", background=color)
        style.configure("Brand.TLabel", background=c["chrome"])
        style.configure("Summary.TLabel", background=c["chrome"])
        style.configure("SidebarTitle.TLabel", background=c["sidebar"], font=(family, 10, "bold"))
        style.configure("FieldLabel.TLabel", font=(family, 10, "bold"))

        style.configure("Panel.TFrame", background=c["surface"], bordercolor=c["edge"], relief="solid", borderwidth=1)
        for name, layout, backing, foreground, active in (
                ("TButton", "Button", c["toolbar"], c["text"], c["hover"]),
                ("Accent.TButton", "Button", c["primary"], c["on_primary"], c["primary_hover"]),
                ("Nav.TButton", "Button", c["sidebar"], c["text"], c["hover"]),
                ("Mode.TRadiobutton", "Radiobutton", c["sidebar"], c["text"], c["hover"])):
            is_navigation = layout == "Radiobutton" or name == "Nav.TButton"
            children = [(layout + ".label", {"sticky": "nswe"})]
            style.layout(name, [("Button.border", {"sticky": "nswe", "children": [
                ("Button.focus", {"sticky": "nswe", "children": [
                    (layout + ".padding", {"sticky": "nswe", "children": children})]})]})])
            border = backing if is_navigation or name == "Accent.TButton" else c["edge"]
            style.configure(name, padding=(p(10), p(7)), width=0, relief="flat" if is_navigation else "solid",
                            anchor="w" if is_navigation else "center", background=backing, foreground=foreground,
                            bordercolor=border, lightcolor=border, darkcolor=border, focuscolor=c["accent"])
            selected = [("selected", c["selected"])] if is_navigation else []
            style.map(name, background=[("disabled", c["bg"]), *selected, ("pressed", active), ("active", active)],
                      bordercolor=[("focus", c["accent"]), *selected],
                      foreground=[("disabled", c["disabled"])])
        style.configure("TEntry", padding=(p(10), p(7)), fieldbackground=c["field"],
                        bordercolor=c["edge"], lightcolor=c["edge"], darkcolor=c["edge"])
        style.map("TEntry", bordercolor=[("focus", c["accent"])],
                  fieldbackground=[("disabled", c["bg"])])
        style.configure("TCombobox", padding=(p(8), p(6)), fieldbackground=c["field"])
        style.map("TCombobox", fieldbackground=[("readonly", c["field"])],
                  bordercolor=[("focus", c["accent"])], foreground=[("readonly", c["text"])])
        style.configure("TMenubutton", padding=(p(8), p(6)), background=c["toolbar"])
        style.map("TMenubutton", background=[("active", c["hover"])], foreground=[("disabled", c["disabled"])])
        style.configure("Side.TCheckbutton", background=c["sidebar"], padding=(p(5), p(5)))
        style.map("Side.TCheckbutton", background=[("active", c["hover"]), ("focus", c["hover"])])
        style.configure("Treeview", background=c["surface"], fieldbackground=c["surface"], foreground=c["text"],
                        rowheight=p(32), borderwidth=0)
        style.map("Treeview", background=[("selected", c["selected"])], foreground=[("selected", c["text"])])
        style.configure("Treeview.Heading", background=c["table"], foreground=c["text"], padding=(p(10), p(7)),
                        relief="flat")
        style.map("Treeview.Heading", background=[("active", c["hover"])])
        for orientation in ("Vertical", "Horizontal"):
            style.configure(f"{orientation}.TScrollbar", width=p(9), background=c["edge"], troughcolor=c["surface"])
        style.configure("Horizontal.TProgressbar", background=c["primary"], borderwidth=0, thickness=p(5))
