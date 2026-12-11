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


def _run(arguments, cancelled, workdir, output):
    flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    with output.open("wb") as sink, subprocess.Popen(
        arguments, cwd=workdir, stdin=subprocess.DEVNULL, stdout=sink,
        stderr=subprocess.DEVNULL, creationflags=flags,
    ) as process:
        deadline = monotonic() + TOOL_TIMEOUT
        try:
            while True:
                if cancelled():
                    raise Cancelled()
                try:
                    code = process.wait(timeout=.10)
                    break
                except subprocess.TimeoutExpired:
                    if monotonic() >= deadline:
                        raise TimeoutError(f"{Path(arguments[0]).stem} exceeded the OCR time limit")
            if code:
                raise ValueError(f"{Path(arguments[0]).stem} failed (check the document and installed OCR languages)")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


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
