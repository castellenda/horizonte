"""Build only the small stdlib native host and prepare its explicit manifest."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from companion.identity import EXTENSION_ID
from companion.protocol import HOST_NAME

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--register',action='store_true');args=parser.parse_args()
    output=ROOT/'dist/companion-0.9';output.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--console','--noupx',
        '--name','HorizonteCompanionHost','--paths',str(ROOT),'--distpath',str(output),
        '--workpath',str(ROOT/'build-native-host'),'--specpath',str(ROOT/'build-native-host'),
        str(ROOT/'companion/host_entry.py')],cwd=ROOT,check=True)
    manifest=dict(name=HOST_NAME,description='Horizonte Downloader Companion',path=str(output/'HorizonteCompanionHost.exe'),
                  type='stdio',allowed_origins=['chrome-extension://'+EXTENSION_ID+'/'])
    path=output/(HOST_NAME+'.json');path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (output/'host_config.json').write_text(json.dumps(dict(application='../HorizonteDownloader-0.9/HorizonteDownloader-0.9.exe')),encoding='utf-8')
    if args.register:
        import winreg
        for prefix in ('Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge'):
            key=prefix+'\\NativeMessagingHosts\\'+HOST_NAME
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as handle:
                    previous=winreg.QueryValueEx(handle,'')[0]
                    if Path(previous).resolve()!=path.resolve():raise RuntimeError('An existing host registration must not be replaced: '+key)
            except FileNotFoundError:pass
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_WRITE) as handle:
                winreg.SetValueEx(handle,'',0,winreg.REG_SZ,str(path))
    print(json.dumps(dict(host=str(output/'HorizonteCompanionHost.exe'),extension_id=EXTENSION_ID,registered=args.register)))

if __name__=='__main__':main()
