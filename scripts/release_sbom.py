"""Write a CycloneDX inventory for one exact Kezunor native build."""
import argparse
from collections import deque
from hashlib import sha256
from importlib.metadata import distribution
import json
import platform
from pathlib import Path
import re
import subprocess
import tkinter
from uuid import NAMESPACE_URL, uuid5

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from build_native import included_distributions, native_build_stem
from filelocator.identity import DISTRIBUTION_NAME, GIT_TAG, LICENSE, PRODUCT_DISPLAY, PRODUCT_NAME, PROJECT_URL, __version__


def pypi_component(package):
    slug = canonicalize_name(package.metadata["Name"])
    purl = f"pkg:pypi/{slug}@{package.version}"
    component = {"type": "library", "bom-ref": purl, "name": package.metadata["Name"],
                 "version": package.version, "purl": purl}
    if license_expression := package.metadata.get("License-Expression"):
        component["licenses"] = [{"expression": license_expression}]
    return component


def named_component(name, version, license_id=None):
    component = {"type": "library", "bom-ref": f"{name}@{version}", "name": name, "version": version}
    if license_id:
        component["licenses"] = [{"license": {"id": license_id}}]
    return component


def python_dependencies(application, bundled, extras):
    """Resolve active installed requirements, including transitively requested extras."""
    application_key = canonicalize_name(application.metadata["Name"])
    packages = {application_key: application, **bundled}
    active = {key: set() for key in packages}
    edges = {key: set() for key in packages}
    pending = deque((key, "") for key in packages)
    pending.extend((application_key, extra) for extra in extras)
    while pending:
        key, extra = pending.popleft()
        if extra in active[key]:
            continue
        active[key].add(extra)
        for requirement in map(Requirement, packages[key].requires or ()):
            if requirement.marker and not requirement.marker.evaluate({"extra": extra}):
                continue
            dependency = canonicalize_name(requirement.name)
            if dependency not in bundled:
                raise ValueError(f"Active runtime dependency {requirement.name} is missing from the bundle")
            if not requirement.specifier.contains(bundled[dependency].version, prereleases=True):
                raise ValueError(f"Bundled version of {requirement.name} does not satisfy {requirement.specifier}")
            edges[key].add(dependency)
            pending.extend((dependency, requested) for requested in requirement.extras)
    return application_key, edges


def artifact_properties(paths):
    """Record final package digests without including local filesystem paths."""
    properties = []
    names = set()
    for path in sorted(paths, key=lambda entry: entry.name):
        name = path.name
        allowed = (f"{native_build_stem()}.zip", f"{native_build_stem()}.tar.gz",
                   f"{native_build_stem()}-setup.exe", f"{native_build_stem()}.msix")
        if name not in allowed or name in names or path.is_symlink() or not path.is_file():
            raise ValueError("Provide unique native release packages with their canonical filenames")
        with path.open("rb") as artifact:
            digest = sha256()
            for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
                digest.update(chunk)
        properties.append({"name": f"filelocator:artifact-sha256:{name}", "value": digest.hexdigest()})
        names.add(name)
    return properties


