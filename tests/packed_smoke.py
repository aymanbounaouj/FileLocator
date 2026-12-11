"""Run the extracted native bundle against a minimal generated corpus."""
import argparse
import json
from pathlib import Path
import platform
from subprocess import run
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from filelocator.launcher import SMOKE_FLAG
from pdf_fixtures import write_pdf


def generate(folder):
    (folder / "line.txt").write_bytes(b"portable marker\r\n")
    write_pdf(folder / "page.pdf", [["portable marker"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    args = parser.parse_args()
    system = platform.system()
    with TemporaryDirectory(prefix="filelocator-portable-smoke-") as folder:
        staging = Path(folder)
        unpack = staging / "package"
        unpack.mkdir()
        if system == "Windows":
            with ZipFile(args.artifact) as archive:
                assert archive.testzip() is None
                archive.extractall(unpack)
            binary, = unpack.glob("*/FileLocator/FileLocator.exe")
        else:
            with tarfile.open(args.artifact) as archive:
                archive.extractall(unpack, filter="data")
            expression = "*/FileLocator.app/Contents/MacOS/FileLocator" if system == "Darwin" else "*/FileLocator/FileLocator"
            binary, = unpack.glob(expression)
        corpus = staging / "corpus"
        corpus.mkdir()
        generate(corpus)
        before = {path.name: path.read_bytes() for path in corpus.iterdir()}
        receipt = staging / "receipt.json"
        run([str(binary), SMOKE_FLAG, str(corpus), str(receipt)], cwd=staging, check=True, timeout=55)
        result = json.loads(receipt.read_text(encoding="utf-8"))
        assert result["matches"] == 2 and result["methods"] == ["pdf-text", "text"], result
        assert result["highlighting"] and not result["warnings"] and not result["busy"], result
        assert before == {path.name: path.read_bytes() for path in corpus.iterdir()}
        print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
