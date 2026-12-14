"""Read-only update discovery from the public GitHub repository with a pinned ID."""

from dataclasses import dataclass
from http import client
import json
import platform
import re
import socket
import ssl
from time import monotonic, time
import unicodedata

from packaging.version import Version

from .identity import (
    LEGACY_RELEASE_ARTIFACT_PREFIX, RELEASE_ARTIFACT_PREFIXES, REPOSITORY_ID, REPOSITORY_OWNER,
    __version__,
)

API_HOST = "api.github.com"
REPOSITORY_API = f"/repositories/{REPOSITORY_ID}"
PAGE_SIZE = 30
MAX_PAGES = 4
MAX_BODY = 2 * 1024**2
MAX_NOTES = 12_000
REQUEST_TIMEOUT = 7
CHECK_TIMEOUT = 20
CHECK_INTERVAL = 24 * 60 * 60
CHANNELS = ("stable", "preview")
_ASSET_PREFIXES = tuple((Version(minimum), prefix) for minimum, prefix in RELEASE_ARTIFACT_PREFIXES)
_TAG = re.compile(r"v(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})"
                  r"(?:-(alpha|beta|rc)\.(0|[1-9][0-9]{0,8}))?", re.ASCII)
_SLUG = re.compile(r"[A-Za-z0-9_.-]{1,100}", re.ASCII)
_PLATFORMS = {
    ("Windows", "x86_64"): ("windows-x86_64", ("installer", "-setup.exe"), ("portable", ".zip")),
    ("Darwin", "arm64"): ("macos-arm64", ("package", ".tar.gz")),
    ("Linux", "x86_64"): ("linux-x86_64", ("package", ".tar.gz")),
}


@dataclass(frozen=True)
class Asset:
    kind: str
    name: str


@dataclass(frozen=True)
class Release:
    version: Version
    page: str
    notes: str
    assets: tuple


@dataclass(frozen=True)
class Result:
    state: str
    release: Release | None = None
    retry_seconds: int = 0


class UpdateError(Exception):
    """A stable, local UI state. Remote error text never crosses this boundary."""

    def __init__(self, state, retry_seconds=0):
        super().__init__(state)
        self.retry_seconds = retry_seconds


def _retry_seconds(response):
    try:
        header = response.getheader("Retry-After")
        if header is not None:
            duration = int(header)
        else:
            duration = int(response.getheader("X-RateLimit-Reset")) - int(time())
    except (ValueError, TypeError, OverflowError):
        duration = 3600
    return min(CHECK_INTERVAL, max(60, duration))


def platform_assets(system=None, machine=None):
    system = system if system is not None else platform.system()
    machine = (machine if machine is not None else platform.machine()).lower()
    machine = {"amd64": "x86_64", "aarch64": "arm64"}.get(machine, machine)
    return _PLATFORMS.get((system, machine))


def tag_version(tag):
    if not isinstance(tag, str) or not (matched := _TAG.fullmatch(tag)):
        return None
    major, minor, patch, label, number = matched.groups()
    suffix = {"alpha": "a", "beta": "b", "rc": "rc"}.get(label, "")
    return Version(f"{major}.{minor}.{patch}{suffix}{number or ''}")


def _stop(cancelled, deadline):
    if cancelled():
        raise UpdateError("cancelled")
    if monotonic() >= deadline:
        raise UpdateError("timeout")


