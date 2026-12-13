"""Verify that Pages only renders a real, complete prerelease on protected main."""
import argparse
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess


IDENTITY = run_path(str(Path(__file__).resolve().parents[1] / "filelocator" / "identity.py"))
SHA256 = re.compile(r"sha256:[a-f0-9]{64}")
COMMIT = re.compile(r"[a-f0-9]{40}")


def github(path):
    return json.loads(subprocess.check_output(["gh", "api", path], timeout=30))


def verify(source):
    repo = f"{IDENTITY['REPOSITORY_OWNER']}/{IDENTITY['REPOSITORY_SLUG']}"
    tag = IDENTITY["GIT_TAG"]
    version = IDENTITY["__version__"]
    native = f"{IDENTITY['RELEASE_ARTIFACT_PREFIX']}-{version}"
    distribution = IDENTITY["DISTRIBUTION_NAME"].replace("-", "_")
    base = f"https://github.com/{repo}/releases/download/{tag}/"
    required = {
        f"{native}-windows-x86_64-setup.exe", f"{native}-windows-x86_64.zip",
        f"{native}-linux-x86_64.tar.gz", f"{native}-macos-arm64.tar.gz",
        f"{distribution}-{version}-py3-none-any.whl", f"{distribution}-{version}.tar.gz",
        "SHA256SUMS.txt",
        *(f"SBOM-{native}-{platform}.cdx.json"
          for platform in ("windows-x86_64", "linux-x86_64", "macos-arm64")),
    }
    if not COMMIT.fullmatch(source):
        raise SystemExit("Expected a full source commit SHA")
    if github(f"repos/{repo}")["id"] != IDENTITY["REPOSITORY_ID"]:
        raise SystemExit("Unexpected repository identity")
    main = github(f"repos/{repo}/git/ref/heads/main")["object"]
    ref = github(f"repos/{repo}/git/ref/tags/{tag}")["object"]
    if main["sha"] != source or ref["type"] != "commit" or ref["sha"] != source:
        raise SystemExit("The published tag does not identify the verified main commit")
    release = github(f"repos/{repo}/releases/tags/{tag}")
    if (release["tag_name"] != tag or not release["prerelease"] or release["draft"]
            or not release["published_at"] or release["name"] != IDENTITY["RELEASE_TITLE"]):
        raise SystemExit("Expected the published Kezunor prerelease")
    assets = {asset["name"]: asset for asset in release["assets"]}
    if len(assets) != len(release["assets"]) or assets.keys() != required:
        raise SystemExit("Published release has an unexpected asset inventory")
    if not all(asset["state"] == "uploaded" and asset["size"] > 0
               and SHA256.fullmatch(asset.get("digest") or "")
               and asset["browser_download_url"] == base + name
               for name, asset in assets.items()):
        raise SystemExit("Published release has an unverifiable asset")
    print(f"Verified {tag} at {source} with {len(assets)} canonical download URLs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    verify(parser.parse_args().source)
