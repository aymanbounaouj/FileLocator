"""Pack and verify the Windows native payload under the reserved Microsoft Store identity."""
import argparse
import base64
from hashlib import sha256
import json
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
CRT_REDIST_DIRECTORY = "14.52.37025/x64/Microsoft.VC145.CRT"
CRT_FILE_VERSION = "14.52.37029.0"
CRT_SHA256 = {
    "msvcp140.dll": "59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685",
    "msvcp140_1.dll": "1c6522f4d005539109aa040f063659704bfda94a224142f50942573cfbcf7ec9",
    "msvcp140_2.dll": "56318c983acc3914f8523be61f6b1f1c91e6c1ae4b6c531169882aa59baaec6b",
    "vcruntime140.dll": "eb1ee979bf02324712346e5bdbfc59c785388bc50d18cc2688aae4b0734915a0",
    "vcruntime140_1.dll": "a14b4a42a2c6df04d6d53a8340816023d953406f7f3d94996c7cab30c414ff63",
}
CRT_NOTICE = "notices/STORE-RUNTIME-REDIST.json"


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


def audited_runtime(files):
    members = {}
    for name, digest in files.items():
        path = PurePosixPath(name)
        dll = path.name.casefold()
        if path.parts[0] != "_internal":
            continue
        if dll == "ucrtbase.dll":
            raise ValueError("The Store package must use the Windows system UCRT")
        if dll.startswith(("msvcp140", "vcruntime140", "concrt140")) and dll.endswith(".dll"):
            if CRT_SHA256.get(dll) != digest:
                raise ValueError(f"Unexpected Store runtime DLL: {name}")
            members[name] = digest
    if {PurePosixPath(name).name.casefold() for name in members} != set(CRT_SHA256):
        raise ValueError("The Store runtime inventory is incomplete")
    return {
        "product": "Microsoft Visual C++ 2026 x64 Redistributable",
        "redist_directory": f"VC/Redist/MSVC/{CRT_REDIST_DIRECTORY}",
        "version": CRT_FILE_VERSION,
        "license_reference": "https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution",
        "ucrt": "Supplied by Windows",
        "members": dict(sorted(members.items())),
    }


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
        if version == STORE_VERSION:
            recorded = json.loads(archive.read(names[CRT_NOTICE]))
            if recorded != audited_runtime(files):
                raise ValueError("The packaged runtime evidence does not match the MSIX")
        return len(files)


def stage_portable(source, folder, *, redist=None):
    runtime = {}
    seen_runtime = {}
    if redist is not None:
        for name, expected in CRT_SHA256.items():
            data = (redist / name).read_bytes()
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"The Visual Studio CRT source differs from the reviewed bytes: {name}")
            runtime[name] = data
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
            dll = path.name.casefold() if path.parts[0] == "_internal" else ""
            if redist is not None and dll == "ucrtbase.dll":
                continue
            output = folder.joinpath(*path.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            if dll in runtime:
                with output.open("xb") as destination:
                    destination.write(runtime[dll])
                seen_runtime[name] = CRT_SHA256[dll]
                continue
            if redist is not None and dll.startswith(("msvcp140", "vcruntime140", "concrt140")) and dll.endswith(".dll"):
                raise ValueError(f"Unreviewed runtime DLL: {name}")
            with archive.open(entry) as source_file, output.open("xb") as destination:
                shutil.copyfileobj(source_file, destination)
    if redist is not None:
        with (folder / CRT_NOTICE).open("x", encoding="utf-8") as notice:
            json.dump(audited_runtime(seen_runtime), notice, indent=2)
            notice.write("\n")


def build(portable, makeappx, destination, *, redist, lifecycle_baseline=False):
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
        stage_portable(portable, folder, redist=redist)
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
    parser.add_argument("--crt-directory", type=Path, help="Visual Studio x64 CRT directory from the official REDIST list")
    parser.add_argument("--lifecycle-baseline", action="store_true", help="Build the lower-version test fixture")
    config = parser.parse_args()
    if config.verify and not any((config.portable, config.makeappx, config.output, config.crt_directory,
                                  config.lifecycle_baseline)):
        print(f"Verified {verify_msix(config.verify)} MSIX payload files and {STORE_FAMILY}")
    elif not config.verify and all((config.portable, config.makeappx, config.output, config.crt_directory)):
        build(config.portable.resolve(strict=True), config.makeappx.resolve(strict=True), config.output.resolve(),
              redist=config.crt_directory.resolve(strict=True), lifecycle_baseline=config.lifecycle_baseline)
        print(f"Built and verified {config.output.name}")
    else:
        parser.error("Use --verify PACKAGE or provide --portable, --makeappx, --crt-directory and --output")


if __name__ == "__main__":
    main()
