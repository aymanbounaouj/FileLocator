"""Windows user-scoped Data Protection API for Store parser scratch records."""
import ctypes as ct
from ctypes import wintypes as wt
from functools import lru_cache


class _Blob(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("data", ct.POINTER(ct.c_ubyte))]


@lru_cache(maxsize=1)
def _functions():
    crypt = ct.WinDLL("crypt32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    for function in (crypt.CryptProtectData, crypt.CryptUnprotectData):
        function.argtypes = [
            ct.POINTER(_Blob), ct.c_void_p, ct.c_void_p, ct.c_void_p,
            ct.c_void_p, wt.DWORD, ct.POINTER(_Blob),
        ]
        function.restype = wt.BOOL
    kernel.LocalFree.argtypes = [ct.c_void_p]
    kernel.LocalFree.restype = ct.c_void_p
    return crypt.CryptProtectData, crypt.CryptUnprotectData, kernel.LocalFree


def _transform(data, *, decrypt):
    protect, unprotect, release = _functions()
    storage = (ct.c_ubyte * len(data)).from_buffer_copy(data)
    source = _Blob(len(data), storage)
    result = _Blob()
    function = unprotect if decrypt else protect
    if not function(ct.byref(source), None, None, None, None, 0x1, ct.byref(result)):
        raise OSError("Windows Data Protection could not transform a Store scratch record")
    try:
        return ct.string_at(result.data, result.size)
    finally:
        release(result.data)


def protect_bytes(data):
    return _transform(data, decrypt=False)


def unprotect_bytes(data):
    return _transform(data, decrypt=True)
