from hashlib import sha256
import json
from zipfile import ZipFile

import pytest

from scripts import build_msix

from scripts.build_msix import stage_portable


def test_msix_keeps_runtime_template_and_excludes_expanded_authoring_files(tmp_path):
    portable = tmp_path / "portable.zip"
    runtime = "_internal/docx/templates/default.docx"
    authoring = "_internal/docx/templates/default-docx-template/word/_rels/document.xml.rels"
    with ZipFile(portable, "w") as archive:
        for name in ("Kezunor.exe", runtime, authoring, "notices/LICENSE", "Start Here.txt"):
            archive.writestr(name, name.encode())

    staging = tmp_path / "payload"
    stage_portable(portable, staging)
    assert {path.relative_to(staging).as_posix() for path in staging.rglob("*") if path.is_file()} == {
        "Kezunor.exe", runtime, "notices/LICENSE",
    }
    assert (staging / runtime).read_bytes() == runtime.encode()


def test_msix_normalizes_all_copies_to_pinned_redist_and_uses_system_ucrt(monkeypatch, tmp_path):
    redist = tmp_path / "redist"
    redist.mkdir()
    expected = {}
    for name in build_msix.CRT_SHA256:
        data = f"Microsoft REDIST fixture: {name}".encode()
        (redist / name).write_bytes(data)
        expected[name] = sha256(data).hexdigest()
    monkeypatch.setattr(build_msix, "CRT_SHA256", expected)
    members = [f"_internal/{name}" for name in expected]
    members += ["_internal/PySide6/MSVCP140.dll", "_internal/shiboken6/VCRUNTIME140.dll"]
    portable = tmp_path / "portable.zip"
    with ZipFile(portable, "w") as archive:
        for name in members + ["_internal/ucrtbase.dll", "Kezunor.exe"]:
            archive.writestr(name, b"Original portable data")
    original = portable.read_bytes()
    payload = tmp_path / "payload"
    (payload / "notices").mkdir(parents=True)
    stage_portable(portable, payload, redist=redist)
    assert portable.read_bytes() == original
    assert not (payload / "_internal/ucrtbase.dll").exists()
    recorded = json.loads((payload / build_msix.CRT_NOTICE).read_text())
    assert recorded["members"] == {name: expected[name.rsplit("/", 1)[1].casefold()] for name in members}
    assert all(sha256((payload / name).read_bytes()).hexdigest() == digest
               for name, digest in recorded["members"].items())
    (redist / "msvcp140.dll").write_bytes(b"Unexpected input")
    with pytest.raises(ValueError, match="reviewed bytes"):
        stage_portable(portable, tmp_path / "blocked", redist=redist)

