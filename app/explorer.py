"""Windows Shell selection and one bounded activation request, without keystrokes.

Uses the system Shell automation interface only to identify the exact folder
window. No third-party COM dependency or enumeration of browser contents.
"""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import uuid

class VariantData(c.Union):
    _fields_=[('number',c.c_longlong),('pointer',c.c_void_p),('record',c.c_void_p*2)]
class Variant(c.Structure):
    _anonymous_=('data',)
    _fields_=[('vt',w.WORD),('r1',w.WORD),('r2',w.WORD),('r3',w.WORD),('data',VariantData)]
class Params(c.Structure):
    _fields_=[('args',c.POINTER(Variant)),('named',c.c_void_p),('count',w.UINT),('named_count',w.UINT)]
class Guid(c.Structure):
    _fields_=[('data',c.c_ubyte*16)]
    def __init__(self,value):super().__init__((c.c_ubyte*16).from_buffer_copy(uuid.UUID(value).bytes_le))

def check(hr):
    if hr<0:raise OSError(f'Windows Shell HRESULT {hr & 0xffffffff:08x}')

class Dispatch:
    def __init__(self,pointer):self.pointer=c.c_void_p(pointer)
    def call(self,index,result,*types):
        table=c.cast(self.pointer,c.POINTER(c.POINTER(c.c_void_p))).contents
        return c.WINFUNCTYPE(result,c.c_void_p,*types)(table[index])
    def close(self):
        if self.pointer.value:self.call(2,w.ULONG)(self.pointer);self.pointer=c.c_void_p()
    def get(self,name,*arguments):
        empty=Guid('00000000-0000-0000-0000-000000000000');names=(w.LPCWSTR*1)(name);identity=c.c_long()
        check(self.call(5,c.c_long,c.POINTER(Guid),c.POINTER(w.LPCWSTR),w.UINT,w.DWORD,c.POINTER(c.c_long))(self.pointer,c.byref(empty),names,1,0,c.byref(identity)))
        args=(Variant*len(arguments))()
        for target,argument in zip(args,reversed(arguments)):target.vt=3;target.number=argument
        params=Params(args,None,len(arguments),0);value=Variant()
        check(self.call(6,c.c_long,c.c_long,c.POINTER(Guid),w.DWORD,w.WORD,c.POINTER(Params),c.POINTER(Variant),c.c_void_p,c.c_void_p)(self.pointer,identity,c.byref(empty),0,3,c.byref(params),c.byref(value),None,None))
        try:
            if value.vt==9:
                result=Dispatch(value.pointer);value.vt=0;return result
            if value.vt==8:return c.wstring_at(value.pointer) if value.pointer else ''
            if value.vt in (3,20):return int(value.number)
            return None
        finally:c.windll.oleaut32.VariantClear(c.byref(value))

def folder_window(folder):
    """Return only an Explorer window whose active folder matches exactly."""
    ole=c.windll.ole32;clsid=Guid('13709620-C279-11CE-A49E-444553540000');iid=Guid('00020400-0000-0000-C000-000000000046');pointer=c.c_void_p()
    check(ole.CoCreateInstance(c.byref(clsid),None,5,c.byref(iid),c.byref(pointer)))
    shell=Dispatch(pointer.value);windows=None
    try:
        windows=shell.get('Windows')
        for index in range(min(windows.get('Count'),100)):
            owned=[]
            try:
                window=windows.get('Item',index);owned.append(window)
                if not window:continue
                document=window.get('Document');owned.append(document)
                current=document.get('Folder');owned.append(current)
                item=current.get('Self');owned.append(item)
                if Path(item.get('Path')).resolve()==folder:return window.get('HWND')
            except (OSError,AttributeError,TypeError,ValueError):continue
            finally:
                for dispatch in reversed(owned):
                    if dispatch:dispatch.close()
        return None
    finally:
        if windows:windows.close()
        shell.close()

def activate(hwnd,user=None):
    if not hwnd:return dict(focused=False,attention=False)
    user=user or c.windll.user32
    if user.IsIconic(hwnd):user.ShowWindow(hwnd,9)  # SW_RESTORE
    user.SetForegroundWindow(hwnd)
    focused=user.GetForegroundWindow()==hwnd
    if not focused:
        class Flash(c.Structure):
            _fields_=[('size',w.UINT),('hwnd',w.HWND),('flags',w.DWORD),('count',w.UINT),('timeout',w.DWORD)]
        info=Flash(c.sizeof(Flash),hwnd,3,3,0);user.FlashWindowEx(c.byref(info))
    return dict(focused=focused,attention=not focused)

def reveal(path):
    path=Path(path).resolve()
    if not path.exists():raise FileNotFoundError(path)
    ole=c.windll.ole32;initialized=ole.CoInitialize(None)>=0
    shell=c.windll.shell32;pidl=c.c_void_p()
    shell.SHParseDisplayName.argtypes=[w.LPCWSTR,c.c_void_p,c.POINTER(c.c_void_p),w.DWORD,c.c_void_p]
    shell.SHOpenFolderAndSelectItems.argtypes=[c.c_void_p,w.UINT,c.c_void_p,w.DWORD]
    ole.CoTaskMemFree.argtypes=[c.c_void_p]
    try:
        # With cidl=0 the Shell opens the parent and selects the absolute item.
        # For a playlist folder select the folder itself in its parent.
        check(shell.SHParseDisplayName(str(path),None,c.byref(pidl),0,None))
        check(shell.SHOpenFolderAndSelectItems(pidl,0,None,0))
        try:hwnd=folder_window(path.parent)
        except OSError:hwnd=None
        user=c.windll.user32
        user.GetForegroundWindow.restype=w.HWND
        for name in ('IsIconic','ShowWindow','SetForegroundWindow'):
            getattr(user,name).argtypes=[w.HWND,w.INT] if name=='ShowWindow' else [w.HWND]
        return dict(opened=True,**activate(hwnd,user))
    finally:
        if pidl:ole.CoTaskMemFree(pidl)
        if initialized:ole.CoUninitialize()
