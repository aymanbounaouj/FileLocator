"""Build an unsigned native desktop bundle on the current operating system."""
import argparse
from ast import literal_eval
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import tkinter
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZipFile
from filelocator.identity import (
    AUTHOR, COPYRIGHT, EXECUTABLE_NAME, FILE_DESCRIPTION, ICON_ICO, ICON_PNG, MACOS_BUNDLE_ID, PRODUCT_DISPLAY, PRODUCT_NAME, PROJECT_URL,
    RELEASE_ARTIFACT_PREFIX, RELEASE_CANDIDATE, RELEASE_STATUS, RELEASE_VERSION, TAGLINE, WINDOWS_VERSION, __version__,
    windows_version_strings,
)

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_LICENSES = ROOT / "docs" / "runtime-licenses"
BUNDLED_DISTRIBUTIONS = (
    "pypdf", "pypdfium2", "python-docx", "openpyxl", "regex", "defusedxml", "lxml", "et-xmlfile",
    "typing-extensions", "Pillow", "tkinterdnd2", "packaging",
)
QT_DISTRIBUTIONS = ("PySide6-Essentials", "shiboken6")


def included_distributions():
    try:
        distribution("PySide6-Essentials")
    except PackageNotFoundError:
        return BUNDLED_DISTRIBUTIONS
    return (*BUNDLED_DISTRIBUTIONS, *QT_DISTRIBUTIONS)


def copy_runtime_notices(destination):
    base = Path(sys.base_prefix)
    version = platform.python_version()
    candidates = (base / "LICENSE.txt", base / "LICENSE", RUNTIME_LICENSES / f"CPython-{version}.txt")
    for license_file in candidates:
        if license_file.is_file():
            contents = license_file.read_bytes()
            if b"PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2" in contents:
                (destination / "CPython-LICENSE.txt").write_bytes(contents)
                break
    else:
        raise FileNotFoundError(f"Missing CPython {version} license for the bundled runtime")

    for name in ("Tcl-license.terms", "Tk-license.terms"):
        shutil.copyfile(RUNTIME_LICENSES / name, destination / name)


def notices(destination):
    destination.mkdir()
    for name in ("LICENSE", "README.md", "THIRD_PARTY_NOTICES.md", "SECURITY.md", "PRIVACY.md", "SUPPORT.md"):
        shutil.copyfile(ROOT / name, destination / name)
    shutil.copytree(ROOT / "docs" / "images", destination / "docs" / "images")
    for guide in sorted((ROOT / "docs").glob("*.md")):
        shutil.copyfile(guide, destination / "docs" / guide.name)
    distributions = included_distributions()
    qt_terms = destination / "qt-licenses"
    if "PySide6-Essentials" in distributions:
        shutil.copytree(ROOT / "docs" / "qt-licenses", qt_terms)
        for name in ("LGPL-3.0-only.txt", "GPL-3.0-only.txt"):
            if not (qt_terms / name).is_file():
                raise ValueError(f"Required Qt license text is missing: {name}")
    for name in (*distributions, "pyinstaller"):
        package = distribution(name)
        folder = destination / f"{name}-{package.version}"
        for entry in package.files or ():
            parts = tuple(part.casefold() for part in entry.parts)
            if entry.is_absolute() or ".." in parts or not parts[0].endswith((".dist-info", ".egg-info")):
                continue
            if not (parts[1:-1] and parts[1] in {"licenses", "licences"}
                    or parts[-1].startswith(("license", "licence", "copying", "copyright", "notice"))):
                continue
            source = Path(package.locate_file(entry))
            if source.is_file():
                target = folder / entry
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        if name in QT_DISTRIBUTIONS:
            # Some official wheels declare the license without duplicating its text in dist-info.
            expression = package.metadata.get("License-Expression", "")
            if "LGPL-3.0-only" not in expression.split(" OR "):
                raise ValueError(f"{name} does not declare the expected LGPL option")
        elif not folder.is_dir():
            raise ValueError(f"No upstream license files were found for {name}")
    copy_runtime_notices(destination)
    interpreter = tkinter.Tcl()
    tcl_dir = Path(interpreter.eval("info library"))
    for library in (tcl_dir, tcl_dir.with_name(f"tk{tkinter.TkVersion:.1f}")):
        terms = library / "license.terms"
        if terms.is_file():
            shutil.copyfile(terms, destination / f"{library.name}-license.terms")


