import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

from filelocator import cache, engine
from filelocator.i18n import LANGUAGES
from filelocator.states import STATES, completion_state, issue_state, state_text


def test_sanitized_export_excludes_source_paths_and_unselected_content(tmp_path):
    source = tmp_path / "example.txt"
    original = "Synthetic context ＋marker trailing text".encode()
    source.write_bytes(original)
    report = engine.search(source, "marker")
    report.issues.append(engine.Issue(str(source), f"Example diagnostic for {source!s}"))
    output = tmp_path / "summary.json"
    engine.export(report, output, redact_paths=True, fields=("path", "location"))
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["hits"] == [{"path": source.name, "location": "Line 1, column 20"}]
    assert not payload["issues"]
    assert str(tmp_path) not in output.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        engine.export(report, output)
    assert source.read_bytes() == original


@pytest.mark.parametrize("value", ["＝example", "\nexample", " \u200b@sample", " \t-example"])
def test_csv_selected_text_is_inert(tmp_path, value):
    destination = tmp_path / "match.csv"
    hit = engine.Hit("fixture.txt", "Line 1", value, "", 1.0)
    engine.export(engine.Report(hits=[hit]), destination, fields=("matched",))
    with destination.open(encoding="utf-8-sig", newline="") as file:
        assert list(csv.reader(file)) == [["Matched text"], ["'" + value]]


def test_cache_storage_inspection_is_read_only(tmp_path):
    path = tmp_path / "application" / "cache.sqlite3"
    assert cache.cache_size(path) == 0
    assert not path.parent.exists()
    extraction = cache.ExtractionCache(path)
    try:
        assert cache.cache_size(path) == path.stat().st_size > 0
        if os.name == "posix":
            assert path.stat().st_mode & 0o077 == 0
    finally:
        extraction.close()
    cache.clear_cache(path)


def test_incomplete_zero_matches_and_definitive_empty_are_distinct(tmp_path):
    good = tmp_path / "text.txt"
    good.write_text("synthetic text", encoding="utf-8")
    assert completion_state(engine.search(tmp_path, "absent")) == "empty"
    damaged = tmp_path / "damaged.txt"
    damaged.write_bytes(b"\xff\xf8")
    failed = engine.search(tmp_path, "absent")
    assert completion_state(failed) == "incomplete_empty"
    assert issue_state(failed.issues[0].message) == "corrupt"
    assert completion_state(engine.search(tmp_path, "synthetic")) == "with_warnings"
    assert completion_state(engine.Report(cancelled=True)) == "cancelled"
    assert completion_state(engine.Report(truncated=True)) == "result_limit"


def test_parser_output_limit_cleans_application_scratch(tmp_path, monkeypatch):
    import tempfile
    from pypdf import PdfWriter
    from filelocator import worker

    source = tmp_path / "ordinary.pdf"
    with PdfWriter() as writer:
        writer.add_blank_page(width=100, height=100)
        writer.write(source)
    original = source.read_bytes()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(worker, "OUTPUT_CAP", 16)
    with pytest.raises(ValueError, match="output limit"):
        worker.extract(source, engine.SearchOptions(), lambda: False)
    assert list(tmp_path.iterdir()) == [source]
    assert source.read_bytes() == original


@pytest.mark.skipif(os.name == "nt", reason="POSIX process groups")
@pytest.mark.parametrize("exited", [True, False])
def test_denied_group_signal_during_parser_exit(monkeypatch, exited):
    from filelocator import worker

    signal_group = Mock(side_effect=PermissionError("group signal denied"))
    monkeypatch.setattr(worker.os, "killpg", signal_group)
    process = Mock(pid=42)
    if exited:
        worker._stop(process, None)
        process.kill.assert_not_called()
    else:
        process.wait.side_effect = [subprocess.TimeoutExpired("synthetic", .1), 0]
        with pytest.raises(PermissionError, match="group signal denied"):
            worker._stop(process, None)
        process.kill.assert_called_once_with()
    signal_group.assert_called_once_with(42, worker.signal.SIGKILL)


@pytest.mark.skipif(not hasattr(os, "O_NOFOLLOW"), reason="POSIX leaf no-follow flag")
def test_regular_open_refuses_substituted_link_or_pipe(tmp_path):
    from filelocator.file_access import open_regular

    file = tmp_path / "ordinary.txt"
    file.write_bytes(b"bounded local fixture")
    alias = tmp_path / "alias.txt"
    alias.symlink_to(file)
    pipe = tmp_path / "pipe.txt"
    os.mkfifo(pipe)
    for path in (alias, pipe):
        with pytest.raises(OSError):
            with open_regular(path):
                pytest.fail("Only regular files may be opened")


@pytest.mark.parametrize("lang", LANGUAGES)
def test_search_states_have_localized_title_and_action(lang):
    assert "pdf_progress" in STATES
    for key in STATES:
        style, text, action = state_text(lang, key, i=1, n=2, hits=3, name="synthetic.txt")
        assert style in {"neutral", "success", "warning"}
        assert text and action and "{" not in text + action
        if lang != "en":
            assert text != state_text("en", key, i=1, n=2, hits=3, name="synthetic.txt")[1]


@pytest.mark.skipif(os.name != "nt", reason="Windows network path syntax")
def test_windows_remote_source_is_rejected_before_file_discovery(monkeypatch):
    def filesystem_access(*args, **kwargs):
        pytest.fail("A remote path must be rejected before calling lstat")

    monkeypatch.setattr(Path, "lstat", filesystem_access)
    with pytest.raises(engine.SearchInputError, match="local drive"):
        engine.search(r"\\example.invalid\sample\synthetic.txt", "example")


@pytest.mark.skipif(os.name != "nt", reason="Windows Job Object limit")
def test_windows_job_caps_interpreter_memory(tmp_path):
    from filelocator.windows_job import attach_job

    code = ("import os; print(os.getpid(), flush=True); input(); "
            "exec('try:\\n payload = bytearray(64 * 1024**2)\\nexcept MemoryError:\\n print(\"capped\", flush=True)')")
    with subprocess.Popen([sys.executable, "-I", "-c", code], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, cwd=tmp_path) as child:
        close_job = None
        try:
            worker_pid = int(child.stdout.readline().strip())
            close_job = attach_job(worker_pid, 48 * 1024**2)
            output, _ = child.communicate("\n", timeout=15)
            assert child.returncode == 0 and output.strip() == "capped"
        finally:
            if close_job:
                close_job()
            if child.poll() is None:
                child.kill()
