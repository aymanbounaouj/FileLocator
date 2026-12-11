"""Generate SHA256SUMS.txt for the explicitly named release artifacts."""
import argparse
from hashlib import sha256
from pathlib import Path


def digest(path):
    result = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024**2), b""):
            result.update(chunk)
    return result.hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    if args.output in args.files or len({item.name for item in args.files}) != len(args.files):
        parser.error("Artifact names must be unique and separate from the checksum file")
    lines = [f"{digest(path)}  {path.name}\n" for path in sorted(args.files, key=lambda item: item.name)]
    with args.output.open("x", encoding="utf-8", newline="\n") as manifest:
        manifest.writelines(lines)
