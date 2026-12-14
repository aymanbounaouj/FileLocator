"""Draw synthetic OCR fixtures with an explicitly selected local font."""
from PIL import Image, ImageDraw, ImageFont


def render_sample(language, phrase, font_name):
    font = ImageFont.truetype(font_name, 64 if language == "ara" else 61)
    picture = Image.new("RGB", (1600, 500) if language == "ara" else (930, 200), "white")
    draw = ImageDraw.Draw(picture)
    if language == "ara":
        lines = [
            "تعليمات استخدام البرنامج",
            f"يمكنك استخدام {phrase} للعثور على الملفات",
            "يعمل التطبيق بدون إنترنت",
        ]
        for row, line in enumerate(lines):
            draw.text((1450, 80 + row * 110), line, font=font, fill="black",
                      anchor="ra", direction="rtl", language="ar")
    else:
        draw.text((465, 100), phrase, font=font, fill="black", anchor="mm")
    return picture
