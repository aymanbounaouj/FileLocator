"""Write a CycloneDX inventory for one exact FileLocator native build."""
import argparse
from importlib.metadata import distribution
import json
import platform
from pathlib import Path
import re
import subprocess
import tkinter
from uuid import NAMESPACE_URL, uuid5

from build_native import included_distributions, native_build_stem
from filelocator.identity import GIT_TAG, LICENSE, PRODUCT_DISPLAY, PRODUCT_NAME, PROJECT_URL, __version__


def pypi_component(name):
    package = distribution(name)
    slug = re.sub(r"[-_.]+", "-", package.metadata["Name"]).lower()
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


def inventory(commit):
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
    components = [pypi_component(name) for name in (*included, "pyinstaller")]
    from pypdfium2 import PDFIUM_INFO

    pdfium = named_component("PDFium", str(PDFIUM_INFO), "BSD-3-Clause")
    pdfium["externalReferences"] = [{"type": "vcs", "url": "https://pdfium.googlesource.com/pdfium/"}]
    components.append(pdfium)
    if "PySide6-Essentials" in included:
        from PySide6.QtCore import qVersion
        qt = named_component("Qt", qVersion(), "LGPL-3.0-only")
        qt["externalReferences"] = [{"type": "distribution", "url":
                                     f"https://download.qt.io/official_releases/qt/6.12/{qVersion()}/submodules/"}]
        components.append(qt)
    components.extend([
        named_component("CPython", platform.python_version(), "Python-2.0"),
        named_component("Tcl", tcl_version, "TCL"),
        named_component("Tk", tk_version, "TCL"),
    ])
    if platform.system() == "Windows":
        components.append(named_component("NSIS (setup stub)", "3.13", "Zlib"))
    application = {"type": "application", "bom-ref": f"{PRODUCT_NAME}@{commit}", "name": PRODUCT_NAME,
                   "version": __version__, "licenses": [{"license": {"id": LICENSE}}],
                   "externalReferences": [{"type": "vcs", "url": f"{PROJECT_URL}/tree/{commit}"}]}
    platform_id = f"{platform.system()}-{platform.machine()}"
    serial = uuid5(NAMESPACE_URL, f"{PROJECT_URL}/{commit}/{platform_id}")
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": serial.urn, "version": 1,
        "metadata": {"component": application, "properties": [
            {"name": "filelocator:source-commit", "value": commit},
            {"name": "filelocator:product-display", "value": PRODUCT_DISPLAY},
            {"name": "filelocator:release-tag", "value": GIT_TAG},
            {"name": "filelocator:platform", "value": f"{platform.system()} {platform.machine()}"},
            {"name": "filelocator:scope", "value": "Direct native release components and bundled Python distributions. Embedded native libraries are described in bundled upstream notices."},
        ]},
        "components": components,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--output", type=Path)
    destination.add_argument("--output-directory", type=Path)
    args = parser.parse_args()
    sbom = inventory(args.commit)
    target = args.output if args.output else args.output_directory / f"SBOM-{native_build_stem()}.cdx.json"
    with target.open("x", encoding="utf-8") as output:
        json.dump(sbom, output, indent=2, ensure_ascii=False)
        output.write("\n")
