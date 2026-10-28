"""Common yt-dlp options and offline packaged-dependency diagnostics."""
import importlib.metadata
import hashlib
import subprocess
import shutil
import sys
from pathlib import Path
from .paths import media_tools, root

YOUTUBE_AUTH_MESSAGE = ('O YouTube exige confirmação de acesso para esta conexão. '
                        'A operação foi interrompida. Verifique o vídeo no navegador ou tente novamente mais tarde. '
                        'Para transcrever, você pode usar um arquivo local obtido por um meio autorizado.')


def extraction_message(message):
    """Explain this specific platform refusal without suggesting credential import."""
    text = str(message)
    normalized = text.lower().replace('’', "'")
    if '[youtube]' in normalized and "sign in to confirm you're not a bot" in normalized:
        return YOUTUBE_AUTH_MESSAGE
    return text


def extraction_options():
    ffmpeg, _ = media_tools()
    # Let each native extractor request impersonation when needed. Do not force
    # a browser profile globally or import cookies/authentication from browsers.
    options = {'ffmpeg_location': str(Path(ffmpeg).parent), 'cachedir': False,
               'ignoreconfig': True, 'usenetrc': False}
    node = Path(getattr(sys, '_MEIPASS', root())) / 'bin' / 'node.exe'
    if sys.platform == 'darwin':
        candidates = [Path(getattr(sys, '_MEIPASS', root())) / 'bin' / 'node',
                      Path('/opt/homebrew/opt/node@24/bin/node')]
        if getattr(sys,'frozen',False): candidates=candidates[:1]
        available = None if getattr(sys,'frozen',False) else shutil.which('node')
        if available: candidates.append(Path(available))
        node = next((path for path in candidates if path.is_file()), node)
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
    from yt_dlp.version import __version__ as code_version
    from yt_dlp_ejs import version as ejs_version
    from yt_dlp_ejs.yt import solver
    from yt_dlp.extractor.youtube.jsc._builtin import vendor
    from curl_cffi import Curl, CurlOpt
    from curl_cffi.requests.impersonate import DEFAULT_CHROME
    versions = {name: importlib.metadata.version(name) for name in
                ('yt-dlp', 'yt-dlp-ejs', 'curl_cffi', 'cffi', 'certifi', 'PySide6-Essentials')}
    scripts = {name: hashlib.sha3_512(load().encode()).hexdigest() == vendor.HASHES['yt.solver.' + name + '.min.js']
               for name, load in (('core', solver.core), ('lib', solver.lib))}
    node = extraction_options().get('js_runtimes', {}).get('node', {}).get('path')
    if not node: raise RuntimeError('Runtime JavaScript Node ausente do pacote.')
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    version = subprocess.run([node, '--version'], capture_output=True, text=True, timeout=15, creationflags=flags)
    version.check_returncode()
    major = int(version.stdout.strip().lstrip('v').split('.')[0])
    permission = '--permission' if major >= 24 else '--experimental-permission'
    probe = subprocess.run([node, permission, '-'], input='console.log(JSON.stringify({ok: 6*7 === 42}))',
                           capture_output=True, text=True, timeout=15, creationflags=flags)
    probe.check_returncode()
    if '"ok":true' not in probe.stdout or major < 22 or not all(scripts.values()) or ejs_version != vendor.VERSION:
        raise RuntimeError('Runtime JavaScript ou componentes EJS incompatíveis com o yt-dlp incluído.')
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
            'yt_dlp_code_version': code_version, 'ejs_code_version': ejs_version,
            'ejs_expected_version': vendor.VERSION, 'ejs_scripts_match': scripts,
            'javascript': {'runtime': 'node', 'version': version.stdout.strip(), 'path': node,
                           'permission_probe_passed': True, 'youtube_challenge_tested': False},
            'native_impersonation_configured': True, 'media_tools': media_tools(),
            'network_impersonation_tested': False}
