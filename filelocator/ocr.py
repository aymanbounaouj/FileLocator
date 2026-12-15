"""Optional local OCR through separately installed executables."""
from dataclasses import dataclass
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
from threading import Event, Thread
from time import monotonic

from .distribution import managed_updates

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


def _memory_output(arguments, cancelled, *, image=None, limit=8_000_000):
    """Keep raster and recognized text off disk in packaged builds."""
    exceeded = Event()
    streams = {}

    def read(name, pipe, cap):
        with pipe:
            data = pipe.read(cap + 1)
        if len(data) > cap:
            exceeded.set()
        else:
            streams[name] = data

    def send(pipe):
        try:
            with pipe:
                pipe.write(image)
        except BrokenPipeError:
            pass

    flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    with subprocess.Popen(arguments, stdin=subprocess.PIPE if image is not None else subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=flags) as process:
        threads = [
            Thread(target=read, args=("out", process.stdout, limit)),
            Thread(target=read, args=("error", process.stderr, 65536)),
        ]
        if image is not None:
            threads.append(Thread(target=send, args=(process.stdin,)))
        for thread in threads:
            thread.start()
        deadline = monotonic() + TOOL_TIMEOUT
        try:
            while process.poll() is None and not exceeded.is_set():
                if cancelled():
                    raise Cancelled()
                if monotonic() >= deadline:
                    raise TimeoutError(f"{Path(arguments[0]).stem} exceeded the OCR time limit")
                try:
                    process.wait(timeout=.05)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            for thread in threads:
                thread.join()
        if cancelled():
            raise Cancelled()
        if exceeded.is_set() or len(streams) != 2:
            raise ValueError("OCR output exceeded the safety limit")
        if b"failed loading language" in streams["error"].lower():
            raise ValueError("OCR language unavailable")
        if process.returncode:
            raise ValueError(f"{Path(arguments[0]).stem} failed (check the document and installed OCR languages)")
        return streams["out"]


def _check_image(path):
    if path.suffix.lower() in IMAGE_TYPES:
        try:
            from PIL import Image
        except ImportError as exc:
            raise ValueError("Install Kezunor with the OCR extra") from exc
        with Image.open(path) as image:
            if image.width * image.height > 24_000_000 or getattr(image, "n_frames", 1) > 1:
                raise ValueError("OCR requires a single image of at most 24 million pixels")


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
    if managed_updates():
        raster = None
        if page is not None:
            number = str(page)
            raster = _memory_output(
                [_tool("pdftoppm"), "-f", number, "-l", number, "-scale-to", str(PDF_RASTER_LONG_EDGE),
                 "-singlefile", "-png", str(path)], cancelled, limit=24_000_000)
        else:
            _check_image(path)
        source = "stdin" if raster is not None else str(path)
        return _memory_output([engine, source, "stdout", "-l", settings.language], cancelled,
                              image=raster).decode("utf-8")
    with tempfile.TemporaryDirectory(prefix="filelocator-ocr-") as workdir:
        directory = Path(workdir)
        if page is not None:
            raster = directory / "page"
            number = str(page)
            _run([_tool("pdftoppm"), "-f", number, "-l", number, "-scale-to", str(PDF_RASTER_LONG_EDGE),
                  "-singlefile", "-png", str(path), str(raster)],
                 cancelled, directory, directory / "raster.log")
            path = raster.with_suffix(".png")
        _check_image(path)
        output = directory / "result.txt"
        _run([engine, str(path), "stdout", "-l", settings.language], cancelled, directory, output)
        if output.stat().st_size > 8_000_000:
            raise ValueError("OCR output exceeded the text limit")
        return output.read_text(encoding="utf-8")
