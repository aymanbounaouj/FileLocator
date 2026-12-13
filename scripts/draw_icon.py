"""Render the Kezunor document-search mark."""
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    image = Image.new("RGBA", (512, 512))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((16, 16, 495, 495), radius=102, fill="#12624e")
    # A document outline and a bold K remain legible at taskbar sizes.
    ink = "#f5faf7"
    draw.line([(118, 394), (118, 118), (309, 118), (390, 199), (390, 394), (118, 394)],
              fill=ink, width=16, joint="curve")
    draw.line([(309, 118), (309, 199), (390, 199)], fill=ink, width=16, joint="curve")
    draw.line((190, 189, 190, 329), fill=ink, width=32)
    draw.line([(278, 192), (190, 273), (292, 331)], fill=ink, width=30, joint="curve")
    target = Path(__file__).resolve().parents[1] / "filelocator"
    image.resize((128, 128), Image.Resampling.LANCZOS).save(target / "icon.png", optimize=True)
    image.save(target / "icon.ico", sizes=[(size, size) for size in (16, 24, 32, 48, 64, 128, 256)])


if __name__ == "__main__":
    main()
