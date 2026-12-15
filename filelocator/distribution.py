"""Read the current Windows package identity without network access."""
import ctypes
from functools import lru_cache
import sys


STORE_NAME = "AymanBounaouj.Kezunor"
STORE_PUBLISHER = "CN=B977AE43-FE47-4742-8947-CF28EAA3C5DA"
STORE_FAMILY = "AymanBounaouj.Kezunor_s2bdte1vsevj0"
STORE_ID = "9NXFVBZXWBR2"
STORE_VERSION = "1.0.6.0"
STORE_MIN_WINDOWS = "10.0.19041.0"
PACKAGE_CACHE_NAMESPACE = "Kezunor.Packaged"


@lru_cache(maxsize=1)
def package_family():
    if sys.platform != "win32":
        return ""
    function = ctypes.WinDLL("kernel32").GetCurrentPackageFamilyName
    function.argtypes = (ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_wchar))
    function.restype = ctypes.c_long
    length = ctypes.c_uint32()
    status = function(ctypes.byref(length), None)
    if status == 15700:  # APPMODEL_ERROR_NO_PACKAGE
        return ""
    if status == 122 and 1 <= length.value <= 256:  # ERROR_INSUFFICIENT_BUFFER
        name = ctypes.create_unicode_buffer(length.value)
        if function(ctypes.byref(length), name) == 0:
            return name.value
    # If identity cannot be determined, leave update management with Windows.
    return None


def distribution_channel():
    family = package_family()
    if family == STORE_FAMILY:
        return "store"
    return "desktop" if family == "" else "packaged"


def managed_updates():
    return distribution_channel() != "desktop"


def persistent_cache_allowed():
    return distribution_channel() == "desktop"
