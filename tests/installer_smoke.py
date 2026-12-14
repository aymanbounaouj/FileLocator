"""Exercise the Windows installer in a disposable target for the current user."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import check_output, run
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import time
from zipfile import ZipFile

from packed_smoke import generate, generate_large_pdf
from filelocator.cache import ExtractionCache, default_cache_path, fingerprint
from filelocator.identity import (
    AUTHOR, EXECUTABLE_NAME, FILE_DESCRIPTION, LEGACY_EXECUTABLE_NAME, PRODUCT_DISPLAY, PROJECT_URL, RELEASE_STATUS,
    SETUP_DESCRIPTION, WINDOWS_VERSION, __version__, windows_version_strings,
)
from filelocator.launcher import SMOKE_FLAG

KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\FileLocator"
SETTINGS = r"Software\FileLocator"
UPGRADE_BASELINES = {
    "e46b0db8b902162124bfe77ae0f543b86981e6e486f87c320447b0a04992a8e8": ("0.3.0rc2", LEGACY_EXECUTABLE_NAME),
    "5bf462357cbd14df92d197ebc09157d734f483a35ca29d286076d97201190a3b": ("0.4.0rc1", EXECUTABLE_NAME),
}


def upgrade_baseline(installer):
    baseline = UPGRADE_BASELINES.get(sha256(installer.read_bytes()).hexdigest())
    if not baseline:
        raise ValueError("Expected a reviewed FileLocator 0.3 RC2 or Kezunor 0.4 RC1 Windows installer")
    return baseline


def registry_value(key, name):
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as entered:
            return winreg.QueryValueEx(entered, name)[0]
    except FileNotFoundError:
        return None


def verify_app(installed, corpus, receipt, *, large=False):
    env = dict(os.environ)
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    for key in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
        env.pop(key, None)
    run([str(installed), SMOKE_FLAG, str(corpus), str(receipt)], cwd=corpus, env=env, timeout=55, check=True)
    result = json.loads(receipt.read_text(encoding="utf-8"))
    methods = ["pdf-text", "pdf-text", "text"] if large else ["pdf-text", "text"]
    assert result["matches"] == len(methods) and result["methods"] == methods, result
    if large:
        assert result["pages"] == [1, 178], result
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


def smoke(artifact, zip_path, upgrade_from=None):
    if registry_value(SETTINGS, "InstallLocation") or registry_value(KEY, "UninstallString"):
        raise RuntimeError("Use an account with no existing FileLocator installer registration")
    assert artifact.name == f"{zip_path.stem}-setup.exe"
    verify_version_resource(artifact, SETUP_DESCRIPTION)
    previous = upgrade_baseline(upgrade_from) if upgrade_from else None
    with TemporaryDirectory(prefix="kezunor-setup-smoke-") as folder:
        area = Path(folder)
        installed = area / "Release candidate مثال"
        blocked_dir = area / "Nonempty directory"
        blocked_dir.mkdir()
        blocked = blocked_dir / "owner.txt"
        blocked.write_bytes(b"synthetic preservation check")
        def run_setup(destination, *, check=False, package=artifact):
            # NSIS takes an unquoted /D last, including spaces in the path.
            return run(f'"{package}" /S /D={destination}', executable=str(package), check=check, timeout=70)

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
            assert registry_value(SETTINGS, "InstallLocation") == str(installed)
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

        def uninstall(target=installed):
            executable = target / "Uninstall.exe"
            run([str(executable), "/S"], check=True, timeout=70)
            deadline = time.monotonic() + 10
            # NSIS hands off to a temporary process. File and registry removal finish separately.
            while time.monotonic() < deadline:
                if not executable.exists() and registry_value(KEY, "UninstallString") is None:
                    break
                time.sleep(.1)
            remaining = [name for name in (EXECUTABLE_NAME, LEGACY_EXECUTABLE_NAME, executable.name)
                         if (target / name).exists()]
            registered = registry_value(KEY, "UninstallString") is not None
            assert not remaining and not registered, f"Uninstall incomplete: files={remaining}, registered={registered}"

        try:
            install()
            verify_version_resource(installed / EXECUTABLE_NAME, FILE_DESCRIPTION)
            print(f"Installed Apps: {PRODUCT_DISPLAY} ({RELEASE_STATUS}), {__version__}, publisher {AUTHOR}")
            verify_app(installed / EXECUTABLE_NAME, corpus, area / "first.json")
            with (installed / EXECUTABLE_NAME).open("rb"):
                assert run_setup(installed).returncode == 2
                attempt = run(f'"{installed / "Uninstall.exe"}" /S _?={installed}',
                              executable=str(installed / "Uninstall.exe"), timeout=55)
                assert attempt.returncode == 2
                assert registry_value(KEY, "InstallLocation") == str(installed)
                assert all((installed / name).is_file() for name in payload)
            unrelated = installed / "Owner document.txt"
            unrelated.write_bytes(b"synthetic user file")
            install()
            verify_app(installed / EXECUTABLE_NAME, corpus, area / "updated.json")
            uninstall()
            assert unrelated.read_bytes() == b"synthetic user file"
            # Reinstall to the same path after moving the fixture aside. Setup rejects nonempty unregistered locations.
            unrelated.rename(area / unrelated.name)
            install()
            verify_app(installed / EXECUTABLE_NAME, corpus, area / "reinstalled.json")
            uninstall()
            assert raw == {path.name: path.read_bytes() for path in corpus.iterdir()}
            if upgrade_from:
                previous_version, previous_executable = previous
                run_setup(installed, check=True, package=upgrade_from)
                assert registry_value(KEY, "DisplayVersion") == previous_version
                assert registry_value(SETTINGS, "InstallLocation") == str(installed)
                verify_app(installed / previous_executable, corpus, area / "published-baseline.json")

                # Only the Python cache lookup uses the test-owned profile path.
                appdata = area / "LocalAppData"
                cache_path = appdata / "FileLocator" / "extractions.sqlite3"
                cache_path.parent.mkdir(parents=True)
                preferences = cache_path.parent / "synthetic-preferences.json"
                preferences.write_text('{"test_preference":"retain"}', encoding="utf-8")
                cache = ExtractionCache(cache_path)
                try:
                    source = corpus / "line.txt"
                    cache.put(source, "2:7.3.1:1.2.0:3.1.5:6.2.1:0.7.1",
                              fingerprint(source, lambda: False, 1024),
                              [{"text": "synthetic retained cache", "page": None, "label": "",
                                "lines": True, "method": "text"}])
                finally:
                    cache.close()
                user_data = {item: item.read_bytes() for item in (preferences, cache_path)}
                keep = installed / "Synthetic document.txt"
                keep.write_bytes(b"preserve during upgrade and uninstall")
                generate_large_pdf(corpus)
                originals = {path: path.read_bytes() for path in corpus.iterdir()}
                with (installed / previous_executable).open("rb"):
                    assert run_setup(installed).returncode == 2
                    assert registry_value(KEY, "DisplayVersion") == previous_version
                install()
                verify_version_resource(installed / EXECUTABLE_NAME, FILE_DESCRIPTION)
                with patch.dict(os.environ, {"LOCALAPPDATA": str(appdata)}):
                    assert default_cache_path() == cache_path
                verify_app(installed / EXECUTABLE_NAME, corpus, area / "upgraded-kezunor.json", large=True)
                alias = installed / LEGACY_EXECUTABLE_NAME
                if previous_executable == LEGACY_EXECUTABLE_NAME:
                    assert alias.read_bytes() == (installed / EXECUTABLE_NAME).read_bytes()
                    verify_app(alias, corpus, area / "legacy-shortcut.json", large=True)
                else:
                    assert not alias.exists(), "A fresh Kezunor baseline has no legacy launcher to migrate"
                assert all(path.read_bytes() == content for path, content in user_data.items())
                uninstall()
                assert keep.read_bytes() == b"preserve during upgrade and uninstall"
                assert all(path.read_bytes() == content for path, content in (user_data | originals).items())
                rollback = area / "Restored baseline"
                run_setup(rollback, check=True, package=upgrade_from)
                try:
                    assert registry_value(KEY, "DisplayVersion") == previous_version
                    verify_app(rollback / previous_executable, corpus, area / "rollback-baseline.json", large=True)
                    assert all(path.read_bytes() == content for path, content in (user_data | originals).items())
                finally:
                    uninstall(rollback)
                print(f"Upgrade and rollback PASS: public {previous_version}, PDF page 178 and data preservation")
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
    parser.add_argument("--upgrade-from", type=Path, help="Verified FileLocator 0.3 RC2 or Kezunor 0.4 RC1 installer")
    args = parser.parse_args()
    previous = args.upgrade_from.resolve(strict=True) if args.upgrade_from else None
    smoke(args.installer.resolve(strict=True), args.portable.resolve(strict=True), previous)
