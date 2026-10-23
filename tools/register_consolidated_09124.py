import json,winreg,subprocess,sys
from pathlib import Path
r=Path.cwd();a=(r/'dist/HorizonteDownloader-0.9.12.4').resolve();out=a/'validation';name='com.horizonte.downloader.qa091224'
def snapshot():
 result={}
 for prefix in ['Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge']:
  for view in (256,512):
   try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefix+'\\NativeMessagingHosts',0,winreg.KEY_READ|view) as key:
     for i in range(winreg.QueryInfoKey(key)[0]):
      n=winreg.EnumKey(key,i)
      with winreg.OpenKey(key,n) as sub:result[prefix+'|'+str(view)+'|'+n]=winreg.QueryValueEx(sub,'')[0]
   except FileNotFoundError:pass
 return result
before=snapshot();assert not any(k.endswith('|'+name) for k in before),'Host number already in use'
(out/'registry-before.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
p=subprocess.run([sys.executable,'-B','tools/register_companion_qa.py',str(a),'--apply','--report',str(out/'registration.json')],capture_output=True)
assert p.returncode==0,p.stderr
now=snapshot();assert {k:v for k,v in now.items() if not k.endswith('|'+name)}==before
(out/'registry-after.json').write_text(json.dumps(now,indent=2),encoding='utf-8')
print('Registered only new QA host; all prior registrations preserved. Extension ID mngcnjnknimoicjclmkmmkphgekjpepb.')
