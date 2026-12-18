"""v1.0.6.1: on macOS the window buttons (close / minimise / zoom) sit inside Horizonte's own top bar,
like ChatGPT's window, instead of in a separate grey title strip.

Done with the window's own AppKit settings (no extra library): transparent title bar, hidden title
text, content under the title bar, and an empty unified toolbar so the buttons are vertically centred
in a 52 px band. Any failure leaves the normal title bar (nothing else depends on this).
Turn it off with HORIZON_NATIVE_TITLEBAR=1."""
import ctypes
import ctypes.util
import os
import sys

BAND = 52          # height of the unified title band (the top bar uses the same height)
LEFT_ROOM = 84     # room for the three buttons at the left of the top bar
_FULL_SIZE_CONTENT = 1 << 15


def wanted():
    # v1.0.6.1: off by default - with the integrated bar Qt crashed while painting (QGraphicsOpacityEffect::draw).
    # Opt in with HORIZON_INTEGRATED_TITLEBAR=1 until it is rebuilt without the full-size content view.
    if sys.platform != 'darwin' or os.environ.get('HORIZON_INTEGRATED_TITLEBAR') != '1': return False
    from PySide6.QtGui import QGuiApplication
    return QGuiApplication.platformName() == 'cocoa'   # never under the offscreen platform (tests): no NSView there


def _runtime():
    lib = ctypes.cdll.LoadLibrary(ctypes.util.find_library('objc') or '/usr/lib/libobjc.A.dylib')
    lib.objc_getClass.restype = ctypes.c_void_p; lib.objc_getClass.argtypes = [ctypes.c_char_p]
    lib.sel_registerName.restype = ctypes.c_void_p; lib.sel_registerName.argtypes = [ctypes.c_char_p]
    return lib


def _send(lib, restype, target, selector, *args):
    """objc_msgSend with the exact prototype of the method (required on Apple silicon)."""
    prototype = ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *[kind for kind, _ in args])
    function = prototype(ctypes.cast(lib.objc_msgSend, ctypes.c_void_p).value)
    return function(target, lib.sel_registerName(selector), *[value for _, value in args])


def _responds(lib, target, selector):
    return bool(_send(lib, ctypes.c_bool, target, b'respondsToSelector:', (ctypes.c_void_p, lib.sel_registerName(selector))))


def integrate(widget):
    """Call once the window exists (after show). Returns True when the buttons are in the top bar."""
    if not wanted(): return False
    try:
        lib = _runtime()
        view = ctypes.c_void_p(int(widget.winId()))
        window = _send(lib, ctypes.c_void_p, view, b'window')
        if not window: return False
        _send(lib, None, window, b'setTitlebarAppearsTransparent:', (ctypes.c_bool, True))
        _send(lib, None, window, b'setTitleVisibility:', (ctypes.c_long, 1))          # NSWindowTitleHidden
        mask = _send(lib, ctypes.c_ulong, window, b'styleMask')
        _send(lib, None, window, b'setStyleMask:', (ctypes.c_ulong, mask | _FULL_SIZE_CONTENT))
        string = _send(lib, ctypes.c_void_p, lib.objc_getClass(b'NSString'), b'stringWithUTF8String:', (ctypes.c_char_p, b'HorizonteTitleBand'))
        toolbar = _send(lib, ctypes.c_void_p, _send(lib, ctypes.c_void_p, lib.objc_getClass(b'NSToolbar'), b'alloc'),
                        b'initWithIdentifier:', (ctypes.c_void_p, string))
        if _responds(lib, toolbar, b'setShowsBaselineSeparator:'):
            _send(lib, None, toolbar, b'setShowsBaselineSeparator:', (ctypes.c_bool, False))
        _send(lib, None, window, b'setToolbar:', (ctypes.c_void_p, toolbar))
        if _responds(lib, window, b'setToolbarStyle:'):
            _send(lib, None, window, b'setToolbarStyle:', (ctypes.c_long, 3))          # NSWindowToolbarStyleUnified
        if _responds(lib, window, b'setTitlebarSeparatorStyle:'):
            _send(lib, None, window, b'setTitlebarSeparatorStyle:', (ctypes.c_long, 1))  # none
        return True
    except Exception:
        return False
