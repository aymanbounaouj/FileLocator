# Local OCR setup

OCR searches images and scans on your computer. Open **Help → OCR setup** to see the available tools, versions, executable locations, and English, French and Arabic recognition data. Tesseract handles images. Scanned PDFs also require Poppler’s `pdftoppm`.

1. Install Tesseract and the language models you need from a trusted system package source. Consult the [Tesseract installation guide](https://tesseract-ocr.github.io/tessdoc/Installation.html).
2. For PDFs, install Poppler from a trusted system package source. See the [Poppler project](https://poppler.freedesktop.org/).
3. Ensure both executables are on your user PATH and reopen FileLocator. Recheck **OCR setup**.
4. In **Advanced**, enable **Local OCR** and select `eng`, `fra`, `ara`, or a combination such as `eng+ara`.

For a first check, select a single readable scanned PDF, enable Local OCR in **Advanced**, and search for a distinctive phrase printed on the page. Review **Warnings** if FileLocator reports incomplete coverage.

If a language is missing, install the corresponding data for your Tesseract release. The tools accept local files. Output depends on image quality and can be incomplete. FileLocator limits pages, image dimensions, output and runtime. Python source installations require Python 3.11 or later with the OCR extra. The Windows bundle includes Pillow and uses your locally installed OCR executables and models.
