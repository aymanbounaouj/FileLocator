"""Bounded streaming across the isolated document parser boundary."""
from __future__ import annotations

from base64 import b64decode, b64encode
from contextlib import closing
from dataclasses import asdict
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from .distribution import managed_updates
from .ocr import Cancelled, OCR

WORKER_FLAG = "--filelocator-parser-worker"
MEMORY_CAP = 768 * 1024**2
OUTPUT_CAP = 64 * 1024**2
PARSER_TIMEOUT = 25
OCR_TIMEOUT = 90
PDF_WALL_TIMEOUT = 90
MAX_MESSAGE = 2_000
MAX_RECORD = 12 * 1024**2
UNIT_KEYS = {"text", "label", "page", "lines", "method"}


def _stop(process, close_job):
    if close_job:
        close_job()
    elif os.name != "nt":
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except PermissionError as denied:
            # Darwin can deny a group signal while its leader is already exiting.
            try:
                process.wait(timeout=.1)
            except subprocess.TimeoutExpired as still_running:
                process.kill()
                process.wait()
                raise denied from still_running
    elif process.poll() is None:
        process.kill()
    process.wait()


def _check_wait(stopped, deadline, cancelled):
    if cancelled():
        raise Cancelled()
    if not stopped and monotonic() >= deadline:
        raise TimeoutError("Document parsing exceeded its time limit")


def _unit_is_valid(payload):
    from .engine import MAX_PDF_PAGES, MAX_UNIT

    return (type(payload) is dict and payload.keys() == UNIT_KEYS
            and isinstance(payload["text"], str) and len(payload["text"]) <= MAX_UNIT
            and isinstance(payload["label"], str) and len(payload["label"]) <= MAX_MESSAGE
            and type(payload["lines"]) is bool
            and (payload["page"] is None
                 or type(payload["page"]) is int and 1 <= payload["page"] <= MAX_PDF_PAGES)
            and isinstance(payload["method"], str)
            and payload["method"] in {"pdf-text", "ocr", "document", "spreadsheet", "text"})


def _records(stream, process, deadline, idle_timeout, cancelled, warn, on_ocr, on_page, *, pdf, protected=False):
    last_progress = monotonic()
    last_page = -1
    last_unit_page = 0
    page_units = 0
    total_pages = None
    warned = False
    complete = False
    decoded_size = 0
    record_limit = (MAX_RECORD + 4096) * 4 // 3 + 8 if protected else MAX_RECORD
    file_limit = OUTPUT_CAP * 2 if protected else OUTPUT_CAP
    while True:
        status = process.poll()
        _check_wait(status is not None, deadline, cancelled)
        if os.fstat(stream.fileno()).st_size > file_limit:
            raise ValueError("Document parser exceeded the output limit")
        offset = stream.tell()
        line = stream.readline(record_limit + 1)
        if len(line) > record_limit:
            raise ValueError("Document parser exceeded the output limit")
        if not line.endswith(b"\n"):
            if status is not None:
                if line or not complete or status:
                    raise ValueError("Document parser stopped before producing a complete result")
                return
            stream.seek(offset)
            _check_wait(False, last_progress + idle_timeout, cancelled)
            sleep(.025)
            continue
        try:
            if protected:
                from .windows_data import unprotect_bytes

                line = unprotect_bytes(b64decode(line[:-1], validate=True))
            decoded_size += len(line)
            if len(line) > MAX_RECORD or decoded_size > OUTPUT_CAP:
                raise ValueError("Document parser exceeded the output limit")
            record = json.loads(line)
        except (ValueError, OSError, UnicodeError, RecursionError) as exc:
            raise ValueError("Malformed document parser output") from exc
        if complete or type(record) is not list or len(record) != 2:
            raise ValueError("Malformed document parser output")

        kind, payload = record
        last_progress = monotonic()
        if kind == "unit" and _unit_is_valid(payload):
            page = payload["page"]
            if pdf:
                if (page is None or total_pages is None or not last_unit_page < page <= total_pages
                        or page != last_page + 1 or not payload["lines"]
                        or payload["label"] != f"Page {page}"
                        or payload["method"] not in {"pdf-text", "ocr"}):
                    raise ValueError("Malformed document parser page location")
                last_unit_page = page
                page_units += 1
            elif page is not None:
                raise ValueError("Unexpected PDF page location")
            yield payload
        elif kind in ("warning", "error") and isinstance(payload, str) and 0 < len(payload) <= MAX_MESSAGE:
            if kind == "error":
                raise ValueError(payload)
            warned = True
            warn(payload)
        elif kind == "ocr" and payload is None:
            if on_ocr is not None:
                on_ocr()
        elif kind == "page" and pdf and type(payload) is list and len(payload) == 2:
            from .engine import MAX_PDF_PAGES

            page, total = payload
            if not (type(page) is int and type(total) is int and 0 <= page <= total <= MAX_PDF_PAGES
                    and page == last_page + 1 and (total_pages is None or total == total_pages)):
                raise ValueError("Malformed document parser page progress")
            last_page, total_pages = page, total
            if on_page is not None:
                on_page(page, total)
        elif kind == "done" and payload is None:
            if pdf and not warned and (total_pages is None or last_page != total_pages or page_units != total_pages):
                raise ValueError("Document parser reported incomplete page coverage")
            complete = True
        else:
            raise ValueError("Malformed document parser output")


