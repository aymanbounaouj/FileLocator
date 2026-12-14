"""Verify the contents and recorded notices of the Tk Store review build."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from urllib.parse import unquote
from zipfile import ZipFile

from build_msix import verify_msix

RUNTIME_NOTICES = (
    "notices/LICENSE", "notices/THIRD_PARTY_NOTICES.md", "notices/CPython-LICENSE.txt",
    "notices/Tcl-license.terms", "notices/Tk-license.terms",
)
DISTRIBUTIONS = ("pypdf", "pypdfium2", "python-docx", "openpyxl", "regex", "defusedxml", "lxml",
                 "et-xmlfile", "typing-extensions", "pillow", "tkinterdnd2", "packaging", "pyinstaller")


def inspect(package):
    entries = verify_msix(package)
    with ZipFile(package) as archive:
        names = {unquote(name): name for name in archive.namelist()}
        for name in names:
            path = PurePosixPath(name.casefold())
            if (any(part.startswith(("pyside", "shiboken")) for part in path.parts)
                    or path.name.startswith("qt6") or path.name in {"tesseract.exe", "pdftoppm.exe"}):
                raise ValueError(f"Unexpected Qt or OCR test-tool member: {name}")
        if not set(RUNTIME_NOTICES).issubset(names):
            raise ValueError("Missing bundled runtime license")
        notice_folders = {
            group: sorted(name for name in names if name.casefold().startswith(f"notices/{group}-"))
            for group in DISTRIBUTIONS
        }
        if not all(notice_folders.values()):
            raise ValueError("Missing third-party license folder")
        binaries = {}
        for name, entry in names.items():
            if PurePosixPath(name).suffix.lower() in {".exe", ".dll", ".pyd"}:
                binaries[name] = sha256(archive.read(entry)).hexdigest()
    with package.open("rb") as stream:
        digest = sha256()
        for block in iter(lambda: stream.read(1024**2), b""):
            digest.update(block)
    return {
        "package_sha256": digest.hexdigest(), "verified_payload_entries": entries,
        "qt_members": 0, "bundled_external_ocr_executables": 0, "runtime_notices": list(RUNTIME_NOTICES),
        "third_party_notice_inventory": notice_folders, "binary_sha256": binaries,
        "license_scope": "Verified supplied notices. Redistribution terms for native vendor runtime files remain separate.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = inspect(args.package)
    args.receipt.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {report['verified_payload_entries']} package payload entries and their notice inventory")