def inventory(commit, artifacts=()):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("A full lowercase Git commit SHA is required")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if head != commit or subprocess.check_output(["git", "status", "--porcelain"], text=True).strip():
        raise ValueError("Run the build from the clean requested commit")
    runtime = tkinter.Tk()
    try:
        runtime.withdraw()
        tcl_version = runtime.tk.eval("info patchlevel")
        tk_version = runtime.tk.getvar("tk_patchLevel")
    finally:
        runtime.destroy()
    included = included_distributions()
    bundled = {canonicalize_name(name): distribution(name) for name in included}
    python_components = {name: pypi_component(package) for name, package in bundled.items()}
    bootloader = pypi_component(distribution("pyinstaller"))
    bootloader["properties"] = [{"name": "filelocator:bundled-part", "value": "Native bootloader"}]
    from pypdfium2 import PDFIUM_INFO

    pdfium = named_component("PDFium", str(PDFIUM_INFO), "BSD-3-Clause")
    pdfium["externalReferences"] = [{"type": "vcs", "url": "https://pdfium.googlesource.com/pdfium/"}]
    native = {"PDFium": pdfium}
    if "pyside6-essentials" in bundled:
        from PySide6.QtCore import qVersion
        qt = named_component("Qt", qVersion(), "LGPL-3.0-only")
        qt["externalReferences"] = [{"type": "distribution", "url":
                                     f"https://download.qt.io/official_releases/qt/6.12/{qVersion()}/submodules/"}]
        native["Qt"] = qt
    native.update((component["name"], component) for component in [
        named_component("CPython", platform.python_version(), "Python-2.0"),
        named_component("Tcl", tcl_version, "TCL"),
        named_component("Tk", tk_version, "TCL"),
    ])
    if platform.system() == "Windows" and (not artifacts or any(path.suffix != ".msix" for path in artifacts)):
        native["NSIS (setup stub)"] = named_component("NSIS (setup stub)", "3.13", "Zlib")
    application = {"type": "application", "bom-ref": f"{PRODUCT_NAME}@{commit}", "name": PRODUCT_NAME,
                   "version": __version__, "licenses": [{"license": {"id": LICENSE}}],
                   "externalReferences": [{"type": "vcs", "url": f"{PROJECT_URL}/tree/{commit}"}]}
    platform_id = f"{platform.system()}-{platform.machine()}"
    serial = uuid5(NAMESPACE_URL, f"{PROJECT_URL}/{commit}/{platform_id}")
    extras = [extra for extra, package in (("ocr", "pillow"), ("drag", "tkinterdnd2"), ("qt", "pyside6-essentials"))
              if package in bundled]
    root, dependencies = python_dependencies(distribution(DISTRIBUTION_NAME), bundled, extras)
    references = {name: component["bom-ref"] for name, component in {**python_components, **native}.items()}
    references[root] = application["bom-ref"]
    references["bootloader"] = bootloader["bom-ref"]
    dependencies[root].update(("CPython", "Tk", "bootloader"))
    dependencies["pypdfium2"].add("PDFium")
    dependencies["tkinterdnd2"].add("Tk")
    dependencies["Tk"] = {"Tcl"}
    dependencies["Tcl"] = set()
    if "Qt" in native:
        dependencies["pyside6-essentials"].add("Qt")
    if "NSIS (setup stub)" in native:
        dependencies[root].add("NSIS (setup stub)")
    if any(path.suffix == ".msix" for path in artifacts):
        from build_msix import CRT_FILE_VERSION, CRT_REDIST_DIRECTORY

        name = "Microsoft Visual C++ Runtime"
        native[name] = named_component(name, CRT_FILE_VERSION)
        native[name]["externalReferences"] = [{
            "type": "license", "url": "https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution",
        }]
        native[name]["properties"] = [{"name": "filelocator:redist-directory", "value": CRT_REDIST_DIRECTORY}]
        references[name] = native[name]["bom-ref"]
        dependencies["CPython"] = {name}
        if "Qt" in native:
            dependencies.setdefault("Qt", set()).add(name)
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": serial.urn, "version": 1,
        "metadata": {"component": application, "properties": [
            {"name": "filelocator:source-commit", "value": commit},
            {"name": "filelocator:product-display", "value": PRODUCT_DISPLAY},
            {"name": "filelocator:release-tag", "value": GIT_TAG},
            {"name": "filelocator:platform", "value": f"{platform.system()} {platform.machine()}"},
            {"name": "filelocator:scope", "value": "Installed Python runtime requirements and known native relationships. Upstream embedded libraries and OS dependencies may be incomplete."},
            *artifact_properties(artifacts),
        ]},
        "components": [*python_components.values(), bootloader, *native.values()],
        "dependencies": [{"ref": references[name], "dependsOn": sorted(references[target] for target in targets)}
                         for name, targets in sorted(dependencies.items())],
        "compositions": [{"aggregate": "incomplete", "dependencies": [application["bom-ref"]]}],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--artifact", action="append", type=Path, default=[],
                        help="Bind a final native package by filename and SHA-256; may be repeated.")
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--output", type=Path)
    destination.add_argument("--output-directory", type=Path)
    args = parser.parse_args()
    sbom = inventory(args.commit, args.artifact)
    target = args.output if args.output else args.output_directory / f"SBOM-{native_build_stem()}.cdx.json"
    with target.open("x", encoding="utf-8") as output:
        json.dump(sbom, output, indent=2, ensure_ascii=False)
        output.write("\n")
