"""Copy for the desktop controls and built-in reference."""

from .identity import TAGLINE

STRINGS = {
    "tagline": (TAGLINE, "Privé. Précis. Local.", "خاص. دقيق. محلي."),
    "author_attribution": ("Designed & developed by {author}", "Conçu et développé par {author}",
                           "صمّمه وطوّره {author}"),
    "author_roles": ("Creator, developer, designer and maintainer",
                     "Créateur, développeur, concepteur et mainteneur",
                     "المؤسس والمطوّر والمصمّم والمشرف على الصيانة"),
    "release_candidate": ("Release Candidate {number}", "Version candidate {number}", "النسخة المرشحة {number}"),
    "official_release": ("Official Release", "Version officielle", "الإصدار الرسمي"),
    "build_version": ("Build {version} · {tag}", "Build {version} · {tag}", "البنية {version} · {tag}"),
    "developer_profile": ("Developer profile", "Profil du développeur", "ملف المطوّر"),
    "third_party_notices": ("Third-party notices", "Licences tierces", "تراخيص الأطراف الثالثة"),
    "about_license": ("{license} license. Third-party components retain their own licenses.",
                      "Licence {license}. Les composants tiers conservent leurs propres licences.",
                      "رخصة {license}. تحتفظ مكوّنات الأطراف الثالثة بتراخيصها."),
    "about_qt_license": (
        "Qt, PySide6 and Shiboken are used under GNU LGPLv3. Native packages include the GNU GPLv3 and LGPLv3 texts in notices/qt-licenses.",
        "Qt, PySide6 et Shiboken sont utilisés sous licence GNU LGPLv3. Les distributions natives incluent les textes GNU GPLv3 et LGPLv3 dans notices/qt-licenses.",
        "يُستخدم Qt وPySide6 وShiboken بموجب رخصة GNU LGPLv3. تتضمن الحزم الأصلية نصّي GNU GPLv3 وLGPLv3 في notices/qt-licenses.",
    ),
    "about_privacy": ("Search and optional OCR run on this device. The text cache is opt-in.",
                      "La recherche et l’OCR facultatif s’exécutent sur cet appareil. Le cache est facultatif.",
                      "يعمل البحث والتعرّف الضوئي الاختياري على هذا الجهاز. تفعيل ذاكرة التخزين المؤقت اختياري."),
    "about_unsigned": ("Windows candidate builds are unsigned. SmartScreen may show a warning.",
                       "Les versions candidates Windows ne sont pas signées. SmartScreen peut afficher un avertissement.",
                       "النسخ المرشحة لنظام Windows غير موقّعة. قد يعرض SmartScreen تحذيرًا."),
    "dashboard_subtitle": ("Search the content of local files and folders", "Recherchez dans vos fichiers et dossiers",
                           "ابحث في محتويات الملفات والمجلدات المحلية"),
    "browse": ("Browse", "Parcourir", "تصفح"),
    "clear_query": ("Clear", "Effacer", "مسح"),
    "search_modes": ("Search modes", "Modes de recherche", "أوضاع البحث"),
    "quick_filters": ("File filters", "Types de fichiers", "عوامل تصفية الملفات"),
    "document_filter": ("PDF and Word", "PDF et Word", "‏PDF وWord"),
    "image_filter": ("OCR images", "Images avec OCR", "الصور بالتعرّف الضوئي"),
    "sheet_filter": ("Spreadsheets", "Tableurs", "جداول البيانات"),
    "text_filter": ("Text and code", "Texte et code", "النصوص والشفرة"),
    "results": ("Results", "Résultats", "النتائج"),
    "preview_empty": ("No source selected", "Aucune source sélectionnée", "لم يُحدد مصدر"),
    "preview_empty_hint": ("Select a result to preview its content here.",
                           "Sélectionnez un résultat pour afficher son contenu.",
                           "حدد نتيجة لعرض محتواها هنا."),
    "filter_empty_title": ("No results match this filter", "Aucun résultat pour ce filtre", "لا نتائج توافق هذا الفلتر"),
    "reset_filter": ("Clear result filter", "Effacer le filtre", "مسح تصفية النتائج"),
    "try_keyword": ("Try a different keyword", "Essayer une autre requête", "جرّب كلمة أخرى"),
    "check_options": ("Check search options", "Vérifier les options", "تحقق من خيارات البحث"),
    "verify_source": ("Verify the source path", "Vérifier le chemin", "تحقق من مسار المصدر"),
    "filters": ("Advanced", "Avancé", "خيارات متقدمة"),
    "settings": ("Settings", "Paramètres", "الإعدادات"),
    "language": ("Language", "Langue", "اللغة"),
    "theme": ("Theme", "Thème", "المظهر"),
    "help": ("Help", "Aide", "مساعدة"),
    "about": ("About", "À propos", "حول"),
    "close": ("Close", "Fermer", "إغلاق"),
    "actions": ("Result actions", "Actions du résultat", "إجراءات النتيجة"),
    "system": ("System", "Système", "النظام"),
    "mode": ("Search mode", "Mode de recherche", "وضع البحث"),
    "document_page": ("Page {number}", "Page {number}", "صفحة {number}"),
    "document_line": ("Line {number}", "Ligne {number}", "سطر {number}"),
    "document_column": ("column {number}", "colonne {number}", "عمود {number}"),
    "document_paragraph": ("Paragraph {number}", "Paragraphe {number}", "فقرة {number}"),
    "document_table": ("Table {number}", "Tableau {number}", "جدول {number}"),
    "document_row": ("row {number}", "ligne {number}", "صف {number}"),
    "document_image": ("Image", "Image", "صورة"),
    "filter_results": ("Filter results", "Filtrer les résultats", "تصفية النتائج"),
    "filtered_out": ("No results match the filter. Clear it to see all matches.",
                     "Aucun résultat pour ce filtre. Effacez-le pour réafficher les résultats.",
                     "لا نتائج توافق التصفية. امسحها لعرض كل النتائج."),
    "open_folder": ("Open containing folder", "Ouvrir le dossier parent", "فتح المجلد الحاوي"),
    "copy_match": ("Copy matched text", "Copier le texte trouvé", "نسخ النص المطابق"),
    "copy_location": ("Copy location", "Copier l’emplacement", "نسخ الموضع"),
    "copy_path": ("Copy path", "Copier le chemin", "نسخ المسار"),
    "ocr_setup": ("OCR setup", "Configuration OCR", "إعداد التعرّف الضوئي"),
    "ocr_check": ("Check local tools", "Vérifier les outils locaux", "فحص الأدوات المحلية"),
    "ocr_checking": ("Checking local tools…", "Vérification des outils locaux…", "جارٍ فحص الأدوات المحلية…"),
    "available": ("Available", "Disponible", "متاح"),
    "unavailable": ("Missing or unsupported", "Absent ou non pris en charge", "غير مثبت أو غير مدعوم"),
    "private": ("Private session", "Session privée", "جلسة خاصة"),
    "privacy": ("Privacy", "Confidentialité", "الخصوصية"),
    "privacy_info": (
        "Search runs on this device. Queries, paths and results stay in memory by default. The optional cache "
        "stores source paths and unencrypted extracted text. A private session disables cache access. "
        "Exports and files you open in other apps are under your control.",
        "La recherche s’effectue sur cet appareil. Les requêtes, chemins et résultats restent en mémoire par défaut. "
        "Le cache facultatif conserve les chemins et le texte extrait sans chiffrement. Une session privée bloque "
        "son accès. Vous gérez les exports et les fichiers ouverts dans d’autres applications.",
        "يُجرى البحث على هذا الجهاز. تبقى العبارات والمسارات والنتائج في الذاكرة افتراضيًا. تخزن الذاكرة "
        "المحلية الاختيارية المسارات والنص المستخرج دون تشفير. تمنع الجلسة الخاصة الوصول إليها. "
        "أنت تتحكم في التقارير والملفات التي تفتحها في تطبيقات أخرى.",
    ),
    "store_memory_cache": (
        "Document search and OCR run locally. Extracted text can be reused in memory until you reset the session or close Kezunor. Private sessions skip this reuse.",
        "La recherche et l’OCR sont locaux. Le texte extrait peut être réutilisé en mémoire jusqu’à la réinitialisation ou à la fermeture de Kezunor. Les sessions privées n’utilisent pas cette mémoire.",
        "يُجرى البحث والتعرّف الضوئي محليًا. يمكن إعادة استخدام النص المستخرج في الذاكرة حتى إعادة ضبط الجلسة أو إغلاق Kezunor. لا تستخدم الجلسة الخاصة ميزة إعادة الاستخدام.",
    ),
    "store_cache_removed": (
        "The previous Store extraction cache was removed.",
        "L’ancien cache d’extraction de l’édition Store a été supprimé.",
        "أُزيلت ذاكرة التخزين المؤقت للاستخراج من إصدار المتجر السابق.",
    ),
    "store_cache_cleanup_failed": (
        "Kezunor could not remove all files from the previous Store extraction cache. They were left unopened. Close other Kezunor sessions and reopen the app to retry.",
        "Kezunor n’a pas pu supprimer tous les fichiers de l’ancien cache d’extraction Store. Les fichiers n’ont pas été ouverts. Fermez les autres sessions Kezunor, puis relancez l’application.",
        "تعذّرت إزالة بعض ملفات التخزين المؤقت للاستخراج من إصدار المتجر السابق. لم تُفتح الملفات. أغلق جلسات Kezunor الأخرى وأعد تشغيل التطبيق للمحاولة مجددًا.",
    ),
    "privacy_limits": (
        "Document parsing and OCR use temporary local files. Kezunor cleans these up after normal completion "
        "or cancellation. Clearing data is logical deletion. System backups, paging, crash recovery and other "
        "applications can retain copies.",
        "L’analyse et l’OCR utilisent des fichiers temporaires locaux, nettoyés après une fin normale ou une "
        "annulation. L’effacement est logique. Les sauvegardes, la mémoire d’échange, la récupération après incident "
        "et les autres applications peuvent garder des copies.",
        "يستخدم التحليل والتعرّف ملفات مؤقتة محلية تُنظف عند اكتمال العملية أو إلغائها. المسح حذف منطقي. "
        "قد تحتفظ النسخ الاحتياطية أو ذاكرة النظام أو تطبيقات أخرى بنسخ.",
    ),
    "privacy_size": ("Local cache · {size}", "Cache local · {size}", "الذاكرة المحلية · {size}"),
    "cache_on": ("On for this session", "Activé pour cette session", "مفعّل لهذه الجلسة"),
    "cache_off": ("Off", "Désactivé", "متوقف"),
    "cache_ocr_off": ("Off during OCR", "Inactif pendant l’OCR", "متوقف أثناء التعرّف الضوئي"),
    "reset_session": ("Reset session", "Réinitialiser la session", "إعادة ضبط الجلسة"),
    "clear_data": ("Clear local app data", "Effacer les données locales", "مسح بيانات التطبيق المحلية"),
    "export_notice": (
        "Exported files may contain private text and paths. Choose the fields you need and a new file name.",
        "Les exports peuvent contenir des chemins et du texte privés. Choisissez les champs utiles et un nouveau nom.",
        "قد تحتوي التقارير على نصوص ومسارات خاصة. اختر الحقول اللازمة واسم ملف جديدًا.",
    ),
    "redact_paths": ("Use file names only and omit diagnostics", "Garder les noms de fichier et exclure les diagnostics",
                     "استخدام أسماء الملفات فقط وحذف تفاصيل التشخيص"),
    "include_text": ("Include matched text", "Inclure le texte trouvé", "تضمين النص المطابق"),
    "include_context": ("Include surrounding text", "Inclure le contexte", "تضمين النص المحيط"),
    "continue": ("Choose report file…", "Choisir le fichier du rapport…", "اختيار ملف التقرير…"),
    "first_steps": (
        "1. Select File or Folder.\n2. Enter a phrase such as “quarterly summary”.\n"
        "3. Press Enter or select Search. The first result opens in the preview.\n"
        "Use Tab to move between controls, arrows to move through results and Escape to cancel a search.",
        "1. Sélectionnez Fichier ou Dossier.\n2. Saisissez une phrase comme « bilan trimestriel ».\n"
        "3. Appuyez sur Entrée ou sélectionnez Rechercher. Le premier résultat s’affiche.\n"
        "Utilisez Tab pour parcourir les commandes, les flèches pour les résultats et Échap pour annuler.",
        "١. اختر ملفًا أو مجلدًا.\n٢. اكتب عبارة مثل «ملخص ربع سنوي».\n٣. اضغط إدخال أو بحث لعرض أول نتيجة.\n"
        "استخدم Tab للتنقل بين عناصر التحكم والأسهم للتنقل بين النتائج وEscape للإلغاء.",
    ),
    "locations_help": (
        "PDF page numbers count from the first physical page. PDF and OCR lines refer to extracted text. "
        "Word results identify paragraphs or table cells, Excel shows the sheet and cell, and text files show line "
        "and column. The preview highlights text using source offsets. Fuzzy scores measure text similarity.",
        "Les pages PDF sont comptées depuis la première page physique. Les lignes PDF et OCR décrivent le texte "
        "extrait. Word indique le paragraphe ou la cellule, Excel la feuille et la cellule, et le texte sa ligne et "
        "sa colonne. L’aperçu surligne le texte à sa position d’origine. Le score approché mesure la ressemblance.",
        "ترقيم PDF يبدأ من الصفحة الفعلية الأولى. تشير أسطر PDF والتعرّف إلى النص المستخرج. تعرض نتائج Word "
        "الفقرة أو خلية الجدول، وExcel الورقة والخلية، والنص السطر والعمود. تبرز المعاينة الموضع النصي الأصلي. "
        "تعبر درجة البحث التقريبي عن تشابه النصوص.",
    ),
    "ocr_help": (
        "Install Tesseract 4 or later with the language data you need. Add Poppler (pdftoppm) to search scanned "
        "PDFs. Place the tools on your user PATH and restart Kezunor. Use eng, fra, ara, or a combination "
        "such as eng+ara. OCR runs on this device.",
        "Installez Tesseract 4 ou ultérieur avec les langues souhaitées. Ajoutez Poppler (pdftoppm) pour les PDF "
        "numérisés. Ajoutez les outils à votre PATH utilisateur et relancez Kezunor. Utilisez eng, fra, ara "
        "ou une combinaison comme eng+ara. L’OCR s’effectue sur cet appareil.",
        "ثبّت Tesseract 4 أو أحدث مع اللغات اللازمة. أضف Poppler ‏(pdftoppm) للبحث في مستندات PDF الممسوحة. "
        "أضف الأدوات إلى PATH الخاص بالمستخدم وأعد تشغيل Kezunor. استخدم eng أو fra أو ara أو eng+ara. "
        "يُجرى التعرّف على هذا الجهاز.",
    ),
    "troubleshoot": (
        "If a search is incomplete, open Warnings and follow the recovery guidance. For scans, check OCR setup "
        "and retry with the document’s language. If the phrase spans lines, try Flexible mode.",
        "Si la recherche est incomplète, consultez les avertissements. Pour les scans, vérifiez l’OCR et réessayez "
        "avec la langue du document. Si la phrase couvre plusieurs lignes, essayez le mode Flexible.",
        "إذا لم يكتمل البحث، راجع التحذيرات واتبع الإرشادات. للمستندات الممسوحة، افحص إعداد التعرّف وأعد "
        "المحاولة بلغة المستند. إذا امتدت العبارة على عدة أسطر، جرّب الوضع المرن.",
    ),
    "repository": ("Official repository", "Dépôt officiel", "المستودع الرسمي"),
    "downloads": ("Official downloads", "Téléchargements officiels", "التنزيلات الرسمية"),
    "report_security": ("Report a security issue", "Signaler un problème de sécurité", "الإبلاغ عن مشكلة أمنية"),
}
