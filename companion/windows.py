"""User-scoped Windows named-pipe transport; no listening network sockets."""
import ctypes
import hashlib
import sys
import os
import struct
from ctypes import wintypes as w
from .protocol import MAX_BYTES,encode
import json

def user_sid():
    if sys.platform == 'darwin':
        return 'uid:' + str(os.getuid())
    if os.name!='nt':raise OSError('Windows required')
    adv=ctypes.WinDLL('advapi32',use_last_error=True);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=w.HANDLE
    kernel.CloseHandle.argtypes=[w.HANDLE]
    kernel.LocalFree.argtypes=[ctypes.c_void_p];kernel.LocalFree.restype=ctypes.c_void_p
    adv.OpenProcessToken.argtypes=[w.HANDLE,w.DWORD,ctypes.POINTER(w.HANDLE)]
    adv.GetTokenInformation.argtypes=[w.HANDLE,w.DWORD,ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD)]
    token=w.HANDLE()
    if not adv.OpenProcessToken(kernel.GetCurrentProcess(),8,ctypes.byref(token)):raise ctypes.WinError(ctypes.get_last_error())
    try:
        length=w.DWORD();adv.GetTokenInformation(token,1,None,0,ctypes.byref(length))
        buf=ctypes.create_string_buffer(length.value)
        if not adv.GetTokenInformation(token,1,buf,length,ctypes.byref(length)):raise ctypes.WinError(ctypes.get_last_error())
        sid=ctypes.cast(buf,ctypes.POINTER(ctypes.c_void_p))[0];text=w.LPWSTR()
        adv.ConvertSidToStringSidW.argtypes=[ctypes.c_void_p,ctypes.POINTER(w.LPWSTR)]
        if not adv.ConvertSidToStringSidW(sid,ctypes.byref(text)):raise ctypes.WinError(ctypes.get_last_error())
        try:return text.value
        finally:kernel.LocalFree(ctypes.cast(text,ctypes.c_void_p))
    finally:kernel.CloseHandle(token)

def pipe_name():
    # An optional test namespace follows the application's isolated data folder.
    # 18/12: the shared 1.0.6.1 build scopes its pipe by its own data folder too (never RC6's pipe).
    if sys.platform == 'darwin' or os.environ.get('HORIZONTE_SHARED_BUILD') != '0':
        from app.paths import data_dir
        scope = user_sid() + '|' + str(data_dir().resolve())
    else:
        scope=user_sid()+'|'+os.environ.get('DOWNLOADER_DATA','Horizonte Downloader 0.9')
    return 'HorizonteCompanion-v1-'+hashlib.sha256(scope.encode()).hexdigest()[:32]

def exchange(message,timeout=5000):
    if sys.platform == 'darwin':
        from .macos_transport import exchange as local_exchange
        return local_exchange(message, timeout)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,ctypes.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
    kernel.CreateFileW.restype=w.HANDLE
    kernel.CloseHandle.argtypes=[w.HANDLE]
    kernel.WaitNamedPipeW.argtypes=[w.LPCWSTR,w.DWORD]
    kernel.WriteFile.argtypes=[w.HANDLE,ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD),ctypes.c_void_p]
    kernel.ReadFile.argtypes=[w.HANDLE,ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD),ctypes.c_void_p]
    kernel.PeekNamedPipe.argtypes=[w.HANDLE,ctypes.c_void_p,w.DWORD,ctypes.c_void_p,ctypes.POINTER(w.DWORD),ctypes.c_void_p]
    address='\\\\.\\pipe\\'+pipe_name()
    if not kernel.WaitNamedPipeW(address,timeout):raise OSError('APP_UNAVAILABLE')
    handle=kernel.CreateFileW(address,0xc0000000,0,None,3,0,None)
    if handle==ctypes.c_void_p(-1).value:raise OSError('APP_UNAVAILABLE')
    import time
    deadline=time.monotonic()+timeout/1000
    try:
        data=encode(message);written=w.DWORD()
        if not kernel.WriteFile(handle,data,len(data),ctypes.byref(written),None) or written.value!=len(data):raise OSError('IPC_WRITE')
        def read(length):
            result=bytearray()
            while len(result)<length:
                available=w.DWORD()
                if not kernel.PeekNamedPipe(handle,None,0,None,ctypes.byref(available),None):raise OSError('IPC_CLOSED')
                if not available.value:
                    if time.monotonic()>deadline:raise TimeoutError('IPC_TIMEOUT')
                    time.sleep(.01);continue
                count=min(length-len(result),available.value);buf=ctypes.create_string_buffer(count);got=w.DWORD()
                if not kernel.ReadFile(handle,buf,count,ctypes.byref(got),None):raise OSError('IPC_READ')
                result.extend(buf.raw[:got.value])
            return bytes(result)
        length=struct.unpack('<I',read(4))[0]
        if not 0<length<=MAX_BYTES:raise ValueError('MESSAGE_TOO_LARGE')
        return json.loads(read(length).decode('utf-8'))
    finally:kernel.CloseHandle(handle)
