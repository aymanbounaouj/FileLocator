"""Compare staged Python distributions to the committed source and inspect the native bundle."""
import argparse
from email.parser import BytesParser
from importlib.metadata import version
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
from zipfile import ZipFile

from filelocator.identity import AUTHOR, DISTRIBUTION_NAME, EXECUTABLE_NAME, LICENSE, MAINTAINER, PROJECT_URL, __version__

DIST_STEM = DISTRIBUTION_NAME.replace("-", "_")
PACKAGE_PATHS = ("filelocator/", "dossavio/")


def inspect_metadata(content):
    metadata = BytesParser().parsebytes(content)
    for name, value in {
        "Name": DISTRIBUTION_NAME,
        "Version": __version__,
        "Author": AUTHOR,
        "Maintainer": MAINTAINER,
        "License-Expression": LICENSE,
    }.items():
        assert metadata.get(name) == value, (name, metadata.get(name))
    links = dict(item.split(", ", 1) for item in metadata.get_all("Project-URL"))
    assert links == {
        "Homepage": PROJECT_URL,
        "Source": PROJECT_URL,
        "Issues": f"{PROJECT_URL}/issues",
        "Documentation": f"{PROJECT_URL}/blob/HEAD/docs/USER_GUIDE.md",
    }


def safe_names(names):
    for name in names:
        path = PurePosixPath(name)
        if path.is_absolute() or "\\" in name or any(
                part in {"..", ".git", ".env", "reports", "private", "__pycache__"} or part.startswith(".venv")
                for part in path.parts):
            raise ValueError(f"Unexpected archive path: {name}")


def compare_commit(name, content):
    expected = subprocess.check_output(["git", "show", f"HEAD:{name}"])
    # Normalize checkout line endings for text. Screenshots must match byte for byte.
    if Path(name).suffix.lower() not in {".png", ".ico"}:
        expected = expected.replace(b"\r\n", b"\n")
        content = content.replace(b"\r\n", b"\n")
    if expected != content:
        raise ValueError(f"Archive differs from the committed source: {name}")


def inspect(wheel, source, portable):
    assert wheel.name == f"{DIST_STEM}-{__version__}-py3-none-any.whl"
    assert source.name == f"{DIST_STEM}-{__version__}.tar.gz"
    tracked = set(subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", "HEAD"], text=True,
    ).splitlines())
    modules = {name for name in tracked if name.startswith(PACKAGE_PATHS)}
    with ZipFile(wheel) as archive:
        safe_names(archive.namelist())
        assert archive.testzip() is None
        files = set(archive.namelist())
        identity, = (name for name in files if name.endswith(".dist-info/METADATA"))
        inspect_metadata(archive.read(identity))
        assert {name for name in files if name.startswith(PACKAGE_PATHS)} == modules
        assert not [name for name in files - modules if ".dist-info/" not in name]
        for name in modules:
            compare_commit(name, archive.read(name))

    with tarfile.open(source) as archive:
        safe_names(archive.getnames())
        with archive.extractfile(f"{DIST_STEM}-{__version__}/PKG-INFO") as identity:
            inspect_metadata(identity.read())
        included = set()
        for member in archive.getmembers():
            if member.isdir():
                continue
            assert member.isfile(), member.name
            _, name = member.name.split("/", 1)
            if name in tracked:
                content = archive.extractfile(member)
                assert content is not None
                with content:
                    compare_commit(name, content.read())
                included.add(name)
            elif name not in {"PKG-INFO", "setup.cfg"}:
                assert name.startswith(f"{DIST_STEM}.egg-info/"), name
        assert modules <= included and {"LICENSE", "README.md", "SECURITY.md"} <= included

    with ZipFile(portable) as archive:
        safe_names(archive.namelist())
        assert archive.testzip() is None
        names = set(archive.namelist())
        for suffix in (EXECUTABLE_NAME, "notices/LICENSE", "notices/CPython-LICENSE.txt",
                       "notices/THIRD_PARTY_NOTICES.md"):
            assert sum(name == suffix or name.endswith("/" + suffix) for name in names) == 1, suffix
        for package, metadata, licenses in (
            ("openpyxl", "openpyxl", ("LICENCE.rst",)),
            ("et-xmlfile", "et_xmlfile", ("LICENCE.rst", "LICENCE.python")),
            ("packaging", "packaging", ("licenses/LICENSE.APACHE", "licenses/LICENSE.BSD")),
        ):
            prefix = f"notices/{package}-{version(package)}/{metadata}-{version(package)}.dist-info/"
            for license_file in licenses:
                assert prefix + license_file in names, prefix + license_file
        assert not any(path.startswith("notices/") and Path(path).suffix in {".py", ".pyc"} for path in names)
        print(f"Windows native archive contains {len(names)} reviewed entries and required license files")
    print(f"Wheel and source archive match all {len(modules)} committed application modules")
    print(f"Package metadata verified for {__version__}, author {AUTHOR}, maintainer {MAINTAINER}, license {LICENSE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("portable", type=Path)
    args = parser.parse_args()
    inspect(args.wheel, args.source, args.portable)
