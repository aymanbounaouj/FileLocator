"""Audit the complete package inventory of one isolated environment."""
import argparse
import json
from runpy import run_path
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

IDENTITY = run_path(str(Path(__file__).resolve().parents[1] / "filelocator/identity.py"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interpreter", default=sys.executable)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    listing = subprocess.check_output(
        [args.interpreter, "-m", "pip", "--disable-pip-version-check", "list", "--format=json"],
        text=True,
    )
    # Both application distribution names refer to source built in this repository.
    packages = [p for p in json.loads(listing) if p["name"].lower() not in {IDENTITY["DISTRIBUTION_NAME"], IDENTITY["LEGACY_DISTRIBUTION_NAME"]}]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="filelocator-audit-") as folder:
        inventory = Path(folder) / "exact.txt"
        inventory.write_text(
            "".join(f"{p['name']}=={p['version']}\n" for p in packages), encoding="utf-8",
        )
        print(f"Auditing {len(packages)} installed third-party packages", flush=True)
        return subprocess.run([
            sys.executable, "-m", "pip_audit", "--strict", "--no-deps", "--disable-pip",
            "-r", str(inventory), "-f", "json", "-o", str(args.output),
        ], check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
