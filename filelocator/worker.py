"""Process boundary for complex document parsing and optional OCR."""
from __future__ import annotations

from dataclasses import asdict
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from .ocr import Cancelled, OCR

WORKER_FLAG = "--filelocator-parser-worker"
MEMORY_CAP = 768 * 1024**2
OUTPUT_CAP = 64 * 1024**2
PARSER_TIMEOUT = 25
OCR_TIMEOUT = 90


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


def extract(path, options, cancelled, *, timeout=None, on_ocr=None):
    if cancelled():
        raise Cancelled()
    if timeout is None:
        timeout = OCR_TIMEOUT if options.ocr else PARSER_TIMEOUT
    arguments = [sys.executable, WORKER_FLAG] if getattr(sys, "frozen", False) else [
        sys.executable, "-I", "-m", "filelocator.worker",
    ]
    with TemporaryDirectory(prefix="filelocator-parser-") as folder:
        directory = Path(folder)
        result = directory / "result.json"
        ocr_started = directory / "ocr-started"
        env = dict(os.environ, TMP=folder, TEMP=folder, TMPDIR=folder)
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        process = subprocess.Popen(
            [*arguments, str(path), folder, options.ocr.language if options.ocr else ""],
            cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=flags, start_new_session=os.name != "nt",
        )
        close_job = None
        try:
            deadline = monotonic() + timeout
            if os.name == "nt":
                from .windows_job import attach_job
                # The venv launcher can run the interpreter as a separate process.
                worker_pid = directory / "worker-pid"
                while not worker_pid.is_file():
                    if cancelled():
                        raise Cancelled()
                    if monotonic() >= deadline:
                        raise TimeoutError("Document parsing exceeded its time limit")
                    if process.poll() is not None:
                        raise ValueError("Document parser stopped during startup")
                    sleep(.025)
                close_job = attach_job(int(worker_pid.read_text(encoding="ascii")), MEMORY_CAP)
            (directory / "ready").touch(exist_ok=False)
            while process.poll() is None:
                if cancelled():
                    raise Cancelled()
                if monotonic() >= deadline:
                    raise TimeoutError("Document parsing exceeded its time limit")
                if result.exists() and result.stat().st_size > OUTPUT_CAP:
                    raise ValueError("Document parser exceeded the output limit")
                if on_ocr is not None and ocr_started.is_file():
                    on_ocr()
                    on_ocr = None
                sleep(.025)
            if cancelled():
                raise Cancelled()
            if on_ocr is not None and ocr_started.is_file():
                on_ocr()
            if process.returncode or not result.exists():
                raise ValueError("Document parser stopped before producing a result")
            with result.open("rb") as content:
                encoded = content.read(OUTPUT_CAP + 1)
            if len(encoded) > OUTPUT_CAP:
                raise ValueError("Document parser exceeded the output limit")
            output = json.loads(encoded)
            if output.get("error"):
                raise ValueError(output["error"])
            return output["units"], output["warnings"]
        finally:
            _stop(process, close_job)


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

    output = {"units": [], "warnings": []}
    try:
        options = SearchOptions(ocr=OCR(language) if language else None)

        def mark_ocr():
            (scratch / "ocr-started").touch()

        output["units"] = [
            asdict(unit) for unit in _extracted(Path(path_arg), output["warnings"].append, options, lambda: False, mark_ocr)
        ]
    except Exception as exc:
        output["error"] = f"{type(exc).__name__}: {exc}"
    with (scratch / "result.json").open("x", encoding="utf-8") as result:
        json.dump(output, result, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
