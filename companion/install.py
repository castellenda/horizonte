"""Own-host registration only, under HKCU; never changes browser policies."""
import json
from pathlib import Path
import sys
import winreg
from .identity import EXTENSION_ID
from .protocol import HOST_NAME
from .packaging import host_for_config

PREFIXES=('Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge')

def register(base=None,remove=False):
    base=Path(base or Path(sys.executable).parent).resolve()
    config=base/'host_config.json'
    name=host_for_config(json.loads(config.read_text(encoding='utf-8')) if config.is_file() else {})
    manifest=base/(name+'.json')
    if not remove:
        for prefix in PREFIXES:
            for view in (winreg.KEY_WOW64_32KEY,winreg.KEY_WOW64_64KEY):
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefix+'\\NativeMessagingHosts\\'+name,0,winreg.KEY_READ|view) as handle:previous=winreg.QueryValueEx(handle,'')[0]
                    if Path(previous).resolve()!=manifest:raise ValueError('HOST_ALREADY_REGISTERED')
                except FileNotFoundError:pass
        data=dict(name=name,description='Horizonte Downloader Companion',path=str(base/'HorizonteCompanionHost.exe'),
                  type='stdio',allowed_origins=['chrome-extension://'+EXTENSION_ID+'/'])
        if not Path(data['path']).is_file():raise ValueError('HOST_NOT_INSTALLED')
        manifest.write_text(json.dumps(data,indent=2),encoding='utf-8')
    for prefix in PREFIXES:
        key=prefix+'\\NativeMessagingHosts\\'+name
        for view in (winreg.KEY_WOW64_32KEY,winreg.KEY_WOW64_64KEY):
            if remove:
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_READ|view) as handle:current=winreg.QueryValueEx(handle,'')[0]
                    if Path(current).resolve()==manifest:winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER,key,view,0)
                except FileNotFoundError:pass
            else:
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_WRITE|view) as handle:
                    winreg.SetValueEx(handle,'',0,winreg.REG_SZ,str(manifest))