def linux_library_notices(destination, collector_manifest):
    """Preserve distro notices for system binaries collected into the bundle."""
    dpkg = shutil.which("dpkg-query")
    if not dpkg:
        return
    entries = literal_eval(collector_manifest.read_text(encoding="utf-8"))[0]
    system = {Path(source).resolve() for _, source, kind in entries
              if kind == "BINARY" and source and source.startswith(("/usr/lib/", "/lib/"))}
    if not system:
        return
    # dpkg may record the pre-usrmerge spelling even if the loader uses /usr/lib.
    paths = {str(path) for path in system} | {str(path).removeprefix("/usr") for path in system}
    owners = subprocess.run([dpkg, "--search", *sorted(paths)], capture_output=True, text=True).stdout
    by_path = {}
    for row in owners.splitlines():
        owner, _, filename = row.partition(": ")
        if filename.startswith("/"):
            by_path[Path(filename).resolve()] = owner.split(":", 1)[0]
    missing = system - by_path.keys()
    if missing:
        raise ValueError("Missing package ownership for Linux library: " + ", ".join(sorted(p.name for p in missing)))
    packages = sorted(set(by_path.values()))
    folder = destination / "linux-system-libraries"
    folder.mkdir()
    details = subprocess.check_output([
        dpkg, "--show", "--showformat=${Package}\t${Version}\t${source:Package}\t${source:Version}\n", *packages,
    ], text=True)
    inventory = []
    for line in details.splitlines():
        package, version, source, source_version = line.split("\t")
        notice = Path("/usr/share/doc") / package / "copyright"
        shutil.copyfile(notice, folder / f"{package}.txt")
        source_url = f"https://launchpad.net/ubuntu/+source/{quote(source)}/{quote(source_version)}"
        inventory.append(f"{package}\t{version}\t{source_url}")
    (folder / "packages.tsv").write_text("package\tversion\tcorresponding source\n" + "\n".join(inventory) + "\n",
                                         encoding="utf-8")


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
    strings = ",\n    ".join(
        f"StringStruct({field!r}, {value!r})"
        for field, value in windows_version_strings(EXECUTABLE_NAME, FILE_DESCRIPTION).items()
    )
    path.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={WINDOWS_VERSION}, prodvers={WINDOWS_VERSION}, mask=0x3f,
                    flags={0x02 if RELEASE_CANDIDATE else 0}, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    {strings},
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)""", encoding="utf-8")


def native_build_stem():
    system = platform.system()
    platform_tag = {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}[system]
    machine = platform.machine().lower()
    machine = {"amd64": "x86_64", "aarch64": "arm64"}.get(machine, machine)
    return f"{RELEASE_ARTIFACT_PREFIX}-{__version__}-{platform_tag}-{machine}"


def macos_spec(options, work):
    subprocess.run(
        [sys.executable, "-m", "PyInstaller.utils.cliutils.makespec", *options], cwd=ROOT, check=True,
    )
    spec = work / f"{PRODUCT_NAME}.spec"
    prefix, bundle, fields = spec.read_text(encoding="utf-8").rpartition("\napp = BUNDLE(\n")
    if not bundle or not fields.endswith("\n)\n"):
        raise ValueError("Expected a final macOS BUNDLE call in the generated PyInstaller spec")
    plist = {
        "CFBundleDisplayName": PRODUCT_DISPLAY,
        "CFBundleShortVersionString": RELEASE_VERSION,
        "CFBundleVersion": RELEASE_VERSION,
        "NSHumanReadableCopyright": COPYRIGHT,
        "KezunorPackageVersion": __version__,
        "KezunorReleaseStatus": RELEASE_STATUS,
    }
    spec.write_text(f"{prefix}{bundle}{fields[:-2]}    info_plist={plist!r},\n)\n", encoding="utf-8")
    return spec


def windows_manifest(target):
    from PyInstaller.utils.win32.winmanifest import create_application_manifest

    manifest = create_application_manifest()
    settings = b"<windowsSettings>"
    if manifest.count(settings) != 1:
        raise RuntimeError("Unexpected Windows app manifest layout")
    dpi = b'<dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness>'
    target.write_bytes(manifest.replace(settings, settings + dpi))


def build(output):
    system = platform.system()
    base = native_build_stem()
    target = output / (base + (".zip" if system == "Windows" else ".tar.gz"))
    if target.exists():
        raise FileExistsError(f"Choose a new output directory; {target.name} already exists")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="filelocator-native-") as working:
        work = Path(working)
        command = [sys.executable, "-m", "PyInstaller", "--noconfirm",
                   "--distpath", str(work / "bundle"), "--workpath", str(work / "work")]
        options = ["--onedir", "--noupx", "--name", PRODUCT_NAME, "--specpath", str(work)]
        if system in {"Windows", "Darwin"}:
            options.append("--windowed")
        if system == "Linux":
            options.extend(("--exclude-module", "readline"))
        if system == "Windows":
            metadata = work / "windows-version.txt"
            windows_metadata(metadata)
            manifest = work / "windows-app.manifest"
            windows_manifest(manifest)
            options.extend(("--icon", str(ROOT / "filelocator" / ICON_ICO), "--version-file", str(metadata),
                            "--manifest", str(manifest)))
        options.extend(("--add-data", f"{ROOT / 'filelocator' / ICON_PNG}:filelocator",
                        "--collect-binaries", "pypdfium2_raw",
                        "--collect-data", "pypdfium2_raw", "--collect-data", "pypdfium2"))
        for name in included_distributions():
            options.extend(("--copy-metadata", name))
        options.extend(_bundled_drag_data())
        if system == "Darwin":
            options.extend(("--icon", str(ROOT / "filelocator" / ICON_PNG), "--osx-bundle-identifier", MACOS_BUNDLE_ID))
        options.append(str(ROOT / "scripts" / "native_entry.py"))
        if system == "Darwin":
            options = [str(macos_spec(options, work))]
        command.extend(options)
        subprocess.run(command, cwd=ROOT, check=True)
        binary = work / "bundle" / (f"{PRODUCT_NAME}.app" if system == "Darwin" else PRODUCT_NAME)
        package = work / base
        if system == "Windows":
            binary.rename(package)
            instructions = (ROOT / "docs/PORTABLE_QUICK_START.txt").read_text(encoding="utf-8")
            (package / "Start Here.txt").write_text(
                f"{PRODUCT_DISPLAY}\n{RELEASE_STATUS}\n\n{TAGLINE}\nDesigned & developed by {AUTHOR}\n\n"
                f"{instructions.rstrip()}\n\n{PROJECT_URL}/releases\n", encoding="utf-8",
            )
        else:
            package.mkdir()
            binary.rename(package / binary.name)
        notices(package / "notices")
        if system == "Linux":
            linux_library_notices(package / "notices", work / "work" / PRODUCT_NAME / "COLLECT-00.toc")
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
