"""Optional local OCR through separately installed executables."""
from dataclasses import dataclass
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
from time import monotonic

IMAGE_TYPES = frozenset({".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"})
MAX_OCR_PAGES = 30
PDF_RASTER_LONG_EDGE = 2400
TOOL_TIMEOUT = 20
LANGUAGE_CODES = ("eng", "fra", "ara")


class Cancelled(Exception):
    pass


@dataclass(frozen=True)
class OCR:
    language: str = "eng"

    def __post_init__(self):
        if sys.version_info < (3, 11):
            raise ValueError("Local OCR requires Python 3.11 or newer and Pillow 13")
        if not re.fullmatch(r"[a-zA-Z0-9_]{1,24}(?:\+[a-zA-Z0-9_]{1,24}){0,3}", self.language):
            raise ValueError("Enter up to four Tesseract language codes joined with +")


def _tool(name):
    executable = name + ".exe" if os.name == "nt" else name
    for item in os.get_exec_path():
        folder = Path(item)
        if folder.is_absolute():
            candidate = folder / executable
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
    raise ValueError(f"Local OCR needs {name} on PATH")


def _run(arguments, cancelled, workdir, output, *, diagnostic=False, limit=8_000_000):
    flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    errors = output.with_suffix(".err")
    with output.open("wb") as sink, errors.open("wb") as messages, subprocess.Popen(
        arguments, cwd=workdir, stdin=subprocess.DEVNULL, stdout=sink,
        stderr=messages, creationflags=flags,
    ) as process:
        deadline = monotonic() + (3 if diagnostic else TOOL_TIMEOUT)
        try:
            while True:
                if cancelled():
                    raise Cancelled()
                if output.stat().st_size > limit or errors.stat().st_size > min(limit, 65536):
                    raise ValueError("OCR output exceeded the safety limit")
                try:
                    code = process.wait(timeout=.10)
                    break
                except subprocess.TimeoutExpired:
                    if monotonic() >= deadline:
                        raise TimeoutError(f"{Path(arguments[0]).stem} exceeded the OCR time limit")
            if not diagnostic and Path(arguments[0]).stem == "tesseract":
                with errors.open("rb") as source:
                    if b"failed loading language" in source.read(65536).lower():
                        raise ValueError("OCR language unavailable")
            if code:
                raise ValueError(f"{Path(arguments[0]).stem} failed (check the document and installed OCR languages)")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
        if output.stat().st_size > limit or errors.stat().st_size > min(limit, 65536):
            raise ValueError("OCR output exceeded the safety limit")
    return errors


def diagnose():
    """Check explicitly requested local tools. Return only paths, versions and model codes."""
    report = {}
    with tempfile.TemporaryDirectory(prefix="filelocator-ocr-check-") as workdir:
        directory = Path(workdir)
        for name, flag, minimum in (("tesseract", "--version", 4), ("pdftoppm", "-v", 1)):
            path = None
            try:
                path = _tool(name)
                out = directory / (name + ".txt")
                err = _run([path, flag], lambda: False, directory, out, diagnostic=True, limit=65536)
                combined = out.read_text(errors="replace") + "\n" + err.read_text(errors="replace")
                version = re.search(rf"(?im)^\s*{name}\s+(?:version\s+)?v?(\d+(?:\.\d+)+)", combined)
                compatible = version is not None and (
                    int(version[1].split(".")[0]) >= minimum or name == "pdftoppm" and version[1].startswith("0.")
                )
                languages = ()
                if name == "tesseract" and compatible:
                    _run([path, "--list-langs"], lambda: False, directory, out, diagnostic=True, limit=65536)
                    languages = tuple(line.strip() for line in out.read_text(errors="replace").splitlines()
                                      if re.fullmatch(r"[a-zA-Z0-9_]{1,24}", line.strip()))
                report[name] = (path, version[1] if version else None, compatible, languages)
            except (OSError, ValueError, TimeoutError):
                report[name] = (path, None, False, ())
    return report


def read_text(path, settings, cancelled, *, page=None):
    engine = _tool("tesseract")
    with tempfile.TemporaryDirectory(prefix="filelocator-ocr-") as workdir:
        directory = Path(workdir)
        if page is not None:
            raster = directory / "page"
            number = str(page)
            _run([_tool("pdftoppm"), "-f", number, "-l", number, "-scale-to", str(PDF_RASTER_LONG_EDGE),
                  "-singlefile", "-png", str(path), str(raster)],
                 cancelled, directory, directory / "raster.log")
            path = raster.with_suffix(".png")
        if path.suffix.lower() in IMAGE_TYPES:
            try:
                from PIL import Image
            except ImportError as exc:
                raise ValueError("Install FileLocator with the OCR extra") from exc
            with Image.open(path) as image:
                if image.width * image.height > 24_000_000 or getattr(image, "n_frames", 1) > 1:
                    raise ValueError("OCR requires a single image of at most 24 million pixels")
        output = directory / "result.txt"
        _run([engine, str(path), "stdout", "-l", settings.language], cancelled, directory, output)
        if output.stat().st_size > 8_000_000:
            raise ValueError("OCR output exceeded the text limit")
        return output.read_text(encoding="utf-8")
