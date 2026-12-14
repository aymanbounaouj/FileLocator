"""Pack and verify the Windows native payload under the reserved Microsoft Store identity."""
import argparse
import base64
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from filelocator.distribution import STORE_FAMILY, STORE_MIN_WINDOWS, STORE_NAME, STORE_PUBLISHER, STORE_VERSION
from filelocator.identity import AUTHOR, EXECUTABLE_NAME, ICON_PNG, PRODUCT_NAME


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "packaging/msix/AppxManifest.xml"
FOUNDATION = "{http://schemas.microsoft.com/appx/manifest/foundation/windows10}"
RESCAP = "{http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities}"
LOGOS = {"StoreLogo": 50, "Square150x150Logo": 150, "Square44x44Logo": 44}
BLOCK_BYTES = 65536
LIFECYCLE_BASELINE = "1.0.2.0"
BLOCK_MAP = "{http://schemas.microsoft.com/appx/2010/blockmap}"
DOCX_TEMPLATE_SOURCE = ("_internal", "docx", "templates", "default-docx-template")


def package_family():
    alphabet = "0123456789abcdefghjkmnpqrstvwxyz"
    publisher_hash = int.from_bytes(sha256(STORE_PUBLISHER.encode("utf-16-le")).digest()[:8], "big") << 1
    return STORE_NAME + "_" + "".join(alphabet[publisher_hash >> shift & 31] for shift in range(60, -1, -5))


def validate_manifest(raw, version=STORE_VERSION):
    document = ET.fromstring(raw)
    identity = document.find(FOUNDATION + "Identity")
    properties = document.find(FOUNDATION + "Properties")
    platform = document.find(f"{FOUNDATION}Dependencies/{FOUNDATION}TargetDeviceFamily")
    app = document.find(f"{FOUNDATION}Applications/{FOUNDATION}Application")
    required = {"Name": STORE_NAME, "Publisher": STORE_PUBLISHER, "Version": version, "ProcessorArchitecture": "x64"}
    if identity is None or identity.attrib != required or package_family() != STORE_FAMILY:
        raise ValueError("Manifest identity does not match the reserved Store product")
    if (properties.findtext(FOUNDATION + "PublisherDisplayName") != AUTHOR
            or properties.findtext(FOUNDATION + "DisplayName") != PRODUCT_NAME
            or platform.get("Name") != "Windows.Desktop" or platform.get("MinVersion") != STORE_MIN_WINDOWS
            or app.attrib != {"Id": PRODUCT_NAME, "Executable": EXECUTABLE_NAME,
                              "EntryPoint": "Windows.FullTrustApplication"}):
        raise ValueError("Unexpected desktop application properties")
    capabilities = [(item.tag, item.get("Name")) for item in document.find(FOUNDATION + "Capabilities")]
    if capabilities != [(RESCAP + "Capability", "runFullTrust")]:
        raise ValueError("Expected only the full-trust desktop capability")


def verify_msix(package, expected=None, version=STORE_VERSION):
    with ZipFile(package) as archive:
        # MakeAppx writes URI-encoded member names and uses native paths in the block map.
        names = {unquote(name, errors="strict").replace("\\", "/"): name for name in archive.namelist()}
        if len({name.casefold() for name in names}) != len(archive.infolist()):
            raise ValueError("Ambiguous MSIX member names")
        validate_manifest(archive.read("AppxManifest.xml"), version)
        block_map = ET.fromstring(archive.read("AppxBlockMap.xml"))
        if block_map.get("HashMethod") != "http://www.w3.org/2001/04/xmlenc#sha256":
            raise ValueError("MSIX block map must use SHA-256")
        files = {}
        for file in block_map.findall(BLOCK_MAP + "File"):
            name = file.get("Name").replace("\\", "/")
            if name in files or name not in names or archive.getinfo(names[name]).file_size != int(file.get("Size")):
                raise ValueError(f"Invalid block map entry: {name}")
            digest = sha256()
            with archive.open(names[name]) as stream:
                for block in file.findall(BLOCK_MAP + "Block"):
                    data = stream.read(BLOCK_BYTES)
                    if not data or base64.b64encode(sha256(data).digest()).decode() != block.get("Hash"):
                        raise ValueError(f"MSIX block integrity failure: {name}")
                    digest.update(data)
                if stream.read(1):
                    raise ValueError(f"Incomplete block map: {name}")
            files[name] = digest.hexdigest()
        metadata = {"AppxBlockMap.xml", "[Content_Types].xml", "AppxSignature.p7x", "AppxMetadata/CodeIntegrity.cat"}
        if set(names).difference(metadata) != files.keys() or (expected is not None and files != expected):
            raise ValueError("MSIX payload differs from reviewed input")
        required = {EXECUTABLE_NAME, "notices/LICENSE", "notices/THIRD_PARTY_NOTICES.md",
                    "_internal/docx/templates/default.docx", *(f"Assets/{key}.png" for key in LOGOS)}
        if not required.issubset(files):
            raise ValueError("Missing executable, artwork or licenses")
        return len(files)


