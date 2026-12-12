"""Synthetic strings for visual and logical Unicode regression tests."""

ARABIC = "اكتملت المراجعة اليوم (Q4 2026). رقم المرجع: PDF-24."
ENGLISH = "English sample, reference [AB-19], 2026-12-12."
FRENCH = "Révision française : un café près de l’école."
MIXED = "Rapport d’étude - [AB-19] مراجعة ١٢:٣٠، (école 😀)."
COMBINING = "مُرَاجَعَةٌ — cafe\u0301 — [Q4 2026]"
DIRECTIONAL = "مرجع \u2066AB-19\u2069: مراجعة \u200f(١٢)."
FILENAME = "ملخص Q4 2026 [résumé 😀].txt"
MARK = "مراجعة"
PARAGRAPHS = (ARABIC, ENGLISH, FRENCH, MIXED, COMBINING, DIRECTIONAL, f"😀 {MARK} · {MARK}!",
              " ".join((MIXED, ARABIC, COMBINING)))
SOURCE = "\r\n".join(PARAGRAPHS)
