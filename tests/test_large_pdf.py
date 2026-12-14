"""Large local PDFs and fault recovery using synthetic source documents."""
from pathlib import Path
import sys
import tempfile

import pytest

from filelocator import engine, worker
from filelocator.cache import ExtractionCache, fingerprint
from filelocator.states import completion_state, issue_state
from pdf_fixtures import write_pdf

QUERY = "061427"


@pytest.mark.parametrize("pages", [10, 100, 733, 1000])
def test_exact_identifier_search_covers_physical_pages(tmp_path, pages):
    path = tmp_path / "جدول التجربة.pdf"
    marked_pages = {1, min(178, pages), pages}
    write_pdf(path, [["Sample register", f"300{QUERY} LINE"] if number in marked_pages
                     else ["Sample register", "0614", "27"]
                     for number in range(1, pages + 1)])
    original = path.read_bytes()
    coverage = []
    confirmed = []
    report = engine.search(path, QUERY, "exact", page_progress=lambda n, total, _: coverage.append((n, total)),
                           first_match=confirmed.append)
    assert not report.issues and not report.cancelled
    assert {hit.page for hit in report.hits} == marked_pages
    assert len(report.hits) == len(marked_pages)
    assert confirmed == report.hits[:1]
    assert coverage == [(count, pages) for count in range(pages + 1)]
    for hit in report.hits:
        assert hit.location.startswith(f"Page {hit.page}, Line ")
        assert hit.method == "pdf-text"
        assert hit.preview[hit.start - hit.preview_start:hit.end - hit.preview_start] == QUERY
    assert path.read_bytes() == original


def test_large_pdf_complete_negative_and_cache(tmp_path):
    path = tmp_path / "registry.pdf"
    write_pdf(path, [["Separate cells", "0614", "27"] for _ in range(110)])
    options = engine.SearchOptions(cache_path=tmp_path / "cache.db")
    cold = engine.search(path, QUERY, "exact", options=options)
    assert completion_state(cold) == "empty"
    assert not cold.issues and cold.cache_misses == 1
    warm = engine.search(path, QUERY, "exact", options=options)
    assert completion_state(warm) == "empty"
    assert not warm.issues and warm.cache_hits == 1


@pytest.mark.skipif(sys.platform != "win32", reason="Windows parser job handshake")
def test_windows_parser_waits_for_pid_marker_after_transient_denial(tmp_path, monkeypatch):
    path = tmp_path / "synthetic.pdf"
    write_pdf(path, [[f"Synthetic data {QUERY}"]])
    original = path.read_bytes()
    read_text = Path.read_text
    denied = False

    def read_marker(marker, *args, **kwargs):
        nonlocal denied
        if marker.name == "worker-pid" and not denied and marker.is_file():
            denied = True
            raise PermissionError(13, "Permission denied", str(marker))
        return read_text(marker, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_marker)
    report = engine.search(path, QUERY, "exact")
    assert denied
    assert not report.issues
    assert [(hit.page, hit.matched) for hit in report.hits] == [(1, QUERY)]
    assert path.read_bytes() == original


_WORKER_PROGRAM = """\
import json
import os
from pathlib import Path
import sys
from time import sleep

scenario = sys.argv[1]
area = Path.cwd()
if os.name == "nt":
    marker = area / "worker-pid.tmp"
    marker.write_text(str(os.getpid()), encoding="ascii")
    marker.replace(area / "worker-pid")
while not (area / "ready").exists():
    sleep(.01)
with (area / "result.jsonl").open("ab", buffering=0) as out:
    def send(kind, value):
        out.write(json.dumps([kind, value]).encode() + b"\\n")
    send("page", [0, 2])
    send("unit", {"text": "SYNTHETIC 061427", "label": "Page 1", "page": 1,
                  "lines": True, "method": "pdf-text"})
    while not (area / "test-confirmed").exists():
        sleep(.01)
    if scenario in {"idle", "hard", "cancel"}:
        sleep(10)
    elif scenario == "crash":
        sys.exit(7)
    elif scenario == "interrupted":
        out.write(b'["page", [1')
    elif scenario == "malformed":
        send("page", [9, 2])
    elif scenario == "out_of_bounds":
        send("page", [1, 2])
        send("page", [2, 2])
        send("unit", {"text": "061427", "label": "Page 3", "page": 3,
                      "lines": True, "method": "pdf-text"})
    elif scenario == "skipped_without_warning":
        send("page", [1, 2])
        send("page", [2, 2])
        send("done", None)
    elif scenario == "missing":
        send("done", None)
    elif scenario == "exit_after_done":
        send("warning", "Page 2: synthetic warning")
        send("done", None)
        sys.exit(7)
    elif scenario == "output":
        out.write(b"x" * 8192)
    elif scenario == "memory":
        send("error", "MemoryError: synthetic worker limit")
"""


@pytest.mark.parametrize(
    ("scenario", "message"),
    [
        ("idle", "time limit"), ("hard", "time limit"), ("crash", "complete result"),
        ("interrupted", "complete result"), ("malformed", "page progress"),
        ("out_of_bounds", "page location"),
        ("missing", "page coverage"), ("skipped_without_warning", "page coverage"),
        ("exit_after_done", "complete result"),
        ("output", "output limit"), ("memory", "MemoryError"), ("cancel", None),
    ],
)
def test_confirmed_matches_survive_failure_and_cancel(tmp_path, monkeypatch, scenario, message):
    path = tmp_path / "synthetic.pdf"
    write_pdf(path, [["Synthetic data"]])
    original = path.read_bytes()
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    if scenario == "output":
        monkeypatch.setattr(worker, "OUTPUT_CAP", 512)
    if scenario == "idle":
        monkeypatch.setattr(worker, "PARSER_TIMEOUT", 1)
    if scenario == "hard":
        monkeypatch.setattr(worker, "PDF_WALL_TIMEOUT", 1)
    popen = worker.subprocess.Popen

    def launch(_arguments, **kwargs):
        return popen([sys.executable, "-I", "-c", _WORKER_PROGRAM, scenario], **kwargs)

    monkeypatch.setattr(worker.subprocess, "Popen", launch)
    cancelled = False

    def confirm(_hit):
        nonlocal cancelled
        area, = scratch.glob("filelocator-parser-*")
        (area / "test-confirmed").touch()
        cancelled = scenario == "cancel"

    options = engine.SearchOptions(cache_path=tmp_path / "cache.db")
    report = engine.search(path, QUERY, "exact", options=options, cancelled=lambda: cancelled, first_match=confirm)
    assert len(report.hits) == 1, (scenario, report.files_attempted, [issue.message for issue in report.issues])
    hit, = report.hits
    assert (hit.page, hit.start, hit.end, hit.matched) == (1, 10, 16, QUERY)
    if scenario == "cancel":
        assert completion_state(report) == "partial"
        assert not report.issues
    else:
        assert completion_state(report) == "with_warnings"
        assert any(message in entry.message for entry in report.issues)
        if scenario in ("idle", "hard"):
            assert issue_state(report.issues[-1].message) == "parser_timeout"
    cache = ExtractionCache(options.cache_path)
    try:
        assert cache.get(path, engine._extraction_signature(),
                         fingerprint(path, lambda: False, engine.MAX_FILE)) is None
    finally:
        cache.close()
    assert list(scratch.iterdir()) == []
    assert path.read_bytes() == original
