"""Test running a manually modified LGPL library in a separate writable copy."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import ctypes as ct
from ctypes import wintypes as win
import json
import os
import subprocess
import sys

import pefile

package, sdk, evidence = map(Path, sys.argv[1:4])
expected = sys.argv[4]
assert sha256(package.read_bytes()).hexdigest() == expected
with ZipFile(package) as ar:
    components=[]
    for name in sorted(ar.namelist()):
        if not name.startswith(("_internal/PySide6/", "_internal/shiboken6/")) or not name.endswith((".pyd", ".dll")):
            continue
        data=ar.read(name)
        pe=pefile.PE(data=data,fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                              pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
        def version(info):
            return ".".join(str(v) for v in (info.FileVersionMS >> 16, info.FileVersionMS & 65535,
                                              info.FileVersionLS >> 16, info.FileVersionLS & 65535))
        version_info = [version(x) for x in getattr(pe, "VS_FIXEDFILEINFO", [])]
        links=sorted(row.dll.decode("ascii") for row in getattr(pe,"DIRECTORY_ENTRY_IMPORT",[]))
        components.append({"package_member":name,"sha256":sha256(data).hexdigest(),
                           "file_versions":version_info,"imports":links})
    names=set(ar.namelist())
    for entry in ("notices/qt-licenses/LGPL-3.0-only.txt","notices/qt-licenses/GPL-3.0-only.txt",
                  "notices/docs/QT_DISTRIBUTION.md","notices/docs/QT_STORE_TERMS.md","notices/THIRD_PARTY_NOTICES.md"):
        assert entry in names
    notices = {name: sha256(ar.read(name)).hexdigest() for name in sorted(names)
               if name.startswith("notices/") and not name.endswith("/")}
    manifest=ET.fromstring(ar.read("AppxManifest.xml"))
    version=manifest.find("{http://schemas.microsoft.com/appx/manifest/foundation/windows10}Identity").get("Version")

kernel=ct.WinDLL("kernel32",use_last_error=True)
begin=kernel.BeginUpdateResourceW
begin.argtypes=(win.LPCWSTR, win.BOOL)
begin.restype=win.HANDLE
update=kernel.UpdateResourceW
update.argtypes=(win.HANDLE,ct.c_void_p,win.LPCWSTR,win.WORD,ct.c_void_p,win.DWORD)
update.restype=win.BOOL
end=kernel.EndUpdateResourceW
end.argtypes=(win.HANDLE,win.BOOL)
end.restype=win.BOOL

with TemporaryDirectory(prefix="kezunor-qt-review-", dir=evidence.parent) as scratch:
    area=Path(scratch)
    app=area/"writable"
    subprocess.run([str(sdk),"unpack","/p",str(package),"/d",str(app)],check=True,stdout=subprocess.DEVNULL,timeout=120)
    library=app/"_internal/PySide6/Qt6Core.dll"
    original=sha256(library.read_bytes()).hexdigest()
    marker=b"Kezunor LGPL writable-copy validation"
    data=ct.create_string_buffer(marker)
    handle=begin(str(library),False)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    if not update(handle,10,"KEZUNOR_LGPL_REVIEW",0,data,len(marker)):
        error=ct.get_last_error()
        end(handle,True)
        raise ct.WinError(error)
    if not end(handle,False):
        raise ct.WinError(ct.get_last_error())
    replacement=sha256(library.read_bytes()).hexdigest()
    assert original!=replacement

    fixtures=area/"fixtures"
    fixtures.mkdir()
    (fixtures/"sample.txt").write_text("portable marker\n",encoding="utf-8")
    output=area/"receipt.json"
    env=dict(os.environ,PATH=str(Path(os.environ["SystemRoot"])/"System32"),QT_QPA_PLATFORM="offscreen")
    for variable in ("PYTHONHOME","PYTHONPATH","VIRTUAL_ENV"):
        env.pop(variable,None)
    subprocess.run([str(app/"Kezunor.exe"),"--filelocator-desktop-smoke",str(fixtures),str(output)],
                   check=True,timeout=75,cwd=fixtures,env=env, stdout=subprocess.DEVNULL)
    result=json.loads(output.read_text(encoding="utf-8"))
    assert result["backend"]=="qt" and result["matches"]==1 and result["highlighting"] and result["distribution"]=="desktop"
    assert sha256(package.read_bytes()).hexdigest() == expected
    proof={"package_sha256":expected,"msix_package_version":version,"package_preserved":True,
           "qt4b_notice_files":True,"library_original_sha256":original,"review_modified_library_sha256":replacement,
           "writable_copy_smoke":result,"components":components,"included_notice_sha256":notices}
    evidence.write_text(json.dumps(proof,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"package_version":version,"package_preserved":True,
                      "qt_components":len(components),"modified_library_different":True,"qt_smoke":"PASS"}))
