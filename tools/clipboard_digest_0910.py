"""Verify only the digest of a transcript freshly copied by the QA Companion."""
import ctypes as c,hashlib,json,time
user=c.windll.user32;kernel=c.windll.kernel32
user.GetClipboardData.restype=c.c_void_p
kernel.GlobalLock.restype=c.c_void_p;kernel.GlobalLock.argtypes=[c.c_void_p];kernel.GlobalUnlock.argtypes=[c.c_void_p]
for _ in range(30):
    if user.OpenClipboard(0):break
    time.sleep(.05)
else:raise OSError('Clipboard busy')
try:
    handle=user.GetClipboardData(13)
    if not handle:raise OSError('No copied Unicode text')
    pointer=kernel.GlobalLock(handle)
    if not pointer:raise OSError('Clipboard lock failed')
    try:text=c.wstring_at(pointer).replace('\r\n','\n')
    finally:kernel.GlobalUnlock(handle)
finally:user.CloseClipboard()
print(json.dumps(dict(sha256=hashlib.sha256(text.encode()).hexdigest(),characters=len(text))))
