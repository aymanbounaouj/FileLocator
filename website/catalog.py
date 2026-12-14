"""Load and verify the reviewed release inventory used by the public site."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

SITE = Path(__file__).resolve().parent
REPO = "aymanbounaouj/Kezunor"
REPO_ID = 1493157359
ORIGIN = f"https://github.com/{REPO}"
WEBSITE = "https://aymanbounaouj.github.io/Kezunor/"
SIGNER = f"{REPO}/.github/workflows/release-candidate.yml"
COMMIT = re.compile(r"[a-f0-9]{40}")
DIGEST = re.compile(r"sha256:[a-f0-9]{64}")
TAG = re.compile(r"v(0|[1-9]\d{0,8})\.(0|[1-9]\d{0,8})\.(0|[1-9]\d{0,8})(?:-(alpha|beta|rc)\.(0|[1-9]\d{0,8}))?", re.ASCII)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{1,119}")
PLATFORM_SUFFIXES = ("windows-x86_64", "linux-x86_64", "macos-arm64")
DOWNLOAD_HOSTS = {"github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com"}


class VerificationError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise VerificationError(reason)


def release_key(tag):
    match = TAG.fullmatch(tag)
    require(match is not None, "Invalid release tag")
    major, minor, patch, label, count = match.groups()
    return int(major), int(minor), int(patch), {"alpha": 0, "beta": 1, "rc": 2, None: 3}[label], int(count or 0)


def download_base(tag):
    release_key(tag)
    return f"{ORIGIN}/releases/download/{tag}/"


def channels(releases):
    current = [row for row in releases if not row["legacy"]]
    stable = next((row for row in current if not row["prerelease"]), None)
    preview = next((row for row in current if row["prerelease"]), None)
    return stable, preview


def required_assets(tag):
    major, minor, patch, rank, serial = release_key(tag)
    base = f"{major}.{minor}.{patch}"
    version = base if rank == 3 else base + ("a", "b", "rc")[rank] + str(serial)
    native = f"Kezunor-{version}"
    python = f"kezunor_desktop-{version}"
    return {
        f"{native}-windows-x86_64-setup.exe",
        f"{native}-windows-x86_64.zip",
        f"{native}-linux-x86_64.tar.gz",
        f"{native}-macos-arm64.tar.gz",
        f"{python}-py3-none-any.whl",
        f"{python}.tar.gz",
        "SHA256SUMS.txt",
        *(f"SBOM-{native}-{suffix}.cdx.json" for suffix in PLATFORM_SUFFIXES),
    }


def load_inventory(path=None):
    data = json.loads(Path(path or SITE / "releases.json").read_text(encoding="utf-8"))
    require(data["repository"] == REPO and data["repository_id"] == REPO_ID, "Unexpected reviewed repository")
    records = data["releases"]
    require(isinstance(records, list) and records, "Reviewed release inventory is empty")
    require(len({row["tag"] for row in records}) == len(records), "Duplicate reviewed release tag")
    for row in records:
        _, _, _, rank, _ = release_key(row["tag"])
        require(row["prerelease"] is (rank != 3), "Reviewed release status and tag disagree")
        require(COMMIT.fullmatch(row["commit"]), "Invalid reviewed release commit")
        assets = row["assets"]
        names = {asset["name"] for asset in assets}
        require(len(names) == len(assets) and bool(names), "Duplicate or absent reviewed assets")
        if not row["legacy"]:
            require(names == required_assets(row["tag"]), "Unexpected current package formats")
        for item in assets:
            require(NAME.fullmatch(item["name"]) and DIGEST.fullmatch(item["digest"]) and 0 < item["size"] <= 2_000_000_000,
                    "Invalid reviewed asset metadata")
    return sorted(records, key=lambda row: release_key(row["tag"]), reverse=True)


def github(endpoint, *, paginate=False):
    args = ["gh", "api"]
    if paginate:
        args.extend(("--paginate", "--slurp"))
    data = json.loads(subprocess.check_output([*args, endpoint], timeout=75))
    return [item for page in data for item in page] if paginate else data


def is_ancestor(older, newer):
    return subprocess.run(["git", "merge-base", "--is-ancestor", older, newer], check=False,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def remote_digest_matches(asset, expected, url):
    return (asset["id"] == expected["id"] and asset["name"] == expected["name"]
            and asset["state"] == "uploaded" and asset["size"] == expected["size"]
            and asset.get("digest") == expected["digest"] and asset["browser_download_url"] == url)


def verify_inventory(website_source, releases, api=github, ancestor=is_ancestor):
    require(COMMIT.fullmatch(website_source), "Expected a full website-source SHA")
    repo = api(f"repositories/{REPO_ID}")
    require(repo["id"] == REPO_ID and repo["full_name"] == REPO and repo["default_branch"] == "main" and not repo["private"],
            "Unexpected official repository identity")
    branch = api(f"repos/{REPO}/branches/main")
    require(branch["commit"]["sha"] == website_source and branch["protected"], "Website source must be the current protected main")
    checks = api(f"repos/{REPO}/commits/{website_source}/check-runs?check_name=FileLocator%20CI%20gate&filter=latest")["check_runs"]
    require(any(run["head_sha"] == website_source and run["conclusion"] == "success"
                and run["app"]["slug"] == "github-actions" for run in checks), "Website source lacks the required verified CI gate")
    published = [item for item in api(f"repos/{REPO}/releases?per_page=100", paginate=True) if not item["draft"]]
    by_tag = {item["tag_name"]: item for item in published}
    require(len(by_tag) == len(published) and by_tag.keys() == {row["tag"] for row in releases},
            "Public release catalog changed; update and review the inventory")
    for row in releases:
        tag = row["tag"]
        published_release = by_tag[tag]
        require(published_release["id"] == row["id"] and published_release["name"] == row["title"]
                and published_release["prerelease"] is row["prerelease"] and published_release["published_at"] == row["date"]
                and published_release["html_url"] == f"{ORIGIN}/releases/tag/{tag}",
                f"Published release metadata differs for {tag}")
        obj = api(f"repos/{REPO}/git/ref/tags/{tag}")["object"]
        if obj["type"] == "tag":
            require(COMMIT.fullmatch(obj["sha"]), "Invalid annotated tag")
            obj = api(f"repos/{REPO}/git/tags/{obj['sha']}")["object"]
        require(obj["type"] == "commit" and obj["sha"] == row["commit"], f"Release tag commit differs for {tag}")
        if not row["legacy"]:
            require(ancestor(row["commit"], website_source), f"Release source is outside protected website history for {tag}")
        assets = {item["name"]: item for item in published_release["assets"]}
        require(len(assets) == len(published_release["assets"]) and assets.keys() == {item["name"] for item in row["assets"]},
                f"Unexpected public asset inventory for {tag}")
        for item in row["assets"]:
            require(remote_digest_matches(assets[item["name"]], item, download_base(tag) + item["name"]),
                    f"Release asset metadata differs for {tag}/{item['name']}")


def allowed_download(url):
    target = urlsplit(url)
    return target.scheme == "https" and target.hostname in DOWNLOAD_HOSTS and target.username is None and target.password is None


class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(allowed_download(newurl), "Unexpected release download redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verify_downloads(releases):
    opener = build_opener(ReleaseRedirect())
    for row in releases:
        if row["legacy"]:
            continue
        source = row["commit"]
        expected = {asset["name"]: asset["digest"].removeprefix("sha256:") for asset in row["assets"]}
        with TemporaryDirectory(prefix="kezunor-verified-release-") as folder:
            for asset in row["assets"]:
                filename = asset["name"]
                path = Path(folder) / filename
                request = Request(download_base(row["tag"]) + filename, headers={"User-Agent": "Kezunor release verifier"})
                digest = hashlib.sha256()
                size = 0
                with opener.open(request, timeout=55) as response, path.open("xb") as target:
                    require(allowed_download(response.url), "Unexpected final download host")
                    for block in iter(lambda: response.read(1024 * 1024), b""):
                        size += len(block)
                        require(size <= asset["size"], "Public asset exceeded reviewed size")
                        digest.update(block)
                        target.write(block)
                require(size == asset["size"] and digest.hexdigest() == expected[filename], f"Download checksum differs for {filename}")
                if filename != "SHA256SUMS.txt":
                    command = ["gh", "attestation", "verify", str(path), "--repo", REPO, "--source-ref", "refs/heads/main",
                               "--source-digest", source, "--signer-workflow", SIGNER, "--signer-digest", source, "--deny-self-hosted-runners"]
                    subprocess.run(command, check=True, timeout=90)
                    if filename.startswith("Kezunor-"):
                        subprocess.run([*command, "--predicate-type", "https://cyclonedx.org/bom"], check=True, timeout=90)
            lines = (Path(folder) / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
            require(set(lines) == {f"{value}  {key}" for key, value in expected.items() if key != "SHA256SUMS.txt"}
                    and len(lines) == len(expected) - 1, "Public SHA-256 manifest differs from reviewed assets")
