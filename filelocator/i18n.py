"""Desktop strings for the bundled locales."""

from .desktop_copy import STRINGS as DESKTOP_STRINGS
from .identity import RELEASE_CANDIDATE

LANGUAGES = {"en": "English", "fr": "Français", "ar": "العربية"}


def release_status(text):
    if RELEASE_CANDIDATE is not None:
        return text("release_candidate", number=RELEASE_CANDIDATE)
    return text("official_release")

# Each row contains the English, French, and Arabic copy for one control or state.
STRINGS = {
    "path": ("File or folder", "Fichier ou dossier", "ملف أو مجلد"),
    "file": ("File…", "Fichier…", "ملف…"),
    "folder": ("Folder…", "Dossier…", "مجلد…"),
    "query": ("Search for", "Rechercher", "ابحث عن"),
    "search": ("Search", "Rechercher", "بحث"),
    "filters": ("Filters", "Filtres", "عوامل التصفية"),
    "extensions": ("Types", "Types", "الأنواع"),
    "filename": ("Filename pattern", "Motif de fichier", "نمط اسم الملف"),
    "modified": ("Modified since (YYYY-MM-DD)", "Modifié depuis (AAAA-MM-JJ)", "تاريخ التعديل منذ (YYYY-MM-DD)"),
    "threshold": ("Fuzzy score", "Seuil approché", "حد التشابه"),
    "ocr": ("Local OCR", "OCR local", "التعرّف الضوئي المحلي"),
    "ocr_language": ("OCR languages", "Langues OCR", "لغات التعرّف"),
    "cancel": ("Cancel", "Annuler", "إلغاء"),
    "previous": ("Previous", "Précédent", "السابق"),
    "next": ("Next", "Suivant", "التالي"),
    "open": ("Open source", "Ouvrir la source", "فتح المصدر"),
    "export": ("Export…", "Exporter…", "تصدير…"),
    "warnings": ("Warnings", "Avertissements", "تحذيرات"),
    "source": ("Source", "Source", "المصدر"),
    "location": ("Location", "Emplacement", "الموضع"),
    "match": ("Match", "Correspondance", "التطابق"),
    "method": ("Extraction", "Extraction", "الاستخراج"),
    "score": ("Score", "Score", "الدرجة"),
    "preview": ("Source preview", "Aperçu de la source", "معاينة المصدر"),
    "initial": ("Choose a file or folder to begin.", "Choisissez un fichier ou un dossier.", "اختر ملفًا أو مجلدًا للبدء."),
    "working": ("Discovering files…", "Recherche des fichiers…", "جارٍ اكتشاف الملفات…"),
    "progress": ("Searching {i}/{n} · {name}", "Recherche {i}/{n} · {name}", "البحث {i}/{n} · {name}"),
    "cancelling": ("Cancelling…", "Annulation…", "جارٍ الإلغاء…"),
    "cancelled": ("Cancelled · partial results", "Annulé · résultats partiels", "أُلغي البحث · نتائج جزئية"),
    "limited": ("Limit reached · partial results", "Limite atteinte · résultats partiels", "بُلِغ الحد · نتائج جزئية"),
    "empty": ("No matches", "Aucune correspondance", "لا توجد تطابقات"),
    "done": ("{hits} matches", "{hits} correspondances", "{hits} تطابق"),
    "summary": ("{count} · {attempted}/{found} files · {warnings} warnings",
                "{count} · {attempted}/{found} fichiers · {warnings} avertissements",
                "{count} · {attempted}/{found} ملفات · {warnings} تحذيرات"),
    "error": ("Search failed", "Échec de la recherche", "تعذّر البحث"),
    "missing": ("Choose a file or folder and enter a search phrase.", "Choisissez une source et saisissez une requête.", "اختر مصدرًا وأدخل عبارة البحث."),
    "no_warnings": ("No warnings recorded.", "Aucun avertissement.", "لا توجد تحذيرات."),
    "saved": ("Report saved.", "Rapport enregistré.", "تم حفظ التقرير."),
    "unsafe_open": ("Open this source type manually in a text editor.",
                    "Ouvrez ce type de source dans un éditeur de texte.",
                    "افتح هذا النوع من المصادر يدويًا في محرر نصوص."),
    "report_json": ("JSON report", "Rapport JSON", "تقرير JSON"),
    "report_csv": ("CSV matches", "Correspondances CSV", "تطابقات CSV"),
    "light": ("Light", "Clair", "فاتح"),
    "dark": ("Dark", "Sombre", "داكن"),
    "exact": ("Exact", "Exact", "مطابق"),
    "normalized": ("Normalized", "Normalisé", "مطبّع"),
    "flexible": ("Flexible", "Flexible", "مرن"),
    "fuzzy": ("Fuzzy", "Approché", "تقريبي"),
    "regex": ("Regex", "Expression régulière", "تعبير نمطي"),
    "text": ("Text", "Texte", "نص"),
    "pdf-text": ("PDF text", "Texte PDF", "نص PDF"),
    "document": ("Document", "Document", "مستند"),
    "spreadsheet": ("Spreadsheet", "Feuille de calcul", "جدول بيانات"),
    "cache": ("Local cache", "Cache local", "ذاكرة محلية"),
    "cache_notice": ("Allow FileLocator to store extracted text and the source path on this device? You can clear the cache at any time.",
                     "Autoriser le stockage local du texte extrait et du chemin source ? Le cache peut être vidé à tout moment.",
                     "هل تسمح بتخزين النص المستخرج ومسار المصدر محليًا؟ يمكنك مسح الذاكرة في أي وقت."),
    "cache_clear": ("Clear cache", "Vider le cache", "مسح الذاكرة"),
    "cache_clear_confirm": ("Remove stored document text and paths from the local cache?",
                            "Supprimer du cache les textes et chemins enregistrés ?",
                            "هل تريد حذف النصوص والمسارات المحفوظة من الذاكرة المحلية؟"),
    "cache_cleared": ("Local cache cleared.", "Cache local vidé.", "تم مسح الذاكرة المحلية."),
}
STRINGS.update(DESKTOP_STRINGS)


def translate(language, key, **values):
    row = STRINGS.get(key)
    return row[tuple(LANGUAGES).index(language)].format(**values) if row else key
