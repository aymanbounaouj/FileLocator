"""Exercise the Windows installer in a disposable target for the current user."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import check_output, run
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from packed_smoke import generate
from filelocator.identity import (
    AUTHOR, EXECUTABLE_NAME, FILE_DESCRIPTION, PRODUCT_DISPLAY, PROJECT_URL, RELEASE_STATUS,
    SETUP_DESCRIPTION, WINDOWS_VERSION, __version__, windows_version_strings,
)
from filelocator.launcher import SMOKE_FLAG

KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\FileLocator"
SETTINGS = r"Software\FileLocator"


def registry_value(key, name):
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as entered:
            return winreg.QueryValueEx(entered, name)[0]
    except FileNotFoundError:
        return None


def verify_app(installed, corpus, receipt):
    env = dict(os.environ)
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    for key in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
        env.pop(key, None)
    run([str(installed), SMOKE_FLAG, str(corpus), str(receipt)], cwd=corpus, env=env, timeout=55, check=True)
    result = json.loads(receipt.read_text(encoding="utf-8"))
    assert result["matches"] == 2 and result["methods"] == ["pdf-text", "text"], result
    assert result["highlighting"] and not result["warnings"] and not result["busy"], result


def verify_version_resource(path, description):
    import pefile

    expected = windows_version_strings(path.name, description)
    env = {**os.environ, "FILELOCATOR_VERIFY_EXE": str(path)}
    output = check_output([
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "(Get-Item -LiteralPath $env:FILELOCATOR_VERIFY_EXE).VersionInfo | "
        "Select-Object ProductName,FileDescription,CompanyName,LegalCopyright,ProductVersion,FileVersion,"
        "OriginalFilename | ConvertTo-Json -Compress",
    ], env=env, text=True, timeout=20)
    observed = json.loads(output)
    assert observed == {key: expected[key] for key in observed}, observed
    with pefile.PE(str(path)) as binary:
        assert any(entry.id == pefile.RESOURCE_TYPE["RT_GROUP_ICON"]
                   for entry in binary.DIRECTORY_ENTRY_RESOURCE.entries)
        major, minor, patch, revision = WINDOWS_VERSION
        info, = binary.VS_FIXEDFILEINFO
        assert (info.FileVersionMS, info.FileVersionLS) == ((major << 16) | minor, (patch << 16) | revision)
        strings = {
            key.decode("utf-8"): value.decode("utf-8")
            for block in binary.FileInfo for entry in block
            if entry.Key == b"StringFileInfo" for table in entry.StringTable
            for key, value in table.entries.items()
        }
        assert strings.get("Publisher") == expected["Publisher"], strings.get("Publisher")
    print(f"Windows version resource {path.name}: {json.dumps({**observed, 'Publisher': strings['Publisher']})}")


def smoke(artifact, zip_path):
    if registry_value(SETTINGS, "InstallLocation") or registry_value(KEY, "UninstallString"):
        raise RuntimeError("Use an account with no existing FileLocator installer registration")
    assert artifact.name == f"{zip_path.stem}-setup.exe"
    verify_version_resource(artifact, SETUP_DESCRIPTION)
    with TemporaryDirectory(prefix="FileLocator-setup-smoke-") as folder:
        area = Path(folder)
        installed = area / "Release candidate مثال"
        blocked_dir = area / "Nonempty directory"
        blocked_dir.mkdir()
        blocked = blocked_dir / "owner.txt"
        blocked.write_bytes(b"synthetic preservation check")
        def run_setup(destination, *, check=False):
            # NSIS takes an unquoted /D last, including spaces in the path.
            return run(f'"{artifact}" /S /D={destination}', executable=str(artifact), check=check, timeout=70)

        rejected = run_setup(blocked_dir)
        assert rejected.returncode == 2, rejected.returncode
        assert blocked.read_bytes() == b"synthetic preservation check"
        corpus = area / "Search documents"
        corpus.mkdir()
        generate(corpus, ocr=False)
        raw = {path.name: path.read_bytes() for path in corpus.iterdir()}

        with ZipFile(zip_path) as bundle:
            payload = {name: sha256(bundle.read(name)).digest() for name in bundle.namelist()
                       if name != "Start Here.txt"}

        def install():
            run_setup(installed, check=True)
            assert registry_value(KEY, "InstallLocation") == str(installed)
            registration = {field: registry_value(KEY, field)
                            for field in ("DisplayName", "DisplayVersion", "Publisher", "URLInfoAbout")}
            assert registration == {
                "DisplayName": f"{PRODUCT_DISPLAY} ({RELEASE_STATUS})",
                "DisplayVersion": __version__,
                "Publisher": AUTHOR,
                "URLInfoAbout": PROJECT_URL,
            }, registration
            for name, digest in payload.items():
                assert sha256((installed / name).read_bytes()).digest() == digest, name
            assert (installed / "notices" / "NSIS-COPYING").is_file()

        def uninstall():
            executable = installed / "Uninstall.exe"
            run([str(executable), "/S"], check=True, timeout=70)
            deadline = time.monotonic() + 10
            # NSIS hands off to a temporary process. File and registry removal finish separately.
            while time.monotonic() < deadline:
                if not executable.exists() and registry_value(KEY, "UninstallString") is None:
                    break
                time.sleep(.1)
            assert not (installed / "FileLocator.exe").exists()
            assert not executable.exists()
            assert registry_value(KEY, "UninstallString") is None

        try:
            install()
            verify_version_resource(installed / EXECUTABLE_NAME, FILE_DESCRIPTION)
            print(f"Installed Apps: {PRODUCT_DISPLAY} ({RELEASE_STATUS}), {__version__}, publisher {AUTHOR}")
            verify_app(installed / EXECUTABLE_NAME, corpus, area / "first.json")
            with (installed / "FileLocator.exe").open("rb"):
                assert run_setup(installed).returncode == 2
                attempt = run(f'"{installed / "Uninstall.exe"}" /S _?={installed}',
                              executable=str(installed / "Uninstall.exe"), timeout=55)
                assert attempt.returncode == 2
                assert registry_value(KEY, "InstallLocation") == str(installed)
                assert all((installed / name).is_file() for name in payload)
            unrelated = installed / "Owner document.txt"
            unrelated.write_bytes(b"synthetic user file")
            install()
            verify_app(installed / "FileLocator.exe", corpus, area / "updated.json")
            uninstall()
            assert unrelated.read_bytes() == b"synthetic user file"
            # Reinstall to the same path after moving the fixture aside. Setup rejects nonempty unregistered locations.
            unrelated.rename(area / unrelated.name)
            install()
            verify_app(installed / "FileLocator.exe", corpus, area / "reinstalled.json")
            uninstall()
            assert raw == {path.name: path.read_bytes() for path in corpus.iterdir()}
        finally:
            if registry_value(KEY, "InstallLocation") == str(installed) and (installed / "Uninstall.exe").is_file():
                uninstall()
    print("Installer PASS (nonempty path refusal, installation, search, lock protection, repair, uninstallation, reinstallation, data preservation)")


if __name__ == "__main__":
    if sys.platform != "win32":
        raise SystemExit("Run installer smoke on Windows")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installer", type=Path)
    parser.add_argument("portable", type=Path)
    args = parser.parse_args()
    smoke(args.installer.resolve(strict=True), args.portable.resolve(strict=True))
