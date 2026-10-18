import os
import sys
import ctypes
import uuid
from pathlib import Path


def root():
    return Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent.parent


def data_dir():
    default = (known_folder('localappdata') / 'Horizonte Downloader 0.9'
               if getattr(sys, 'frozen', False) else root() / 'data')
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
    return (Path.home() / 'Downloads' if name == 'downloads'
            else Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')))


def default_download_dir():
    if getattr(sys, 'frozen', False):
        return known_folder('downloads') / 'Horizonte Downloader'
    return root() / 'downloads'


def app_icon():
    return Path(getattr(sys, '_MEIPASS', root())) / 'assets' / 'horizonte.ico'


def media_tools():
    import shutil
    bundle = Path(getattr(sys, '_MEIPASS', root()))
    candidates = [root() / 'bin', bundle / 'bin']
    for directory in candidates:
        if all((directory / name).is_file() for name in ('ffmpeg.exe', 'ffprobe.exe')):
            return str(directory / 'ffmpeg.exe'), str(directory / 'ffprobe.exe')
    ffmpeg, ffprobe = shutil.which('ffmpeg'), shutil.which('ffprobe')
    if ffmpeg and ffprobe:
        return ffmpeg, ffprobe
    raise RuntimeError('FFmpeg/ffprobe não encontrados. Execute Preparar e abrir.cmd.')