def request_json(path, cancelled, deadline):
    """Only fixed API paths reach this transport. Redirects have no follow-up request."""
    _stop(cancelled, deadline)
    connection = client.HTTPSConnection(API_HOST, timeout=max(.05, min(REQUEST_TIMEOUT, deadline - monotonic())),
                                        context=ssl.create_default_context())
    try:
        _stop(cancelled, deadline)
        connection.request("GET", path, headers={
            "Accept": "application/vnd.github+json",
            "Accept-Encoding": "identity",
            "Connection": "close",
            "User-Agent": "Desktop-Update-Check",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        with connection.getresponse() as response:
            if 300 <= response.status < 400:
                raise UpdateError("invalid_source")
            if response.status == 429 or (response.status == 403 and (
                response.getheader("X-RateLimit-Remaining") == "0"
                or response.getheader("Retry-After") is not None
            )):
                raise UpdateError("rate_limited", _retry_seconds(response))
            if response.status != 200:
                raise UpdateError("network_error")
            try:
                length = int(response.getheader("Content-Length", "0"))
            except ValueError:
                raise UpdateError("invalid_source") from None
            if length < 0 or length > MAX_BODY or response.getheader("Content-Encoding", "identity") != "identity":
                raise UpdateError("invalid_source")
            data = bytearray()
            while len(data) <= MAX_BODY:
                _stop(cancelled, deadline)
                chunk = response.read1(min(32768, MAX_BODY + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
            if len(data) > MAX_BODY or (length and length != len(data)):
                raise UpdateError("invalid_source")
    except TimeoutError:
        raise UpdateError("timeout") from None
    except (socket.gaierror, ConnectionError):
        raise UpdateError("offline") from None
    except (ssl.SSLError, client.HTTPException, OSError):
        raise UpdateError("network_error") from None
    finally:
        connection.close()
    try:
        return json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        raise UpdateError("invalid_source") from None


def _repository_route(repository):
    if not isinstance(repository, dict) or type(repository.get("id")) is not int:
        raise UpdateError("invalid_source")
    path = repository.get("full_name")
    if repository["id"] != REPOSITORY_ID or repository.get("private") is not False or not isinstance(path, str):
        raise UpdateError("invalid_source")
    owner, _, name = path.partition("/")
    if (owner.casefold() != REPOSITORY_OWNER.casefold() or not _SLUG.fullmatch(name)
            or name in {".", ".."} or repository.get("html_url") != f"https://github.com/{path}"):
        raise UpdateError("invalid_source")
    return f"https://github.com/{path}"


def _notes(body):
    if not isinstance(body, str):
        return ""
    return "".join(char for char in body[:MAX_NOTES]
                   if char in "\n\t" or not unicodedata.category(char).startswith("C")).strip()


def _compatible_assets(assets, target, repository, tag, version):
    if not isinstance(assets, list) or len(assets) > 100:
        return ()
    platform_name, *types = target
    compatible = []
    prefix = next((prefix for minimum, prefix in _ASSET_PREFIXES if version >= minimum),
                  LEGACY_RELEASE_ARTIFACT_PREFIX)
    for kind, suffix in types:
        name = f"{prefix}-{version}-{platform_name}{suffix}"
        url = f"{repository}/releases/download/{tag}/{name}"
        observed = [asset for asset in assets if isinstance(asset, dict) and asset.get("name") == name]
        if len(observed) != 1:
            continue
        item = observed[0]
        if (item.get("state") == "uploaded" and item.get("browser_download_url") == url
                and type(item.get("size")) is int and 0 < item["size"] <= 2 * 1024**3):
            compatible.append(Asset(kind, name))
    return tuple(compatible)


def _releases(items, channel, current, target, repository):
    for item in items:
        if not isinstance(item, dict) or item.get("draft") is not False:
            continue
        tag = item.get("tag_name")
        version = tag_version(tag)
        if version is None or version <= current:
            continue
        if item.get("prerelease") is not version.is_prerelease:
            raise UpdateError("invalid_source")
        if channel == "stable" and version.is_prerelease:
            continue
        page = f"{repository}/releases/tag/{tag}"
        if item.get("html_url") != page:
            raise UpdateError("invalid_source")
        yield Release(version, page, _notes(item.get("body")),
                      _compatible_assets(item.get("assets"), target, repository, tag, version))


def check_updates(channel, *, installed=__version__, target=None, cancelled=lambda: False, fetch=request_json):
    """Compare supported releases without accepting provider-supplied destinations."""
    if channel not in CHANNELS:
        raise ValueError("Unknown update channel")
    from .distribution import managed_updates

    if managed_updates():
        return Result("managed")
    current = Version(installed)
    target = target or platform_assets()
    if target is None:
        return Result("unsupported")
    deadline = monotonic() + CHECK_TIMEOUT

    def get(path):
        _stop(cancelled, deadline)
        data = fetch(path, cancelled, deadline)
        _stop(cancelled, deadline)
        return data

    try:
        repository = _repository_route(get(REPOSITORY_API))
        releases = {}
        for page in range(1, MAX_PAGES + 1):
            items = get(f"{REPOSITORY_API}/releases?per_page={PAGE_SIZE}&page={page}")
            if not isinstance(items, list) or len(items) > PAGE_SIZE:
                raise UpdateError("invalid_source")
            for release in _releases(items, channel, current, target, repository):
                if release.version in releases:
                    raise UpdateError("invalid_source")
                releases[release.version] = release
            if len(items) < PAGE_SIZE:
                break
        else:
            raise UpdateError("invalid_source")
    except UpdateError as exc:
        return Result(str(exc), retry_seconds=exc.retry_seconds)
    available = max((release for release in releases.values() if release.assets),
                    key=lambda release: release.version, default=None)
    if available:
        return Result("available", available)
    return Result("incompatible" if releases else "up_to_date")


def automatic_due(*, enabled, private, now, last_attempt=0, last_success=0, remind_after=0):
    return (enabled and not private and now >= remind_after
            and now >= max(last_attempt, last_success) + CHECK_INTERVAL)
