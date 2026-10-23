"""Installed-only process configuration; never changes system environment."""
import json,os,re,sys
from pathlib import Path

def configure_environment(directory=None):
    if directory is None:
        if not getattr(sys,'frozen',False):return
        directory=Path(sys.executable).parent
    directory=Path(directory).resolve();marker=directory/'installation.json'
    if not marker.is_file():return
    config=json.loads(marker.read_text(encoding='utf-8'))
    namespace=config['data_namespace']
    if not re.fullmatch(r'AltHorizonte|Horizonte Downloader(?: 1\.0(?: RC1 Test)?)?',namespace):raise ValueError('Invalid installed data namespace')
    from .paths import known_folder
    os.environ.setdefault('DOWNLOADER_DATA',str(known_folder('localappdata')/namespace))
    # User data survive repair/uninstall; immutable resources remain in {app}.
    for key in ('PYTHONHOME','PYTHONPATH'):os.environ.pop(key,None)
    os.environ.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1')
    ca=directory/'_internal/certifi/cacert.pem'
    if ca.is_file():
        for key in ('SSL_CERT_FILE','REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE'):os.environ[key]=str(ca)
    windows=Path(os.environ.get('SystemRoot','C:/Windows'))
    os.environ['PATH']=os.pathsep.join(map(str,[directory/'_internal/bin',directory/'_internal/gpu-runtime',windows/'System32',windows]))