def stage_portable(source, folder):
    with ZipFile(source) as archive:
        seen = set()
        for entry in archive.infolist():
            name = entry.filename
            path = PurePosixPath(name)
            if (not path.parts or path.is_absolute() or "\\" in name or ":" in name or path.as_posix() != name.rstrip("/")
                    or any(part in {"..", ".git", ".codex", "__pycache__", "evidence", "private", "reports"}
                           or part.endswith((".", " ")) or part.startswith((".env", ".venv")) for part in path.parts)
                    or stat.S_ISLNK(entry.external_attr >> 16) or name.casefold() in seen):
                raise ValueError(f"Unexpected portable archive member: {name}")
            seen.add(name.casefold())
            # The SDK reserves _rels as OPC metadata. python-docx reads its compiled
            # default.docx template; the expanded authoring tree is unused at runtime.
            if entry.is_dir() or name == "Start Here.txt" or path.parts[:4] == DOCX_TEMPLATE_SOURCE:
                continue
            if name != EXECUTABLE_NAME and path.parts[0] not in {"_internal", "notices"}:
                raise ValueError(f"Unexpected portable payload root: {name}")
            output = folder.joinpath(*path.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source_file, output.open("xb") as destination:
                shutil.copyfileobj(source_file, destination)


def build(portable, makeappx, destination, *, lifecycle_baseline=False):
    from PIL import Image

    if destination.exists():
        raise FileExistsError(destination)
    subprocess.run(["git", "diff", "--exit-code", "HEAD", "--"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    epoch = int(subprocess.check_output(["git", "show", "-s", "--format=%ct", "HEAD"], cwd=ROOT, text=True))
    manifest = MANIFEST.read_bytes()
    validate_manifest(manifest)
    version = LIFECYCLE_BASELINE if lifecycle_baseline else STORE_VERSION
    if lifecycle_baseline:
        # Both lifecycle builds contain the same application. Only the package identity version changes.
        manifest = manifest.replace(f'Version="{STORE_VERSION}"'.encode(), f'Version="{version}"'.encode())
        validate_manifest(manifest, version)
    with TemporaryDirectory(prefix="kezunor-msix-") as staging:
        folder = Path(staging)
        stage_portable(portable, folder)
        (folder / "AppxManifest.xml").write_bytes(manifest)
        artwork = folder / "Assets"
        artwork.mkdir()
        with Image.open(ROOT / "filelocator" / ICON_PNG) as original:
            icon = original.convert("RGBA")
            for name, size in LOGOS.items():
                icon.resize((size, size), Image.Resampling.LANCZOS).save(artwork / f"{name}.png")
        files = {}
        for item in sorted(folder.rglob("*")):
            if item.is_file():
                os.utime(item, (epoch, epoch))
                with item.open("rb") as stream:
                    digest = sha256()
                    for chunk in iter(lambda: stream.read(1024**2), b""):
                        digest.update(chunk)
                files[item.relative_to(folder).as_posix()] = digest.hexdigest()
        subprocess.run([str(makeappx), "pack", "/d", staging, "/p", str(destination), "/h", "SHA256"],
                       check=True, timeout=300)
        verify_msix(destination, files, version)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path)
    parser.add_argument("--portable", type=Path)
    parser.add_argument("--makeappx", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--lifecycle-baseline", action="store_true", help="Build the lower-version test fixture")
    config = parser.parse_args()
    if config.verify and not any((config.portable, config.makeappx, config.output, config.lifecycle_baseline)):
        print(f"Verified {verify_msix(config.verify)} MSIX payload files and {STORE_FAMILY}")
    elif not config.verify and all((config.portable, config.makeappx, config.output)):
        build(config.portable.resolve(strict=True), config.makeappx.resolve(strict=True), config.output.resolve(),
              lifecycle_baseline=config.lifecycle_baseline)
        print(f"Built and verified {config.output.name}")
    else:
        parser.error("Use --verify PACKAGE or provide --portable, --makeappx and --output")


if __name__ == "__main__":
    main()