def iter_extract(path, options, cancelled, warn, *, timeout=None, on_ocr=None, on_page=None):
    if cancelled():
        raise Cancelled()
    idle_timeout = OCR_TIMEOUT if options.ocr else PARSER_TIMEOUT
    pdf = path.suffix.lower() == ".pdf"
    if timeout is None:
        timeout = PDF_WALL_TIMEOUT if pdf else idle_timeout
    arguments = [sys.executable, WORKER_FLAG] if getattr(sys, "frozen", False) else [
        sys.executable, "-I", "-m", "filelocator.worker",
    ]
    with TemporaryDirectory(prefix="filelocator-parser-") as folder:
        directory = Path(folder)
        result = directory / "result.jsonl"
        result.touch(exist_ok=False)
        env = dict(os.environ, TMP=folder, TEMP=folder, TMPDIR=folder)
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        process = subprocess.Popen(
            [*arguments, str(path), folder, options.ocr.language if options.ocr else ""],
            cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=flags, start_new_session=os.name != "nt",
        )
        close_job = None
        try:
            started = monotonic()
            deadline = started + timeout
            if os.name == "nt":
                from .windows_job import attach_job
                # The venv launcher can run the interpreter as a separate process.
                worker_pid = directory / "worker-pid"
                while True:
                    _check_wait(False, min(deadline, started + idle_timeout), cancelled)
                    try:
                        pid = int(worker_pid.read_text(encoding="ascii"))
                        break
                    except (FileNotFoundError, PermissionError):
                        # Windows can briefly deny reading the newly published marker.
                        if process.poll() is not None:
                            raise ValueError("Document parser stopped during startup") from None
                        sleep(.025)
                close_job = attach_job(pid, MEMORY_CAP)
            (directory / "ready").touch(exist_ok=False)
            with result.open("rb") as stream:
                yield from _records(stream, process, deadline, idle_timeout, cancelled, warn, on_ocr, on_page,
                                    pdf=pdf, protected=managed_updates())
        finally:
            _stop(process, close_job)


def extract(path, options, cancelled, *, timeout=None, on_ocr=None):
    """Return a completed extraction for callers that require the whole result."""
    warnings = []
    with closing(iter_extract(path, options, cancelled, warnings.append, timeout=timeout, on_ocr=on_ocr)) as records:
        return list(records), warnings


def _limits():
    if os.name == "nt":
        return
    import resource

    def restrict(kind, maximum):
        current, hard = resource.getrlimit(kind)
        finite = [value for value in (current, hard, maximum) if value != resource.RLIM_INFINITY]
        upper = min(finite)
        resource.setrlimit(kind, (upper, upper))

    restrict(resource.RLIMIT_CPU, OCR_TIMEOUT)
    restrict(resource.RLIMIT_FSIZE, OUTPUT_CAP)
    restrict(resource.RLIMIT_CORE, 0)
    if sys.platform.startswith("linux"):
        restrict(resource.RLIMIT_AS, MEMORY_CAP)


def _emit(stream, kind, payload):
    line = json.dumps([kind, payload], ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    # Leave enough disk budget for a terminal error if the next unit will not fit.
    ceiling = OUTPUT_CAP if kind in {"done", "error"} else OUTPUT_CAP - (MAX_MESSAGE * 6 + 32)
    if len(line) > MAX_RECORD or stream.tell() + len(line) > ceiling:
        raise ValueError("Document parser exceeded the output limit")
    if stream.write(line) != len(line):
        raise OSError("Document parser could not write a complete record")


class _ProtectedRecords:
    def __init__(self, stream):
        self.stream = stream
        self.offset = 0

    def tell(self):
        return self.offset

    def write(self, line):
        from .windows_data import protect_bytes

        encoded = b64encode(protect_bytes(line)) + b"\n"
        if self.stream.tell() + len(encoded) > OUTPUT_CAP * 2 or self.stream.write(encoded) != len(encoded):
            raise OSError("Document parser could not write a complete protected record")
        self.offset += len(line)
        return len(line)

def main(argv=None):
    path_arg, scratch_arg, language = argv if argv is not None else sys.argv[1:]
    scratch = Path(scratch_arg)
    ready = scratch / "ready"
    if os.name == "nt":
        marker = scratch / "worker-pid.tmp"
        marker.write_text(str(os.getpid()), encoding="ascii")
        marker.replace(scratch / "worker-pid")
    deadline = monotonic() + 5
    while not ready.is_file():
        if monotonic() >= deadline:
            return 2
        sleep(.025)
    _limits()
    from .engine import SearchOptions, _extracted

    with (scratch / "result.jsonl").open("ab", buffering=0) as output:
        stream = _ProtectedRecords(output) if managed_updates() else output
        ocr_announced = False

        def mark_ocr():
            nonlocal ocr_announced
            if not ocr_announced:
                _emit(stream, "ocr", None)
                ocr_announced = True

        try:
            options = SearchOptions(ocr=OCR(language) if language else None)
            for unit in _extracted(
                Path(path_arg), lambda message: _emit(stream, "warning", message[:MAX_MESSAGE]),
                options, lambda: False, mark_ocr,
                lambda count, total: _emit(stream, "page", [count, total]),
            ):
                _emit(stream, "unit", asdict(unit))
        except Exception as exc:
            _emit(stream, "error", f"{type(exc).__name__}: {exc}"[:MAX_MESSAGE])
            return 1
        _emit(stream, "done", None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
