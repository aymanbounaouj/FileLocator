"""Verify a reviewed GitHub build and its immutable input bytes before any signing request."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


REPOSITORY = "aymanbounaouj/Kezunor"
REPO_ID = 1493157359
WORKFLOW = ".github/workflows/windows-signing-inputs.yml"
FILES = {"inner": {"Kezunor.exe", "Uninstall.exe"}, "setup": {"KezunorSetup.exe"}}
MAX_BYTES = 250 * 1024 * 1024


def github(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", endpoint], timeout=40))


def verify_origin(commit, run_id, artifact_id, stage, approved_digest, api=github):
    prefix = f"repos/{REPOSITORY}"
    repo = api(f"repositories/{REPO_ID}")
    branch = api(f"{prefix}/branches/main")
    if (repo["id"] != REPO_ID or repo["full_name"] != REPOSITORY or repo["default_branch"] != "main"
            or branch["commit"]["sha"] != commit or not branch["protected"]):
        raise ValueError("The approved source must be the current protected main of the official repository")
    checks = api(f"{prefix}/commits/{commit}/check-runs?check_name=FileLocator%20CI%20gate")["check_runs"]
    if not any(check["head_sha"] == commit and check["app"]["id"] == 15368
               and check["conclusion"] == "success" for check in checks):
        raise ValueError("Required CI has not passed on the approved source")
    scans = api(f"{prefix}/actions/workflows/code-scanning.yml/runs?head_sha={commit}&branch=main&event=push")
    if not any(scan["head_sha"] == commit and scan["conclusion"] == "success" for scan in scans["workflow_runs"]):
        raise ValueError("Post-merge CodeQL has not passed on the approved source")
    run = api(f"{prefix}/actions/runs/{run_id}")
    if (run["id"] != run_id or run["head_sha"] != commit or run["head_branch"] != "main"
            or run["event"] != "workflow_dispatch" or run["path"] != WORKFLOW
            or run["repository"]["id"] != REPO_ID or run["head_repository"]["id"] != REPO_ID
            or run["conclusion"] != "success" or run["run_attempt"] != 1):
        raise ValueError("The signing input must come from the approved protected-main build workflow")
    artifact = api(f"{prefix}/actions/artifacts/{artifact_id}")
    artifact_run = artifact["workflow_run"] or {}
    if (artifact["id"] != artifact_id or artifact["expired"] or artifact["name"] != f"kezunor-signing-{stage}"
            or artifact["digest"] != f"sha256:{approved_digest}" or artifact_run.get("id") != run_id
            or artifact_run.get("repository_id") != REPO_ID or artifact_run.get("head_sha") != commit
            or not 0 < artifact["size_in_bytes"] <= MAX_BYTES):
        raise ValueError("The exact reviewed GitHub artifact ID, phase and digest are required")
    return artifact["size_in_bytes"]


def digest_stream(stream):
    digest = sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def verify_package(archive_path, size, approved_digest, stage, check_provenance):
    if archive_path.is_symlink() or archive_path.stat().st_size != size:
        raise ValueError("The local ZIP must match the GitHub artifact size")
    with archive_path.open("rb") as stream:
        if digest_stream(stream) != approved_digest:
            raise ValueError("The local ZIP does not match the reviewed SHA-256")
        stream.seek(0)
        with ZipFile(stream) as archive, TemporaryDirectory(prefix="kezunor-signing-review-") as folder:
            entries = archive.infolist()
            names = {entry.filename for entry in entries}
            if (names != FILES[stage] or len(entries) != len(names)
                    or sum(entry.file_size for entry in entries) > MAX_BYTES):
                raise ValueError("Unexpected files in the signing input")
            verified = {}
            for entry in sorted(entries, key=lambda item: item.filename):
                target = Path(folder) / entry.filename
                with archive.open(entry) as member, target.open("xb") as output:
                    shutil.copyfileobj(member, output)
                with target.open("rb") as executable:
                    if executable.read(2) != b"MZ":
                        raise ValueError("A signing input is not a Windows executable")
                    executable.seek(0)
                    verified[entry.filename] = digest_stream(executable)
                check_provenance(target)
            return verified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="Full SHA from the owner approval")
    parser.add_argument("--artifact-sha256", required=True, help="Artifact digest from the owner approval")
    parser.add_argument("--run-id", required=True, type=int)
    parser.add_argument("--artifact-id", required=True, type=int)
    parser.add_argument("--stage", required=True, choices=FILES)
    parser.add_argument("zip_path", type=Path, help="Original downloaded GitHub Actions artifact ZIP")
    args = parser.parse_args()
    if (not re.fullmatch(r"[a-f0-9]{40}", args.commit) or
            not re.fullmatch(r"[a-f0-9]{64}", args.artifact_sha256) or min(args.run_id, args.artifact_id) < 1):
        parser.error("Use full lowercase commit and artifact digests and positive IDs")
    size = verify_origin(args.commit, args.run_id, args.artifact_id, args.stage, args.artifact_sha256)

    def verify_provenance(executable):
        subprocess.run(["gh", "attestation", "verify", str(executable), "--repo", REPOSITORY,
                        "--source-ref", "refs/heads/main", "--source-digest", args.commit,
                        "--signer-workflow", f"{REPOSITORY}/{WORKFLOW}", "--signer-digest", args.commit,
                        "--deny-self-hosted-runners"], check=True, timeout=90, stdout=subprocess.DEVNULL)

    verified = verify_package(args.zip_path, size, args.artifact_sha256, args.stage, verify_provenance)
    print(json.dumps({"repository_id": REPO_ID, "source": args.commit, "run_id": args.run_id,
                      "artifact_id": args.artifact_id, "stage": args.stage,
                      "artifact_sha256": args.artifact_sha256, "executables": verified}, indent=2))


if __name__ == "__main__":
    main()
