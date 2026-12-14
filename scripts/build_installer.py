"""Compile NSIS setup and stage the uninstaller for a separately approved signature."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PureWindowsPath
import platform
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from filelocator.identity import (
    AUTHOR, EXECUTABLE_NAME, ICON_ICO, LEGACY_EXECUTABLE_NAME, PRODUCT_DISPLAY, PRODUCT_NAME, PROJECT_URL, RELEASE_STATUS, SETUP_DESCRIPTION, TAGLINE,
    WINDOWS_VERSION, __version__, windows_version_strings,
)
from build_native import native_build_stem
from inspect_artifacts import safe_names
from verify_signing_input import digest_stream

ROOT = Path(__file__).resolve().parents[1]
UNINSTALLER = "Uninstall.exe"
EXPORTED_UNINSTALLER = "Kezunor-build-uninstaller.exe"


def escaped(value):
    return str(value).replace("$", "$$").replace('"', '$\\"')


def read_signing_receipt(receipt_path, approval_digest):
    if receipt_path.stat().st_size > 16384:
        raise ValueError("Unexpected signed input receipt size")
    raw = receipt_path.read_bytes()
    if sha256(raw).hexdigest() != approval_digest:
        raise ValueError("The signed input receipt does not match the approved digest")
    receipt = json.loads(raw)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()
    if dirty or receipt["source"] != head or receipt["version"] != __version__:
        raise ValueError("Use the clean source and version approved in the signed input receipt")
    return receipt


def verify_signed_payload(launcher, uninstaller, receipt, signtool, folder):
    prepared = folder / UNINSTALLER
    shutil.copyfile(uninstaller, prepared)
    for name, path in ((EXECUTABLE_NAME, launcher), (UNINSTALLER, prepared)):
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-File",
                        str(ROOT / "scripts/verify_signed_executable.ps1"), "-Artifact", str(path),
                        "-ExpectedSha256", receipt["executables"][name], "-ApprovedSignerSubject", receipt["publisher"],
                        "-ApprovedSignerThumbprint", receipt["thumbprint"], "-SignTool", str(signtool)],
                       check=True, timeout=90)
    return prepared


def build(portable, compiler, output, *, export_uninstaller=None, signed_uninstaller=None,
          signing_receipt=None, receipt_sha256=None, signtool=None):
    if platform.system() != "Windows" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise RuntimeError("Run the installer build on Windows x64")
    output = output.resolve()
    if output.exists():
        raise FileExistsError(output)
    signed_options = (signed_uninstaller, signing_receipt, receipt_sha256, signtool)
    if any(signed_options) and (not all(signed_options) or export_uninstaller):
        raise ValueError("Provide all four signed inputs or export an unsigned uninstaller in a separate pass")
    if export_uninstaller:
        export_uninstaller = export_uninstaller.resolve()
        if export_uninstaller == output or export_uninstaller.exists():
            raise FileExistsError(export_uninstaller)
    compiler = compiler.resolve(strict=True)
    version = subprocess.check_output([str(compiler), "/VERSION"], text=True).strip()
    if version != "v3.13":
        raise RuntimeError("The verified NSIS compiler version is 3.13")
    with TemporaryDirectory(prefix="filelocator-setup-") as temp:
        directory = Path(temp)
        payload = directory / "payload"
        with portable.open("rb") as original:
            if signed_uninstaller:
                receipt = read_signing_receipt(signing_receipt, receipt_sha256)
                if digest_stream(original) != receipt["portable_sha256"]:
                    raise ValueError("The portable archive differs from the approved signing receipt")
                original.seek(0)
            with ZipFile(original) as archive:
                names = archive.namelist()
                safe_names(names)
                if (archive.testzip() is not None or EXECUTABLE_NAME not in names
                        or (signed_uninstaller and UNINSTALLER.casefold() in {name.casefold() for name in names})):
                    raise ValueError("Invalid Windows portable payload for setup")
                archive.extractall(payload)
        launcher = payload / EXECUTABLE_NAME
        if signed_uninstaller:
            prepared = verify_signed_payload(launcher, signed_uninstaller, receipt, signtool, directory)
        shutil.copyfile(compiler.parent / "COPYING", payload / "notices" / "NSIS-COPYING")
        install = directory / "install.nsh"
        uninstall = directory / "uninstall.nsh"
        identity = directory / "version.nsh"
        identity.write_text("\n".join(
            f'VIAddVersionKey "{field}" "{escaped(value)}"'
            for field, value in windows_version_strings(f"{native_build_stem()}-setup.exe", SETUP_DESCRIPTION).items()
        ), encoding="utf-8-sig")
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
            "OUTPUT": output, "ICON": ROOT / "filelocator" / ICON_ICO, "VERSION": __version__,
            "NUMERIC_VERSION": ".".join(map(str, WINDOWS_VERSION)),
            "PRODUCT_DISPLAY": PRODUCT_DISPLAY, "RELEASE_STATUS": RELEASE_STATUS, "TAGLINE": TAGLINE,
            "AUTHOR": AUTHOR, "PROJECT_URL": PROJECT_URL, "VERSION_INFO": identity,
            "PRODUCT_NAME": PRODUCT_NAME, "EXE": EXECUTABLE_NAME, "LEGACY_EXE": LEGACY_EXECUTABLE_NAME,
            "ALIAS_SOURCE": launcher,
            "INSTALL_FILES": install, "UNINSTALL_FILES": uninstall,
        }
        if signed_uninstaller:
            settings["PREPARED_UNINSTALLER"] = prepared
        if export_uninstaller:
            # NSIS invokes cmd.exe for the fixed export hook. Use a controlled compiler temp path.
            if any(character in str(directory) for character in '%^"'):
                raise ValueError("Use a compiler temporary directory without cmd.exe expansion characters")
            settings["EXPORT_UNINSTALLER"] = EXPORTED_UNINSTALLER
        subprocess.run([str(compiler), "/NOCD", "/V2", *(f"/D{key}={value}" for key, value in settings.items()),
                        str(ROOT / "installer/Kezunor.nsi")], cwd=directory,
                       env={**os.environ, "TMP": temp, "TEMP": temp}, check=True)
        if export_uninstaller:
            with (directory / EXPORTED_UNINSTALLER).open("rb") as generated, export_uninstaller.open("xb") as export:
                shutil.copyfileobj(generated, export)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--export-uninstaller", type=Path, help="Export generated unsigned uninstaller for signing")
    parser.add_argument("--signed-uninstaller", type=Path, help="Signed uninstaller to embed in final setup")
    parser.add_argument("--signing-receipt", type=Path, help="Reviewed signing receipt for the portable and uninstaller")
    parser.add_argument("--receipt-sha256", help="Independently approved SHA-256 of the signing receipt")
    parser.add_argument("--signtool", type=Path, help="Verified Windows SDK SignTool executable")
    args = parser.parse_args()
    build(args.portable, args.compiler, args.output, export_uninstaller=args.export_uninstaller,
          signed_uninstaller=args.signed_uninstaller, signing_receipt=args.signing_receipt,
          receipt_sha256=args.receipt_sha256, signtool=args.signtool)
