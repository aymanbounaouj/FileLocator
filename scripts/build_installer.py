"""Compile an unsigned per-user NSIS installer from the verified Windows ZIP."""
import argparse
from pathlib import Path, PureWindowsPath
import platform
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from packaging.version import Version

from filelocator import __version__
from inspect_artifacts import safe_names

ROOT = Path(__file__).resolve().parents[1]


def escaped(value):
    return str(value).replace("$", "$$").replace('"', '$\\"')


def build(portable, compiler, output):
    if platform.system() != "Windows" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise RuntimeError("Run the installer build on Windows x64")
    output = output.resolve()
    if output.exists():
        raise FileExistsError(output)
    compiler = compiler.resolve(strict=True)
    version = subprocess.check_output([str(compiler), "/VERSION"], text=True).strip()
    if version != "v3.13":
        raise RuntimeError("The verified NSIS compiler version is 3.13")
    with TemporaryDirectory(prefix="filelocator-setup-") as temp:
        directory = Path(temp)
        payload = directory / "payload"
        with ZipFile(portable) as archive:
            safe_names(archive.namelist())
            assert archive.testzip() is None
            assert "FileLocator.exe" in archive.namelist()
            archive.extractall(payload)
        shutil.copyfile(compiler.parent / "COPYING", payload / "notices" / "NSIS-COPYING")
        install = directory / "install.nsh"
        uninstall = directory / "uninstall.nsh"
        install_lines, uninstall_lines = [], []
        for path in sorted(payload.rglob("*")):
            if not path.is_file():
                continue
            if path == payload / "Start Here.txt":
                continue
            relative = PureWindowsPath(path.relative_to(payload))
            parent = "" if relative.parent == PureWindowsPath(".") else "\\" + escaped(relative.parent)
            install_lines.extend((f'SetOutPath "$INSTDIR{parent}"', f'File "{escaped(path)}"'))
            uninstall_lines.append(f'Delete "$INSTDIR\\{escaped(relative)}"')
        for path in sorted(payload.rglob("*"), key=lambda path: (-len(path.parts), path)):
            if path.is_dir():
                uninstall_lines.append(f'RMDir "$INSTDIR\\{escaped(path.relative_to(payload))}"')
        install.write_text("\n".join(install_lines), encoding="utf-8-sig")
        uninstall.write_text("\n".join(uninstall_lines), encoding="utf-8-sig")
        settings = {
            "OUTPUT": output, "ICON": ROOT / "filelocator/icon.ico", "VERSION": __version__,
            "NUMERIC_VERSION": ".".join(map(str, (*Version(__version__).release, 0))),
            "INSTALL_FILES": install, "UNINSTALL_FILES": uninstall,
        }
        subprocess.run([str(compiler), "/V2", *(f"/D{key}={value}" for key, value in settings.items()),
                        str(ROOT / "installer/FileLocator.nsi")], check=True)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.portable, args.compiler, args.output)
