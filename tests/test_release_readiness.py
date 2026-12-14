from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest


@pytest.fixture
def release_tools(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import release_sbom
    import verify_signing_input

    return release_sbom, verify_signing_input


def distribution(name, *requirements, version="1.0"):
    return SimpleNamespace(metadata={"Name": name}, requires=requirements, version=version)


def test_sbom_rows_include_selected_and_transitive_extras(release_tools):
    sbom, _ = release_tools
    app = distribution("app", "reader[legacy]>=1", 'imaging; extra == "ocr"', 'ignored; extra == "dev"')
    bundled = {"reader": distribution("reader", 'adapter; extra == "legacy"'),
               "adapter": distribution("adapter"), "imaging": distribution("imaging")}
    key, edges = sbom.python_dependencies(app, bundled, ("ocr",))
    assert key == "app"
    assert edges == {"app": {"reader", "imaging"}, "reader": {"adapter"}, "adapter": set(), "imaging": set()}


@pytest.mark.parametrize(("bundled", "error"), [
    ({}, "missing from the bundle"),
    ({"reader": distribution("reader", version="1.0")}, "does not satisfy"),
])
def test_sbom_fails_if_a_required_component_is_unavailable(release_tools, bundled, error):
    sbom, _ = release_tools
    with pytest.raises(ValueError, match=error):
        sbom.python_dependencies(distribution("app", "reader>=2"), bundled, ())


def test_sbom_binds_final_bytes_without_local_paths(release_tools, tmp_path):
    sbom, _ = release_tools
    asset = tmp_path / f"{sbom.native_build_stem()}.zip"
    asset.write_bytes(b"standalone metadata fixture")
    assert sbom.artifact_properties([asset]) == [{
        "name": f"filelocator:artifact-sha256:{asset.name}",
        "value": sha256(asset.read_bytes()).hexdigest(),
    }]
    with pytest.raises(ValueError, match="unique native release packages"):
        sbom.artifact_properties([asset, asset])


@pytest.fixture
def verified_origin(release_tools):
    _, sign = release_tools
    commit, digest = "a" * 40, "b" * 64
    run_id, artifact_id = 123, 456
    prefix = f"repos/{sign.REPOSITORY}"
    origin = {"id": sign.REPO_ID}
    run = {"id": run_id, "head_sha": commit, "head_branch": "main", "event": "workflow_dispatch",
           "path": sign.WORKFLOW, "repository": origin, "head_repository": origin, "conclusion": "success",
           "run_attempt": 1}
    artifact = {"id": artifact_id, "expired": False, "name": "kezunor-signing-inner", "size_in_bytes": 1024,
                "digest": f"sha256:{digest}", "workflow_run": {"id": run_id, "repository_id": sign.REPO_ID,
                                                             "head_sha": commit}}
    result = {
        f"repositories/{sign.REPO_ID}": {"id": sign.REPO_ID, "full_name": sign.REPOSITORY, "default_branch": "main"},
        f"{prefix}/branches/main": {"commit": {"sha": commit}, "protected": True},
        f"{prefix}/commits/{commit}/check-runs?check_name=FileLocator%20CI%20gate": {
            "check_runs": [{"head_sha": commit, "app": {"id": 15368}, "conclusion": "success"}]},
        f"{prefix}/actions/workflows/code-scanning.yml/runs?head_sha={commit}&branch=main&event=push": {
            "workflow_runs": [{"head_sha": commit, "conclusion": "success"}]},
        f"{prefix}/actions/runs/{run_id}": run,
        f"{prefix}/actions/artifacts/{artifact_id}": artifact,
    }
    return sign, (commit, run_id, artifact_id, "inner", digest), result, run, artifact


def test_signing_gate_requires_reviewed_source_and_inputs(verified_origin):
    sign, inputs, result, run, artifact = verified_origin
    assert sign.verify_origin(*inputs, api=result.__getitem__) == 1024
    run["head_branch"] = "feature"
    with pytest.raises(ValueError, match="protected-main build workflow"):
        sign.verify_origin(*inputs, api=result.__getitem__)
    run["head_branch"] = "main"
    artifact["expired"] = True
    with pytest.raises(ValueError, match="reviewed GitHub artifact"):
        sign.verify_origin(*inputs, api=result.__getitem__)


def test_signing_gate_checks_zip_digest_layout_and_each_binary(release_tools, tmp_path):
    _, sign = release_tools
    archive = tmp_path / "input.zip"
    fixtures = {name: b"MZ" + name.encode() for name in sign.FILES["inner"]}
    with ZipFile(archive, "w") as bundle:
        for name, data in fixtures.items():
            bundle.writestr(name, data)
    size, digest = archive.stat().st_size, sha256(archive.read_bytes()).hexdigest()
    verified = {}

    def record(path):
        verified[path.name] = path.read_bytes()

    assert sign.verify_package(archive, size, digest, "inner", record) == {
        name: sha256(data).hexdigest() for name, data in fixtures.items()}
    assert verified == fixtures
    with pytest.raises(ValueError, match="reviewed SHA-256"):
        sign.verify_package(archive, size, "0" * 64, "inner", record)
    with pytest.raises(ValueError, match="Unexpected files"):
        sign.verify_package(archive, size, digest, "setup", record)


def test_installer_requires_the_exact_approved_signing_receipt(release_tools, tmp_path):
    from build_installer import read_signing_receipt

    receipt = tmp_path / "signing.json"
    receipt.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="approved digest"):
        read_signing_receipt(receipt, "0" * 64)
