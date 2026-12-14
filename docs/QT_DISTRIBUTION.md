# Qt in the Kezunor desktop candidate

Kezunor's application source remains MIT. The Qt option uses the open-source Qt 6.12.1, PySide6 Essentials 6.12.1 and shiboken6 6.12.1 under LGPLv3. Qt libraries and the Python extension modules are shared libraries in the extracted native package. This distribution permits modification, replacement and reverse engineering for debugging modifications to the LGPL components.

The license texts are in this directory under `qt-licenses` in the source distribution and under `notices/qt-licenses` in native packages. The supported PySide6 Essentials and shiboken6 wheels declare the LGPL option on all three platforms. Kezunor bundles the GPLv3 and LGPLv3 texts on each platform and preserves any notice files supplied by the wheels. The upstream Qt source packages also include their module-level third-party notices. [Qt licensing terms](https://doc.qt.io/qt-6/lgpl.html) · [Qt for Python license notices](https://doc.qt.io/qtforpython-6/licenses.html)

## Corresponding source and rebuilding

- Qt 6.12.1 source, build files and original library notices are available from Qt's public archive. [Qt 6.12.1 source archive](https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz)
- PySide6 and shiboken6 come from the same source package. [Qt for Python 6.12.1 source archive](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz) · [Pinned source tree](https://github.com/pyside/pyside-setup/tree/64a6b68ee0c82fe10e73235113f6362593c33a9a)
- Kezunor source and build scripts are available from the Git commit recorded in the artifact SBOM. Install the pinned build requirements and the source package with the `qt`, `ocr`, and `drag` extras. Build with `python scripts/build_native.py --out dist/native`. The source archive includes the same build entry points.

To use a modified library, extract the portable package to a writable directory and replace the corresponding shared libraries and plugins with interface-compatible versions from the same Qt build. Keep the Qt library, plugin and Python-extension versions compatible. For changes to the binding's Python code or a different Qt library layout, install the rebuilt PySide6 and shiboken6 packages in the build environment and rebuild the onedir package from the Kezunor source. On macOS an owner-modified bundle may need to be re-signed on the local machine. [Build Qt for Python from source](https://doc.qt.io/qtforpython-6/building_from_source/index.html)

## Writable copies of the MSIX application

The Windows package manager protects the installed MSIX directory and its signature. A separate writable copy of the application can be used to rebuild, replace and debug LGPL libraries on a standard Windows desktop:

1. Download the exact reviewed MSIX and verify its SHA-256 and source attestation. Keep the original package intact.
2. Run the official Windows SDK MakeAppx command to unpack the MSIX into a new directory under your control. For example, use MakeAppx unpack /p Kezunor-0.4.0rc2-windows-x86_64.msix /d Kezunor-review-copy.
3. Use the corresponding source linked above to build interface-compatible libraries. Replace the applicable Qt DLLs or plugins in the writable copy under _internal/PySide6. Rebuild PySide6 or shiboken6 from its corresponding source for changes to the binding. Keep application, module, runtime and plugin versions compatible.
4. Run Kezunor.exe in the writable copy. This is a desktop launch outside Store servicing and the Store data namespace. Leave the installed Store copy, signing controls and existing application data unchanged.

The MIT application terms and shipped LGPL terms allow modification, replacement and reverse engineering for debugging modifications to the LGPL libraries. The Store listing should supply explicit licensing terms and the corresponding source and installation information before submission. A working writable copy on standard Windows does not settle the rights available to users of a locked-down Windows configuration or establish Store agreement compatibility. [Microsoft package-integrity guidance](https://learn.microsoft.com/en-us/windows/msix/package/signing-package-overview) · [Qt LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations)

## Linux native prerequisites

The Linux native package is built and tested on GitHub's Ubuntu x64 runner. Qt's X11 plugin requires the host graphics and XCB support libraries. On Ubuntu, install `libegl1 libgl1 libxcb-cursor0 libxcb-shape0 libxcb-keysyms1 libxcb-icccm4 libxkbcommon-x11-0` if the desktop system lacks them. [Qt for Linux X11 requirements](https://doc.qt.io/qt-6/linux-requirements.html)

The Ubuntu bundle carries the distribution copyright notices and corresponding source locations for the system libraries collected by the freezer in `notices/linux-system-libraries`.
