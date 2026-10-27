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
    parser=argparse.ArgumentParser();parser.add_argument('--register',action='store_true');parser.add_argument('--version',choices=('0.9.2','0.9.3','0.9.9','0.9.9.1','0.9.9.2','0.9.10','0.9.10.1','0.9.10.2','0.9.10.3','1.0.0.1','1.0.0.2','1.0.0.3','1.0.0.4','1.0.0.5','1.0.0.6'),default='0.9.3');args=parser.parse_args()
    output=ROOT/f'dist/companion-{args.version}';output.mkdir(parents=True,exist_ok=True)
    version_path=ROOT/f'build-native-host/host-version-{args.version}.txt';version_path.parent.mkdir(exist_ok=True)
    numbers=tuple(map(int,args.version.split('.')));numbers=numbers+(0,) if len(numbers)==3 else numbers
    version=(ROOT/'installer/version_info.txt').read_text(encoding='utf-8').replace('(0,8,2,2)',str(numbers).replace(' ','')).replace('(0,8,2,0)',str(numbers).replace(' ','')).replace('0.8.2.2','.'.join(map(str,numbers))).replace('0.8.2',args.version).replace(f'HorizonteDownloader-{args.version}.exe','HorizonteCompanionHost.exe')
    version_path.write_text(version,encoding='utf-8')
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--console','--noupx',
        '--name','HorizonteCompanionHost','--version-file',str(version_path),'--paths',str(ROOT),'--distpath',str(output),
        '--workpath',str(ROOT/'build-native-host'),'--specpath',str(ROOT/'build-native-host'),
        str(ROOT/'companion/host_entry.py')],cwd=ROOT,check=True)
    manifest=dict(name=HOST_NAME,description='Horizonte Downloader Companion',path=str(output/'HorizonteCompanionHost.exe'),
                  type='stdio',allowed_origins=['chrome-extension://'+EXTENSION_ID+'/'])
    path=output/(HOST_NAME+'.json');path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (output/'host_config.json').write_text(json.dumps(dict(application=f'../HorizonteDownloader-{args.version}/HorizonteDownloader-{args.version}.exe')),encoding='utf-8')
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
