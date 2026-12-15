# Kezunor 1.0.7.0 for Microsoft Store

These materials apply to Kezunor 0.4 Release Candidate 2 for x64 Windows, MSIX version 1.0.7.0. The source and build inputs are pinned to e305ed1e4685d574bcbe063b27b2f744b117e8fd. The reviewed unsigned MSIX SHA-256 is 454447607663fb5dd15bbbbb77f01ec836d71609815ba73e0361f37920aa89db. Microsoft signs the Store-delivered package separately.

## Publisher terms and your rights

The Kezunor application source is available under the MIT License. Its Qt 6.12.1, PySide6 Essentials 6.12.1 and Shiboken 6.12.1 libraries are supplied under the GNU Lesser General Public License version 3. The other bundled components retain the terms in their third-party notices.

You may modify the LGPL-covered libraries, recombine or relink Kezunor with an interface-compatible modified library, and run the resulting work. You may reverse engineer the combined work to debug those library modifications. These publisher terms govern use of Kezunor and impose no additional restrictions on those LGPL rights. The license texts and notices accompany the application under notices.

[Kezunor MIT License](https://github.com/aymanbounaouj/Kezunor/blob/e305ed1e4685d574bcbe063b27b2f744b117e8fd/LICENSE) · [Third-party notices](https://github.com/aymanbounaouj/Kezunor/blob/e305ed1e4685d574bcbe063b27b2f744b117e8fd/THIRD_PARTY_NOTICES.md) · [LGPLv3 text](https://github.com/aymanbounaouj/Kezunor/blob/e305ed1e4685d574bcbe063b27b2f744b117e8fd/docs/qt-licenses/LGPL-3.0-only.txt) · [GPLv3 text](https://github.com/aymanbounaouj/Kezunor/blob/e305ed1e4685d574bcbe063b27b2f744b117e8fd/docs/qt-licenses/GPL-3.0-only.txt) · [Store privacy policy](PRIVACY.md)

## Microsoft runtime terms

The package contains unmodified x64 Microsoft Visual C++ 2026 Distributable Code, version 14.52.37029.0. The packaged notices/STORE-RUNTIME-REDIST.json identifies the DLLs, digests and designated Visual Studio REDIST directory. Windows supplies the system UCRT. Use the Microsoft runtime components under the applicable Microsoft runtime licence and maintain their notices and protections. The LGPL permissions above govern the Qt libraries and debugging modifications to them. [Microsoft runtime terms](https://visualstudio.microsoft.com/license-terms/vs2026-ga-visualcpp-v14-redist-runtime/) · [Official REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)

## Corresponding source and application build inputs

These public downloads require no account and are available at no additional charge.

| Download | Version or SHA-256 |
| --- | --- |
| [Kezunor application source, dependency locks and packaging scripts](https://codeload.github.com/aymanbounaouj/Kezunor/zip/e305ed1e4685d574bcbe063b27b2f744b117e8fd) | Git commit e305ed1e4685d574bcbe063b27b2f744b117e8fd |
| [Qt source archive](https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz) | cedb7a6dd4aec5d1c9d03df46028a523c9a274869528a6f3041667f47d14966f |
| [PySide6 and Shiboken source archive](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz) | 0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300 |

The Qt archives include build files and module notices. Compare the archives with the official checksum sidecars before unpacking them. The packaged Qt libraries include Core, GUI, Widgets, Network and SVG, their plugins, the Python bindings and Shiboken. [Qt checksum](https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz.sha256) · [Bindings checksum](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz.sha256) · [Pinned build lock](https://github.com/aymanbounaouj/Kezunor/blob/e305ed1e4685d574bcbe063b27b2f744b117e8fd/requirements-release.lock)

## Build and run a relinked copy

The protected Store installation stays under Windows package management. Use a separate writable directory on standard x64 Windows with a normal policy that allows your locally built program to run. The writable copy has its own distribution context and uses desktop settings. Keep the installed Store application and existing documents in place.

1. Extract the Kezunor source archive above. On a standard x64 Windows development system with Python 3.14.11, open PowerShell in that source directory and create the application build environment.

   ~~~powershell
   py -3.14 -m venv .venv
   & .\.venv\Scripts\python.exe -m pip install -r requirements-release.lock
   & .\.venv\Scripts\python.exe -m pip install --no-build-isolation -c requirements-dev.lock ".[qt,ocr,drag]"
   & .\.venv\Scripts\python.exe -m pip check
   & .\.venv\Scripts\python.exe scripts/build_native.py --out dist/native
   ~~~

2. Build the modified Qt library from the matching upstream archive. Use a compatible x64 MSVC build kit and keep Qt DLLs and plugins ABI-compatible with PySide6 6.12.1. Use the upstream build procedure for version-matched PySide6 and Shiboken if editing the bindings. Install those locally built bindings in the development environment before freezing the application again. [Qt Windows build guide](https://doc.qt.io/qt-6.12/windows-building.html) · [Qt for Python source build guide](https://doc.qt.io/qtforpython-6/building_from_source/index.html)
3. Extract the resulting native ZIP to a writable folder. For a compatible Qt-only change, replace the affected DLLs or plugins under _internal/PySide6 in that folder. Keep the application's runtime alongside Kezunor.exe. Start Kezunor.exe and test a search using a document you control. Starting the writable copy leaves the installed Store package under Windows servicing.
4. A user who already has the exact original unsigned MSIX may instead use the official Windows SDK's MakeAppx unpack command to create a writable copy, then perform the same library replacement. The source build above avoids needing access to the original unsigned artifact. The project has tested a writable copy with a byte-different, interface-compatible Qt6Core.dll on Windows and verified a highlighted search. That test used an inert resource modification. [Documented writable-copy procedure](https://github.com/aymanbounaouj/Kezunor/blob/e305ed1e4685d574bcbe063b27b2f744b117e8fd/docs/QT_DISTRIBUTION.md#writable-copies-of-the-msix-application)

Use a supported Windows release that permits the writable copy under its normal policies. Keep Windows security controls active. S mode and managed configurations that restrict local code or separately installed OCR tools have not been validated. [Project support](https://aymanbounaouj.github.io/Kezunor/support/)
