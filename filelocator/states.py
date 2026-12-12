"""User-facing search states and recovery guidance for each desktop locale."""

from .i18n import LANGUAGES

STATES = {
    "initial": ("neutral", ("Search your documents", "Choose a file or folder, type a phrase, and select Search."),
                ("Recherchez dans vos documents", "Choisissez une source, saisissez une phrase, puis lancez la recherche."),
                ("ابحث في مستنداتك", "اختر ملفًا أو مجلدًا، ثم أدخل عبارة واضغط بحث.")),
    "missing_source": ("warning", ("Choose a source", "Select a file or folder to search."),
                       ("Choisissez une source", "Sélectionnez un fichier ou un dossier."),
                       ("اختر مصدرًا", "حدد ملفًا أو مجلدًا للبحث فيه.")),
    "missing_query": ("warning", ("Enter a search phrase", "Type a word or phrase in the search field."),
                      ("Saisissez une requête", "Tapez un mot ou une phrase dans le champ de recherche."),
                      ("أدخل عبارة بحث", "اكتب كلمة أو عبارة في حقل البحث.")),
    "invalid_path": ("warning", ("Source unavailable", "Choose an existing file or folder on a local drive."),
                     ("Source indisponible", "Choisissez un fichier ou dossier existant sur un disque local."),
                     ("المصدر غير متاح", "اختر ملفًا أو مجلدًا موجودًا على قرص محلي.")),
    "unsupported": ("warning", ("Unsupported format", "Choose a supported document type or review search filters."),
                    ("Format non pris en charge", "Choisissez un format pris en charge ou révisez les filtres."),
                    ("تنسيق غير مدعوم", "اختر تنسيقًا مدعومًا أو راجع عوامل التصفية.")),
    "no_files": ("neutral", ("No searchable files", "Choose another source, relax the filters, or enable OCR for images."),
                 ("Aucun fichier à rechercher", "Changez de source, réduisez les filtres ou activez l’OCR pour les images."),
                 ("لا توجد ملفات قابلة للبحث", "اختر مصدرًا آخر أو خفف التصفية أو فعّل التعرّف للصور.")),
    "working": ("neutral", ("Discovering files…", "Finding supported files. You can cancel at any time."),
                ("Recherche des fichiers…", "Identification des formats pris en charge. Vous pouvez annuler."),
                ("جارٍ اكتشاف الملفات…", "يجري تحديد الملفات المدعومة. يمكنك الإلغاء في أي وقت.")),
    "progress": ("neutral", ("Searching {i}/{n}", "Searching {name}. Select Cancel to stop."),
                 ("Recherche {i}/{n}", "Recherche dans {name}. Sélectionnez Annuler pour arrêter."),
                 ("البحث {i}/{n}", "البحث في {name}. اضغط إلغاء لإيقاف العملية.")),
    "pdf_progress": ("neutral", ("Reading PDF · {i}/{n} pages", "Searching {name}. Select Cancel to stop."),
                     ("Lecture PDF · {i}/{n} pages", "Recherche dans {name}. Sélectionnez Annuler pour arrêter."),
                     ("قراءة PDF · {i}/{n} صفحة", "البحث في {name}. اضغط إلغاء لإيقاف العملية.")),
    "ocr_progress": ("neutral", ("Searching locally with OCR · {i}/{n}", "Processing {name}. Scans may take longer."),
                     ("Recherche avec OCR local · {i}/{n}", "Traitement de {name}. Les scans peuvent prendre plus de temps."),
                     ("البحث باستخدام التعرّف المحلي · {i}/{n}", "معالجة {name}. قد تستغرق الصور وقتًا أطول.")),
    "complete": ("success", ("{hits} matches", "Select a result to inspect the original context."),
                 ("{hits} correspondances", "Sélectionnez un résultat pour lire le contexte d’origine."),
                 ("عدد التطابقات: {hits}", "حدد نتيجة لمراجعة السياق الأصلي.")),
    "empty": ("neutral", ("No matches found", "All selected files were searched. Try another phrase or search mode."),
              ("Aucune correspondance", "Tous les fichiers sélectionnés ont été parcourus. Essayez une autre requête ou un autre mode."),
              ("لم يُعثر على تطابقات", "اكتمل البحث في الملفات المحددة. جرّب عبارة أو وضع بحث آخر.")),
    "with_warnings": ("warning", ("{hits} matches with warnings", "Review Warnings to see what may have been missed."),
                      ("{hits} correspondances avec avertissements", "Consultez les avertissements pour vérifier la couverture."),
                      ("عدد التطابقات: {hits} مع تحذيرات", "راجع التحذيرات لمعرفة ما قد يكون قد فات.")),
    "incomplete_empty": ("warning", ("No confirmed matches · incomplete search", "Some content was skipped. Open Warnings before drawing a conclusion."),
                          ("Aucune correspondance confirmée · recherche incomplète", "Du contenu a été ignoré. Consultez les avertissements."),
                          ("لا تطابقات مؤكدة · البحث غير مكتمل", "تم تجاوز بعض المحتوى. راجع التحذيرات قبل استنتاج النتيجة.")),
    "password": ("warning", ("Password-protected document", "Use an unlocked copy if you have permission to search it."),
                 ("Document protégé par mot de passe", "Utilisez une copie déverrouillée si vous en avez l’autorisation."),
                 ("المستند محمي بكلمة مرور", "استخدم نسخة غير مقفلة إذا كنت مخولًا بالبحث فيها.")),
    "corrupt": ("warning", ("Document could not be read", "Open the document in its original application and try a healthy copy."),
                ("Document illisible", "Ouvrez-le dans son application habituelle et essayez une copie intacte."),
                ("تعذرت قراءة المستند", "افتحه في تطبيقه الأصلي أو جرّب نسخة سليمة.")),
    "permission": ("warning", ("Permission denied", "Choose a source you can read or an export location you can write to."),
                    ("Accès refusé", "Choisissez une source lisible ou un emplacement d’export accessible en écriture."),
                    ("تم رفض الإذن", "اختر مصدرًا يمكنك قراءته أو موقع تصدير يمكنك الكتابة فيه.")),
    "ocr_required": ("warning", ("Local OCR may be needed", "Open OCR setup to check support for scans and images."),
                      ("L’OCR local peut être nécessaire", "Ouvrez la configuration OCR pour les scans et les images."),
                      ("قد يلزم التعرّف الضوئي المحلي", "افتح إعداد التعرّف للتحقق من دعم الصور والمستندات الممسوحة.")),
    "ocr_unavailable": ("warning", ("OCR tools unavailable", "Open OCR setup to check Tesseract and Poppler."),
                         ("Outils OCR indisponibles", "Ouvrez la configuration OCR pour vérifier Tesseract et Poppler."),
                         ("أدوات التعرّف غير متاحة", "افتح إعداد التعرّف للتحقق من Tesseract وPoppler.")),
    "ocr_language_missing": ("warning", ("OCR language unavailable", "Check installed languages in OCR setup, then select an available language."),
                              ("Langue OCR indisponible", "Vérifiez les langues installées, puis sélectionnez une langue disponible."),
                              ("لغة التعرّف غير متاحة", "تحقق من اللغات المثبتة ثم اختر لغة متاحة.")),
    "invalid_regex": ("warning", ("Invalid regular expression", "Check the pattern or switch to a text search mode."),
                       ("Expression régulière invalide", "Corrigez le motif ou choisissez un mode de recherche textuel."),
                       ("تعبير نمطي غير صالح", "صحح النمط أو اختر وضع بحث نصي.")),
    "regex_timeout": ("warning", ("Regular expression timed out", "Simplify the expression or use a text search mode."),
                       ("Délai de l’expression régulière dépassé", "Simplifiez le motif ou utilisez une recherche textuelle."),
                       ("انتهت مهلة التعبير النمطي", "بسّط التعبير أو استخدم وضع البحث النصي.")),
    "parser_timeout": ("warning", ("Document processing timed out", "Try a smaller document or narrow the search."),
                        ("Délai de traitement dépassé", "Essayez un document plus petit ou réduisez la recherche."),
                        ("انتهت مهلة معالجة المستند", "جرّب مستندًا أصغر أو ضيّق نطاق البحث.")),
    "file_limit": ("warning", ("Document limit reached", "Try a smaller source. Warnings list affected files."),
                    ("Limite de document atteinte", "Essayez une source plus petite. Les avertissements indiquent les fichiers concernés."),
                    ("بُلِغ حد المستند", "جرّب مصدرًا أصغر. تعرض التحذيرات الملفات المتأثرة.")),
    "result_limit": ("warning", ("Search limit reached", "Narrow the query or source to see a more complete result."),
                      ("Limite de recherche atteinte", "Réduisez la recherche pour obtenir un résultat plus complet."),
                      ("بُلِغ حد البحث", "ضيّق عبارة البحث أو نطاق المصدر للحصول على نتيجة أكمل.")),
    "cancelling": ("neutral", ("Cancelling…", "Waiting for document processing and cleanup to finish."),
                   ("Annulation…", "Le traitement et le nettoyage se terminent."),
                   ("جارٍ الإلغاء…", "في انتظار انتهاء المعالجة والتنظيف.")),
    "cancelled": ("warning", ("Cancelled", "The search did not finish. Search again for a complete result."),
                  ("Recherche annulée", "La recherche a été interrompue. Relancez-la pour un résultat complet."),
                  ("أُلغي البحث", "لم يكتمل البحث. أعد البحث للحصول على نتيجة كاملة.")),
    "partial": ("warning", ("Cancelled · {hits} partial matches", "You can inspect these matches or search again."),
                ("Recherche annulée · {hits} résultats partiels", "Consultez ces résultats ou relancez la recherche."),
                ("أُلغي البحث · عدد النتائج الجزئية: {hits}", "راجع هذه النتائج أو أعد البحث.")),
    "saved": ("success", ("Report saved", "Keep the report in a location appropriate for the information it contains."),
              ("Rapport enregistré", "Conservez le rapport dans un emplacement adapté à son contenu."),
              ("تم حفظ التقرير", "احفظ التقرير في مكان مناسب للمعلومات التي يحتويها.")),
    "export_failed": ("warning", ("Report could not be saved", "Choose a new file name in a writable folder."),
                      ("Le rapport n’a pas pu être enregistré", "Choisissez un nouveau nom dans un dossier accessible en écriture."),
                      ("تعذّر حفظ التقرير", "اختر اسم ملف جديدًا في مجلد يمكنك الكتابة فيه.")),
    "cache_active": ("success", ("Local cache enabled", "Settings shows its storage use and lets you clear it."),
                     ("Cache local activé", "Les paramètres indiquent son espace utilisé et permettent de le vider."),
                     ("تم تفعيل الذاكرة المحلية", "تعرض الإعدادات حجم التخزين وتتيح مسحه.")),
    "cache_unavailable": ("warning", ("Local cache unavailable", "Use direct search or check cache access in Settings."),
                          ("Cache local indisponible", "Utilisez la recherche directe ou vérifiez le cache dans les paramètres."),
                          ("الذاكرة المحلية غير متاحة", "استخدم البحث المباشر أو تحقق من الوصول عبر الإعدادات.")),
    "cache_cleared": ("success", ("Local cache cleared", "Caching is off. Enable it again in Settings if you want to use it."),
                      ("Cache local vidé", "Le cache est désactivé. Vous pouvez le réactiver dans les paramètres."),
                      ("تم مسح الذاكرة المحلية", "التخزين متوقف. يمكنك تفعيله مجددًا من الإعدادات.")),
    "error": ("warning", ("Search failed", "Review your source and search options, then try again."),
              ("Échec de la recherche", "Vérifiez la source et les options puis réessayez."),
              ("تعذّر البحث", "راجع المصدر وخيارات البحث ثم أعد المحاولة.")),
}


def state_text(language, state, **values):
    color, *locales = STATES[state]
    title, guidance = locales[tuple(LANGUAGES).index(language)]
    return color, title.format(**values), guidance.format(**values)


def issue_state(message):
    """Classify legacy CLI diagnostic strings without changing their export schema."""
    message = message.casefold()
    markers = (
        ("cache unavailable", "cache_unavailable"),
        ("could not save extraction to cache", "cache_unavailable"),
        ("password-protected", "password"),
        ("permission", "permission"),
        ("access is denied", "permission"),
        ("regular expression timed out", "regex_timeout"),
        ("time limit", "parser_timeout"),
        ("ocr may be required", "ocr_required"),
        ("on path", "ocr_unavailable"),
        ("ocr extra", "ocr_unavailable"),
        ("language unavailable", "ocr_language_missing"),
        ("limit", "file_limit"),
        ("error", "corrupt"),
    )
    return next((state for marker, state in markers if marker in message), "corrupt")


def completion_state(report):
    if report.cancelled:
        return "partial" if report.hits else "cancelled"
    if report.truncated:
        return "result_limit"
    if report.issues:
        return "with_warnings" if report.hits else "incomplete_empty"
    if not report.files_found:
        return "no_files"
    return "complete" if report.hits else "empty"
