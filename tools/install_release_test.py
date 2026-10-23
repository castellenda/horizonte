import os,json,subprocess,winreg,hashlib
from pathlib import Path
r=Path.cwd();o=r/'data/rc4-installed-tests';o.mkdir(exist_ok=True)
install=r.parent/'Builds-e-Instaladores/Teste-RC4';assert len(str(install))<=86
assert not install.exists(),'Test destination must be new'
def snapshot():
 values={}
 for prefix in ('Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge'):
  for view in (256,512):
   try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefix+'\\NativeMessagingHosts',0,winreg.KEY_READ|view) as key:
     for i in range(winreg.QueryInfoKey(key)[0]):
      n=winreg.EnumKey(key,i)
      with winreg.OpenKey(key,n) as sub:values[prefix+'|'+str(view)+'|'+n]=winreg.QueryValueEx(sub,'')[0]
   except FileNotFoundError:pass
 return values
before=snapshot();(o/'registry-before.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
setup=r.parent/'Builds-e-Instaladores/V1.0-Distribuicao/RC4/HorizonteDownloader-1.0.0-RC4-Setup.exe'
command=[str(setup),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/TASKS=', '/DIR='+str(install),'/LOG='+str(o/'install.log')]
p=subprocess.run(command,cwd=setup.parent,timeout=900)
assert snapshot()==before,'Existing Native Messaging registry changed'
result=dict(returncode=p.returncode,installed=str(install),existing_native_registry_preserved=True,companion_registration_skipped_to_preserve_developer=True)
(o/'installation.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result));assert p.returncode==0
