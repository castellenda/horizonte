"""Restore redirected worker pipes in a Windows GUI build without a console."""
import io
import os
import sys


def restore_worker_streams():
    if os.name != 'nt':
        return
    import ctypes
    import msvcrt
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetStdHandle.argtypes = [wintypes.DWORD]
    kernel.GetStdHandle.restype = wintypes.HANDLE
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.GetFileType.argtypes = [wintypes.HANDLE]
    kernel.DuplicateHandle.argtypes = [wintypes.HANDLE, wintypes.HANDLE, wintypes.HANDLE,
                                      ctypes.POINTER(wintypes.HANDLE), wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    for name, standard in (('stdout', -11), ('stderr', -12)):
        if getattr(sys, name) is not None:
            continue
        handle = kernel.GetStdHandle(standard & 0xffffffff)
        if not handle or kernel.GetFileType(handle) not in (1, 3):  # disk or pipe
            raise RuntimeError('O processo de download precisa de um canal de comunicação redirecionado: ' + name)
        duplicate = wintypes.HANDLE()
        process = kernel.GetCurrentProcess()
        if not kernel.DuplicateHandle(process, handle, process, ctypes.byref(duplicate), 0, False, 2):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            descriptor = msvcrt.open_osfhandle(duplicate.value, os.O_WRONLY | os.O_BINARY)
        except BaseException:
            kernel.CloseHandle(duplicate)
            raise
        stream = io.TextIOWrapper(io.FileIO(descriptor, mode='w'), encoding='utf-8', errors='replace', write_through=True)
        setattr(sys, name, stream)
