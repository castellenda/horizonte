"""Temporary own-host registration; always restore previous registrations.

Runs only owned-loopback GUI tests in fresh browser profiles. Never touches the
normal application's queue/history or installs into personal browser profiles.
"""
import json,subprocess,sys,winreg,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from companion.install import PREFIXES,register
from companion.protocol import HOST_NAME
base=ROOT/'data/companion-0.9.2';base.mkdir(exist_ok=True)
host=ROOT/'dist/HorizonteDownloader-0.9.2/companion'
expected=str(host/(HOST_NAME+'.json'))
original={};results={}
for prefix in PREFIXES:
    key=prefix+'\\NativeMessagingHosts\\'+HOST_NAME
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as handle:original[key]=winreg.QueryValueEx(handle,'')
    except FileNotFoundError:original[key]=None
(base/'host-registration-before.json').write_text(json.dumps(original,indent=2),encoding='utf-8')
try:
    register(host)
    browsers=dict(brave='C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe',edge='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',chrome='C:/Program Files/Google/Chrome/Application/chrome.exe')
    for label,browser in browsers.items():
        if len(sys.argv)>1 and label!=sys.argv[1]:continue
        if not Path(browser).is_file():results[label]=dict(executed=False,reason='Browser not installed at known path');continue
        args=[shutil.which('node'),str(ROOT/'tools/validate_companion_browser_092.mjs'),browser]
        if label!='brave':args+=['--smoke','--no-popup']
        if '--manual-extension' in sys.argv:args+=['--manual-extension']
        with (base/(label+'-integration.log')).open('w',encoding='utf-8') as log:
            run=subprocess.run(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=600 if '--manual-extension' in sys.argv else 300)
        results[label]=dict(executed=True,returncode=run.returncode)
finally:
    restored={}
    for key,previous in original.items():
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as handle:current=winreg.QueryValueEx(handle,'')[0]
        if current!=expected:raise RuntimeError('Concurrent host registration changed; refusing to overwrite it')
        if previous:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_SET_VALUE) as handle:winreg.SetValueEx(handle,'',0,previous[1],previous[0])
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as handle:assert winreg.QueryValueEx(handle,'')==tuple(previous)
        else:winreg.DeleteKey(winreg.HKEY_CURRENT_USER,key)
        restored[key]=True
    (base/('browser-summary'+('-'+sys.argv[1] if len(sys.argv)>1 else '')+'.json')).write_text(json.dumps(dict(results=results,registrations_restored=restored),indent=2),encoding='utf-8')
print(json.dumps(results))
