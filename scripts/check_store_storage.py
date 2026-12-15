"""Find synthetic Store markers or extraction databases in app-owned state."""
import argparse
from pathlib import Path


MARKERS = (
    "KZ401-SYNTHETIC-PATH",
    "KZ401-SYNTHETIC-EXTRACT",
    "KZ401-SYNTHETIC-QUERY",
)


def inspect(roots):
    tokens = tuple(value.encode(codec) for value in MARKERS for codec in ("utf-8", "utf-16le"))
    largest = max(map(len, tokens))
    for root in roots:
        for path in root.rglob("*"):
            if path.is_symlink() or path.is_junction() or not path.is_file():
                continue
            if path.name.startswith("extractions.sqlite3"):
                raise ValueError("A persistent extraction database or sidecar remained")
            with path.open("rb") as stream:
                overlap = b""
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    buffer = overlap + block
                    if any(token in buffer for token in tokens):
                        raise ValueError("A synthetic privacy marker persisted in application-owned storage")
                    overlap = buffer[-largest:]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="+")
    inspect(parser.parse_args().roots)
    print("Store storage check passed")
