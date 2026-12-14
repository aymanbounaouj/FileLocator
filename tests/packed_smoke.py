"""Run the extracted native bundle against a minimal generated corpus."""
import argparse
import json
from pathlib import Path
import platform
import plistlib
from subprocess import run
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from filelocator.identity import COPYRIGHT, EXECUTABLE_NAME, MACOS_BUNDLE_ID, PRODUCT_NAME, PRODUCT_DISPLAY, RELEASE_STATUS, RELEASE_VERSION, __version__
from filelocator.launcher import SMOKE_FLAG
from pdf_fixtures import write_pdf


def generate(folder, *, ocr):
    (folder / "line.txt").write_bytes(b"portable marker\r\n")
    write_pdf(folder / "page.pdf", [["portable marker"]])
    if ocr:
        from PIL import Image, ImageDraw, ImageFont

        image = Image.new("RGB", (680, 140), "white")
        ImageDraw.Draw(image).text((30, 28), "PORTABLE MARKER", font=ImageFont.load_default(size=48), fill="black")
        image.save(folder / "z-image.png")


def generate_large_pdf(folder):
    write_pdf(folder / "large.pdf", [["portable marker"] if number == 178 else ["Synthetic control"]
                                    for number in range(1, 181)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--ocr", action="store_true", help="Require the frozen app to use local Tesseract")
    parser.add_argument("--require-qt", action="store_true", help="Require the Qt layout verification")
    parser.add_argument("--tk", action="store_true", help="Exercise the frozen Tk fallback")
    parser.add_argument("--large-pdf", action="store_true", help="Require the frozen PDFium path")
    args = parser.parse_args()
    system = platform.system()
    with TemporaryDirectory(prefix="filelocator-portable-smoke-") as folder:
        # macOS may return a test directory under /var, which is a system symlink.
        # Use the actual test-owned directory so the app's no-symlink policy still applies.
        staging = Path(folder).resolve(strict=True)
        if staging != Path(folder):
            print("Resolved a system temporary directory alias for the smoke fixture")
        unpack = staging / "package"
        unpack.mkdir()
        if system == "Windows":
            with ZipFile(args.artifact) as archive:
                assert archive.testzip() is None
                archive.extractall(unpack)
            binary, = [*unpack.glob(EXECUTABLE_NAME), *unpack.glob(f"*/{PRODUCT_NAME}/{EXECUTABLE_NAME}")]
        else:
            with tarfile.open(args.artifact) as archive:
                archive.extractall(unpack, filter="data")
            expression = f"*/{PRODUCT_NAME}.app/Contents/MacOS/{PRODUCT_NAME}" if system == "Darwin" else f"*/{PRODUCT_NAME}/{PRODUCT_NAME}"
            binary, = unpack.glob(expression)
            if system == "Darwin":
                contents = binary.parents[1]
                with (contents / "Info.plist").open("rb") as plist:
                    observed = plistlib.load(plist)
                expected = {
                    "CFBundleDisplayName": PRODUCT_DISPLAY,
                    "CFBundleIdentifier": MACOS_BUNDLE_ID,
                    "CFBundleShortVersionString": RELEASE_VERSION,
                    "CFBundleVersion": RELEASE_VERSION,
                    "NSHumanReadableCopyright": COPYRIGHT,
                    "KezunorPackageVersion": __version__,
                    "KezunorReleaseStatus": RELEASE_STATUS,
                }
                assert {key: observed.get(key) for key in expected} == expected, observed
                icon = observed["CFBundleIconFile"]
                assert icon != "icon-windowed.icns" and (contents / "Resources" / icon).is_file()
                print(f"macOS bundle metadata: {json.dumps(expected, sort_keys=True)}")
        notices, = [*unpack.glob("notices"), *unpack.glob("*/notices")]
        assert b"PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2" in (notices / "CPython-LICENSE.txt").read_bytes()
        runtime_terms = Path(__file__).resolve().parents[1] / "docs" / "runtime-licenses"
        for name in ("Tcl-license.terms", "Tk-license.terms"):
            assert (notices / name).read_bytes() == (runtime_terms / name).read_bytes(), name
        print("Bundled CPython, Tcl and Tk license notices verified")
        corpus = staging / "corpus"
        corpus.mkdir()
        generate(corpus, ocr=args.ocr)
        if args.large_pdf:
            generate_large_pdf(corpus)
        before = {path.name: path.read_bytes() for path in corpus.iterdir()}
        receipt = staging / "receipt.json"
        command = [str(binary), *(["--tk"] if args.tk else []), SMOKE_FLAG, str(corpus), str(receipt)]
        if args.ocr:
            command.append("--ocr")
        run(command, cwd=staging, check=True, timeout=55)
        result = json.loads(receipt.read_text(encoding="utf-8"))
        methods = ["ocr", "pdf-text", "text"] if args.ocr else ["pdf-text", "text"]
        if args.large_pdf:
            methods.append("pdf-text")
            assert result["pages"] == [1, 178], result
        assert result["matches"] == len(methods) and result["methods"] == sorted(methods), result
        assert result["highlighting"] and not result["warnings"] and not result["busy"], result
        if args.require_qt:
            assert result["backend"] == "qt" and result["bidi"], result
        if args.tk:
            assert result["backend"] == "tk", result
        assert before == {path.name: path.read_bytes() for path in corpus.iterdir()}
        print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
