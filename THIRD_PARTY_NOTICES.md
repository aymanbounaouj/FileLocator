# Third-party notices

Kezunor project source is MIT. Python packages installed separately or included in a portable bundle keep their original notices. The native build copies installed distribution licenses into the archive's notices directory.

| Component | Upstream terms |
| --- | --- |
| CPython and typing-extensions | Python Software Foundation License |
| Tcl, Tk, and tkdnd | Upstream Tcl/Tk or BSD-style terms |
| pypdf and lxml | BSD-3-Clause. lxml wheels include additional native component notices. |
| pypdfium2 and PDFium | The bindings offer Apache-2.0 or BSD-3-Clause. PDFium uses a BSD-style license. Native bundles retain the wheel's upstream PDFium and third-party notices. |
| python-docx, openpyxl, and et-xmlfile | MIT |
| packaging | Apache-2.0 OR BSD-2-Clause. Native bundles retain the upstream license files. |
| defusedxml | Python Software Foundation License |
| regex | Apache-2.0 and CNRI-Python terms |
| Pillow | MIT-CMU, with additional terms for bundled libraries |
| tkinterdnd2 | MIT wrapper. The bundled tkdnd Tcl files retain the upstream permission notices. |
| PyInstaller bootloader | GPL with PyInstaller's special exception for generated bundles |
| NSIS 3.13 Windows setup stub | zlib/libpng terms for the standard stub and zlib compression. The installer includes the upstream COPYING file. |
| Qt, PySide6 Essentials, shiboken6 | LGPLv3 for the optional Qt desktop. Source access, notices and rebuild details are in the [Qt distribution guide](docs/QT_DISTRIBUTION.md). |

Native bundles include the CPython license and the Tcl and Tk redistribution terms. The CPython 3.14.11 fallback matches the pinned release interpreter. The Tcl and Tk terms match the files in both upstream 8.6.17 and 9.0.5. [Bundled runtime notices](docs/runtime-licenses) · [CPython 3.14.11 license](https://github.com/python/cpython/blob/28de0e370c679378fe11ef1de8aecc6df1329e99/LICENSE) · [Tcl upstream terms](https://github.com/tcltk/tcl/blob/a7588d4ee47426fd2720fd76f3da38f91114b75f/license.terms) · [Tk upstream terms](https://github.com/tcltk/tk/blob/f786c008833e5594ecdb6c7c6645315acadc84e3/license.terms)

Qt Toolkit copyright (C) 2018 The Qt Company Ltd. and other contributors. Native packages include copies of the GNU GPLv3 and LGPLv3 in `notices/qt-licenses`. [Qt licensing notice](https://doc.qt.io/qt-6/lgpl.html)

Tesseract and Poppler are separately installed tools. Kezunor invokes them only when OCR is selected. Their binaries and language packs are not shipped in Kezunor artifacts.

The Kezunor icon and generated demo documents are original project assets under the project MIT license. [NSIS upstream terms](https://nsis.sourceforge.io/License)
