"""Windows Job Object used to bound a parser subprocess and its descendants."""
import ctypes as ct
from ctypes import wintypes as wt


class _BasicLimits(ct.Structure):
    _fields_ = [
        ("process_cpu", ct.c_int64), ("job_cpu", ct.c_int64), ("flags", wt.DWORD),
        ("working_set_min", ct.c_size_t), ("working_set_max", ct.c_size_t), ("active", wt.DWORD),
        ("affinity", ct.c_size_t), ("priority", wt.DWORD), ("scheduling", wt.DWORD),
    ]


class _IoCounters(ct.Structure):
    _fields_ = [(name, ct.c_uint64) for name in (
        "read_operations", "write_operations", "other_operations", "read_bytes", "write_bytes", "other_bytes",
    )]


class _ExtendedLimits(ct.Structure):
    _fields_ = [
        ("basic", _BasicLimits), ("io", _IoCounters), ("process_memory", ct.c_size_t),
        ("job_memory", ct.c_size_t), ("peak_process", ct.c_size_t), ("peak_job", ct.c_size_t),
    ]


def attach_job(process_id, cap):
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ct.c_void_p, wt.LPCWSTR]
    kernel.CreateJobObjectW.restype = wt.HANDLE
    kernel.SetInformationJobObject.argtypes = [wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD]
    kernel.SetInformationJobObject.restype = wt.BOOL
    kernel.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    kernel.OpenProcess.restype = wt.HANDLE
    kernel.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    kernel.AssignProcessToJobObject.restype = wt.BOOL
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    kernel.CloseHandle.restype = wt.BOOL

    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ct.WinError(ct.get_last_error())
    try:
        limits = _ExtendedLimits()
        job_memory = 0x200
        kill_on_close = 0x2000
        active_processes = 0x8
        limits.basic.flags = job_memory | kill_on_close | active_processes
        limits.basic.active = 4
        limits.job_memory = cap
        if not kernel.SetInformationJobObject(job, 9, ct.byref(limits), ct.sizeof(limits)):
            raise ct.WinError(ct.get_last_error())
        # AssignProcessToJobObject requires PROCESS_SET_QUOTA and PROCESS_TERMINATE.
        process = kernel.OpenProcess(0x100 | 0x1, False, process_id)
        if not process:
            raise ct.WinError(ct.get_last_error())
        try:
            if not kernel.AssignProcessToJobObject(job, process):
                raise ct.WinError(ct.get_last_error())
        finally:
            kernel.CloseHandle(process)
    except BaseException:
        kernel.CloseHandle(job)
        raise
    return lambda: kernel.CloseHandle(job)
