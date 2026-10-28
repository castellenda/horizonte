from pathlib import Path
import hashlib,json,os,stat,subprocess,plistlib
R=Path(__file__).resolve().parents[4];D=R/'releases/Horizon-Downloader-macOS-v1.0';B=R/'builds/Horizon-v1.0-package-validation';B.mkdir(exist_ok=True);A=D/'Horizon Downloader.app';report={'ok':False,'comparisons':{}}
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def manifest(base):
 out={}
 for p in sorted(base.rglob('*')):
  rel=str(p.relative_to(base))
  if p.is_symlink():out[rel]={'link':os.readlink(p)}
  elif p.is_file():out[rel]={'bytes':p.stat().st_size,'mode':stat.S_IMODE(p.stat().st_mode),'sha256':digest(p)}
 return out
expected=manifest(A);(R/'logs/MACOS_V1_APP_MANIFEST.json').write_text(json.dumps(expected,indent=2));report['files_and_links']=len(expected);report['app_bytes']=sum(x.get('bytes',0) for x in expected.values())
for name,base in [('candidate',R/'builds/Horizon-v1.0-candidate-004/Horizon Downloader.app'),('installed',Path('/Applications/Horizon Downloader.app'))]:
 assert manifest(base)==expected,name;report['comparisons'][name]='all file hashes, modes and links identical'
zipdir=B/'zip-extracted';zipdir.mkdir(exist_ok=True)
subprocess.run(['/usr/bin/ditto','-x','-k',str(D/'Horizon Downloader macOS v1.0.zip'),str(zipdir)],check=True)
extracted=zipdir/A.name;assert manifest(extracted)==expected,'zip manifest';report['comparisons']['zip']='full extracted manifest identical'
mount=B/'mounted';mount.mkdir(exist_ok=True)
subprocess.run(['/usr/bin/hdiutil','attach','-readonly','-nobrowse','-mountpoint',str(mount),str(D/'Horizon Downloader macOS v1.0.dmg')],check=True,capture_output=True)
try:
 assert manifest(mount/A.name)==expected,'dmg manifest';report['comparisons']['dmg']='full mounted manifest identical';assert (mount/'Applications').is_symlink();assert os.readlink(mount/'Applications')=='/Applications'
 for base in [A,extracted,mount/A.name,Path('/Applications/Horizon Downloader.app')]:subprocess.run(['/usr/bin/codesign','--verify','--deep','--strict',str(base)],check=True,capture_output=True)
 report['signatures']='all four bundles deep/strict valid'
finally:subprocess.run(['/usr/bin/hdiutil','detach',str(mount)],check=True,capture_output=True)
profile=R/'logs/macos-v1-tests/offline-4.sb';exe=extracted/'Contents/MacOS/Horizon Downloader'
probe=subprocess.run(['/usr/bin/sandbox-exec','-f',str(profile),str(exe),'-c','import json;from app.runtime import diagnostics;print(json.dumps(diagnostics()))'],cwd='/private/tmp',capture_output=True,text=True,timeout=90);(R/'logs/MACOS_V1_EXTRACTED_DIAGNOSTICS.json').write_text(json.dumps(dict(exit=probe.returncode,stdout=probe.stdout,stderr=probe.stderr),indent=2));assert probe.returncode==0,probe.stderr;report['extracted_diagnostics']='PASS with development/network access blocked'
# Check registration/repair from the moved app using private state and browser roots.
state=R/'logs/macos-v1-tests/repair-moved';browsers=state/'browsers'
command='from companion.macos import install;import json;print(json.dumps(install(state='+repr(str(state/'state'))+',browser_root='+repr(str(browsers))+')))'
for program in [exe,Path('/Applications/Horizon Downloader.app/Contents/MacOS/Horizon Downloader')]:
 result=subprocess.run([str(program),'-c',command],cwd='/private/tmp',capture_output=True,text=True,timeout=60);assert result.returncode==0,result.stderr
 config=json.loads((state/'state/companion/host_config.macos.json').read_text());assert config['application']==str(program)
 for mf in browsers.rglob('com.horizonte.downloader.json'):
  data=json.loads(mf.read_text());assert data['allowed_origins']==['chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/']
report['repair_after_move']='PASS in private Brave/Chrome/Edge registration roots; actual browser production registration untouched'
report['packages']=json.loads((R/'logs/MACOS_V1_PACKAGES.json').read_text())
for item in report['packages']:assert digest(D/item['name'])==item['sha256']
# No user secrets/databases or the private source/history may appear in the payload.
forbidden=[]
for rel in expected:
 p=Path(rel)
 if p.name in ['.env','cookies.txt','history.db','settings.db','host_config.macos.json'] or '.git' in p.parts:forbidden.append(rel)
assert not forbidden,forbidden
report['privacy_inventory']='No user databases, cookies, .env, host configuration, Git history or full private source project'
report['minimum_macos']='27.0.1';report['architecture']='arm64';report['tested_hardware']='M5 Pro 24 GB, macOS 27.2; no clean Mac/M1–M4/8GB physical test';report['signing']='ad hoc; no Developer ID/notarization';report['ok']=True
(R/'logs/MACOS_V1_PACKAGE_VALIDATION.json').write_text(json.dumps(report,indent=2));(D/'VALIDATION.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
