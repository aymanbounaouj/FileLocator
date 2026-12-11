"""Exercise the Windows installer in a disposable target for the current user."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from packed_smoke import generate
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


def smoke(artifact, zip_path):
    if registry_value(SETTINGS, "InstallLocation") or registry_value(KEY, "UninstallString"):
        raise RuntimeError("Use an account with no existing FileLocator installer registration")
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
            verify_app(installed / "FileLocator.exe", corpus, area / "first.json")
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
