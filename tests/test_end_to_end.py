import json
import os
from pathlib import Path
import subprocess
import sys


def test_cli_original_offsets_and_export_integrity(tmp_path):
    source = tmp_path / "generated.txt"
    original = "lead\r\nCafé TARGET\r\n".encode("utf-8")
    source.write_bytes(original)
    report = tmp_path / "generated-report.json"
    env = dict(os.environ, LOCALAPPDATA=str(tmp_path / "local"), XDG_DATA_HOME=str(tmp_path / "local"))
    command = [sys.executable, "-I", "-X", "utf8", "-m", "filelocator.cli",
               str(source), "cafe target", "--type", "txt", "--output", str(report)]
    first = subprocess.run(command, cwd=tmp_path, env=env, text=True, encoding="utf-8", capture_output=True, timeout=20)
    assert first.returncode == 0, first.stderr
    saved = report.read_bytes()
    hit, = json.loads(saved)["hits"]
    assert hit["matched"] == "Café TARGET" and hit["location"] == "Line 2, column 1"
    assert (hit["start"], hit["end"]) == (6, 17)
    assert Path(hit["path"]) == source
    repeated = subprocess.run(command, cwd=tmp_path, env=env, text=True, encoding="utf-8",
                              capture_output=True, timeout=20)
    assert repeated.returncode == 2 and report.read_bytes() == saved
    assert source.read_bytes() == original and not (tmp_path / "local").exists()
