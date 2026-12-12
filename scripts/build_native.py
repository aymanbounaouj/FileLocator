"""Build an unsigned native desktop bundle on the current operating system."""
import argparse
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import tkinter
from zipfile import ZIP_DEFLATED, ZipFile
from packaging.version import Version

from filelocator import __version__

ROOT = Path(__file__).resolve().parents[1]
BUNDLED_DISTRIBUTIONS = (
    "pypdf", "python-docx", "openpyxl", "regex", "defusedxml", "lxml", "et-xmlfile",
    "typing-extensions", "Pillow", "tkinterdnd2",
)
QT_DISTRIBUTIONS = ("PySide6-Essentials", "shiboken6")


def included_distributions():
    try:
        distribution("PySide6-Essentials")
    except PackageNotFoundError:
        return BUNDLED_DISTRIBUTIONS
    return (*BUNDLED_DISTRIBUTIONS, *QT_DISTRIBUTIONS)


def notices(destination):
    destination.mkdir()
    for name in ("LICENSE", "README.md", "THIRD_PARTY_NOTICES.md", "SECURITY.md", "PRIVACY.md", "SUPPORT.md"):
        shutil.copyfile(ROOT / name, destination / name)
    shutil.copytree(ROOT / "docs" / "images", destination / "docs" / "images")
    for guide in sorted((ROOT / "docs").glob("*.md")):
        shutil.copyfile(guide, destination / "docs" / guide.name)
    if "PySide6-Essentials" in included_distributions():
        shutil.copytree(ROOT / "docs" / "qt-licenses", destination / "qt-licenses")
    for name in (*included_distributions(), "pyinstaller"):
        package = distribution(name)
        folder = destination / f"{name}-{package.version}"
        for entry in package.files or ():
            lower = entry.name.casefold()
            if ("license" in lower or lower in {"copying", "copyright", "notice", "license.terms"}
                    or "licenses" in entry.parts):
                source = Path(package.locate_file(entry))
                if source.is_file() and ".." not in entry.parts:
                    target = folder / entry
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
    base = Path(sys.base_prefix)
    for name in ("LICENSE.txt", "LICENSE"):
        if (base / name).is_file():
            shutil.copyfile(base / name, destination / "CPython-LICENSE.txt")
            break
    interpreter = tkinter.Tcl()
    tcl_dir = Path(interpreter.eval("info library"))
    for library in (tcl_dir, tcl_dir.with_name(f"tk{tkinter.TkVersion:.1f}")):
        terms = library / "license.terms"
        if terms.is_file():
            shutil.copyfile(terms, destination / f"{library.name}-license.terms")


def _bundled_drag_data():
    import tkinterdnd2

    system = {"Windows": "win", "Darwin": "osx", "Linux": "linux"}[platform.system()]
    machine = platform.machine().lower()
    arch = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64", "arm64": "arm64",
            "i686": "x86", "x86": "x86"}.get(machine, machine)
    base = Path(tkinterdnd2.__file__).parent / "tkdnd"
    prefix = f"{system}-{arch}"
    for item in sorted(base.glob(prefix + "*")):
        if item.is_dir():
            yield "--add-data"
            yield f"{item}:tkinterdnd2/tkdnd/{item.name}"


def windows_metadata(path):
    numeric = (*Version(__version__).release, 0)
    path.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numeric}, prodvers={numeric}, mask=0x3f,
                    flags=0x02, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('FileDescription', 'FileLocator desktop search'),
    StringStruct('FileVersion', '{__version__}'),
    StringStruct('OriginalFilename', 'FileLocator.exe'),
    StringStruct('ProductName', 'FileLocator'),
    StringStruct('ProductVersion', '{__version__}'),
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)""", encoding="utf-8")


def build(output):
    system = platform.system()
    platform_tag = {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}[system]
    machine = platform.machine().lower()
    machine = {"amd64": "x86_64", "aarch64": "arm64"}.get(machine, machine)
    base = f"FileLocator-{__version__}-{platform_tag}-{machine}"
    target = output / (base + (".zip" if system == "Windows" else ".tar.gz"))
    if target.exists():
        raise FileExistsError(f"Choose a new output directory; {target.name} already exists")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="filelocator-native-") as working:
        work = Path(working)
        command = [
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--noupx",
            "--name", "FileLocator", "--distpath", str(work / "bundle"),
            "--workpath", str(work / "work"), "--specpath", str(work),
        ]
        if system in {"Windows", "Darwin"}:
            command.append("--windowed")
        if system == "Windows":
            metadata = work / "windows-version.txt"
            windows_metadata(metadata)
            command.extend(("--icon", str(ROOT / "filelocator/icon.ico"), "--version-file", str(metadata)))
        command.extend(("--add-data", f"{ROOT / 'filelocator/icon.png'}:filelocator"))
        for name in included_distributions():
            command.extend(("--copy-metadata", name))
        command.extend(_bundled_drag_data())
        command.append(str(ROOT / "scripts" / "native_entry.py"))
        subprocess.run(command, cwd=ROOT, check=True)
        binary = work / "bundle" / ("FileLocator.app" if system == "Darwin" else "FileLocator")
        package = work / base
        if system == "Windows":
            binary.rename(package)
            shutil.copyfile(ROOT / "docs/PORTABLE_QUICK_START.txt", package / "Start Here.txt")
        else:
            package.mkdir()
            binary.rename(package / binary.name)
        notices(package / "notices")
        if system == "Windows":
            with ZipFile(target, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
                for path in sorted(package.rglob("*")):
                    if path.is_file():
                        archive.write(path, path.relative_to(package))
        else:
            # Keep the relative symlinks and executable modes produced by PyInstaller.
            with tarfile.open(target, "x:gz", dereference=False) as archive:
                archive.add(package, arcname=package.name)
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    build(parser.parse_args().out.resolve())
