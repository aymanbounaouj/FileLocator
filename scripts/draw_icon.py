"""Render the Dossavio document-search mark."""
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    image = Image.new("RGBA", (512, 512))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((16, 16, 495, 495), radius=102, fill="#12624e")
    draw.rounded_rectangle((124, 143, 343, 377), radius=22, fill="#91bfae")
    draw.rounded_rectangle((154, 112, 375, 347), radius=22, fill="#f5faf7")
    draw.rounded_rectangle((187, 161, 333, 180), radius=9, fill="#387e67")
    draw.rounded_rectangle((187, 202, 294, 221), radius=9, fill="#6ba892")
    draw.line((333, 328, 390, 388), fill="#f5faf7", width=29)
    draw.ellipse((234, 221, 359, 346), fill="#12624e", outline="#f5faf7", width=24)
    target = Path(__file__).resolve().parents[1] / "filelocator"
    image.resize((128, 128), Image.Resampling.LANCZOS).save(target / "icon.png", optimize=True)
    image.save(target / "icon.ico", sizes=[(size, size) for size in (16, 24, 32, 48, 64, 128, 256)])


if __name__ == "__main__":
    main()
