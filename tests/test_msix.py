from zipfile import ZipFile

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

