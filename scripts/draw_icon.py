"""Render the original FileLocator document-and-location mark."""
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    image = Image.new("RGBA", (512, 512))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((16, 16, 495, 495), radius=102, fill="#12624e")
    draw.polygon([(141, 111), (288, 111), (365, 187), (365, 383), (141, 383)], fill="#f5faf7")
    draw.polygon([(288, 111), (365, 187), (288, 187)], fill="#b6dfcd")
    draw.rounded_rectangle((173, 218, 326, 235), radius=8, fill="#6ba892")
    draw.rounded_rectangle((173, 255, 265, 272), radius=8, fill="#6ba892")
    draw.line((320, 333, 385, 400), fill="#104737", width=30)
    draw.ellipse((242, 249, 354, 361), fill="#f5faf7", outline="#104737", width=23)
    draw.ellipse((288, 295, 308, 315), fill="#12624e")
    target = Path(__file__).resolve().parents[1] / "filelocator"
    image.resize((128, 128), Image.Resampling.LANCZOS).save(target / "icon.png", optimize=True)
    image.save(target / "icon.ico", sizes=[(size, size) for size in (16, 24, 32, 48, 64, 128, 256)])


if __name__ == "__main__":
    main()
