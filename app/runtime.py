"""Common yt-dlp options and offline packaged-dependency diagnostics."""
import importlib.metadata
import sys
from pathlib import Path
from .paths import media_tools, root


def extraction_options():
    ffmpeg, _ = media_tools()
    # Let each native extractor request impersonation when needed. Do not force
    # a browser profile globally or import cookies/authentication from browsers.
    options = {'ffmpeg_location': str(Path(ffmpeg).parent), 'cachedir': False,
               'ignoreconfig': True, 'usenetrc': False}
    node = Path(getattr(sys, '_MEIPASS', root())) / 'bin' / 'node.exe'
    if node.is_file(): options['js_runtimes'] = {'node': {'path': str(node)}}
    return options


def select_entry(info, index=None, expected_id=None):
    if index is None: return info
    if not info: raise ValueError('O vídeo selecionado está indisponível.')
    if info.get('entries') is not None:
        entries = [entry for entry in info['entries'] if entry]
        info = next((entry for entry in entries if entry.get('playlist_index') == index), None)
        if info is None and expected_id:
            info = next((entry for entry in entries if str(entry.get('id')) == str(expected_id)), None)
        if info is None and len(entries) == 1: info = entries[0]
        if info is None: raise ValueError('O extrator não retornou o vídeo selecionado da publicação.')
    if expected_id and str(info.get('id')) != str(expected_id):
        raise ValueError('O extrator retornou outro item; o download foi interrompido para evitar duplicação.')
    return info


def diagnostics():
    from yt_dlp import YoutubeDL
    from curl_cffi import Curl, CurlOpt
    from curl_cffi.requests.impersonate import DEFAULT_CHROME
    versions = {name: importlib.metadata.version(name) for name in
                ('yt-dlp', 'curl_cffi', 'cffi', 'certifi', 'PySide6-Essentials')}
    # Exercise the native extension and a browser fingerprint without network.
    curl = Curl()
    try:
        curl.setopt(CurlOpt.URL, b'https://example.org/')
        native_result = curl.impersonate(DEFAULT_CHROME)
        if native_result != 0: raise RuntimeError('A biblioteca nativa de impersonação falhou.')
    finally:
        curl.close()
    with YoutubeDL(dict(extraction_options(), quiet=True)) as ydl:
        targets = [(str(target), handler) for target, handler in ydl._get_available_impersonate_targets()]
        if not targets: raise RuntimeError('O yt-dlp não encontrou alvos de impersonação no pacote.')
    return {'python': sys.version, 'frozen': bool(getattr(sys, 'frozen', False)),
            'versions': versions, 'impersonation_targets': targets,
            'native_impersonation_configured': True, 'media_tools': media_tools(),
            'network_impersonation_tested': False}
