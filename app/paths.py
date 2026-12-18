import os
import sys
import ctypes
import uuid
from pathlib import Path


def root():
    if sys.platform=='darwin' and getattr(sys,'frozen',False):return Path(sys._MEIPASS)
    return Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent.parent


def data_dir():
    default = (known_folder('localappdata') / 'Horizonte Downloader 0.9'
               if getattr(sys, 'frozen', False) else root() / 'data')
    if sys.platform == 'darwin':
        from .version import DATA_NAMESPACE
        default = known_folder('localappdata') / DATA_NAMESPACE
    elif os.name == 'nt' and getattr(sys, 'frozen', False) and os.environ.get('HORIZONTE_SHARED_BUILD') != '0':
        # 1.0.6.1 for Windows (shared code): its own folder, never the RC6 one ('Horizonte Downloader 0.9').
        from .version import WINDOWS_DATA_NAMESPACE
        default = known_folder('localappdata') / WINDOWS_DATA_NAMESPACE
    path = Path(os.environ.get('DOWNLOADER_DATA', default))
    path.mkdir(parents=True, exist_ok=True)
    return path


def known_folder(name):
    """Use Windows Known Folders, including redirected Downloads/AppData."""
    ids = {'downloads': '374DE290-123F-4565-9164-39C4925E467B',
           'localappdata': 'F1B32785-6FBA-4FCF-9D55-7B8E7F157091'}
    if os.name == 'nt':
        guid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(ids[name]).bytes_le)
        value = ctypes.c_void_p()
        shell = ctypes.WinDLL('shell32', use_last_error=True)
        ole = ctypes.WinDLL('ole32', use_last_error=True)
        shell.SHGetKnownFolderPath.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
                                             ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        shell.SHGetKnownFolderPath.restype = ctypes.c_long
        ole.CoTaskMemFree.argtypes = [ctypes.c_void_p]
        result = shell.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(value))
        if result == 0:
            try: return Path(ctypes.wstring_at(value))
            finally: ole.CoTaskMemFree(value)
        raise OSError(f'Não foi possível localizar a pasta Windows {name}: {result:#x}')
    if sys.platform == 'darwin':
        return Path.home() / ('Downloads' if name == 'downloads' else 'Library/Application Support')
    return (Path.home() / 'Downloads' if name == 'downloads'
            else Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')))


def default_download_dir():
    if getattr(sys, 'frozen', False) or sys.platform == 'darwin':
        return known_folder('downloads') / 'Horizonte Downloader'
    return root() / 'downloads'


def app_icon():
    # v1.0.3: on macOS Qt turns the window icon into the Dock icon while the app runs; the Windows .ico
    # (256 px, edge to edge) looked blurry and larger than other apps. Use the 1024 px icon drawn on
    # Apple's grid (tools/macos/make_macos_icon.py), the same one the bundle's .icns is made from.
    assets = Path(getattr(sys, '_MEIPASS', root())) / 'assets'
    if sys.platform == 'darwin' and (assets / 'horizonte-macos.png').is_file():
        return assets / 'horizonte-macos.png'
    return assets / 'horizonte.ico'


def media_tools():
    import shutil
    bundle = Path(getattr(sys, '_MEIPASS', root()))
    candidates = [root() / 'bin', bundle / 'bin']
    names = ('ffmpeg.exe', 'ffprobe.exe') if os.name == 'nt' else ('ffmpeg', 'ffprobe')
    for directory in candidates:
        if all((directory / name).is_file() for name in names):
            return tuple(str(directory / name) for name in names)
    ffmpeg, ffprobe = shutil.which('ffmpeg'), shutil.which('ffprobe')
    if ffmpeg and ffprobe:
        return ffmpeg, ffprobe
    if sys.platform == 'darwin':
        directory = Path('/opt/homebrew/bin')
        if all((directory / name).is_file() for name in names):
            return tuple(str(directory / name) for name in names)
        raise RuntimeError('FFmpeg/ffprobe não encontrados no ambiente macOS.')
    raise RuntimeError('FFmpeg/ffprobe não encontrados. Execute Preparar e abrir.cmd.')

