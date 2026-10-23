from pathlib import Path
import json,hashlib,subprocess,winreg,os
r=Path.cwd();a=(r/'dist/HorizonteDownloader-0.9.12.4').resolve();o=a/'validation'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
logs=[]
for p in (o/'guard-logs').glob('*.json'):
 v=json.loads(p.read_text(encoding='utf-8'));paths=[v.get('executable',''),v.get('base_prefix','')]+v.get('paths',[])+v.get('dlls',[])+list(v.get('modules',{}).values())
 bad=[s for s in paths if s and (str(r).lower() in s.lower() or '\\.codex\\' in s.lower())]
 logs.append(dict(file=p.name,executable=v['executable'],base_prefix=v['base_prefix'],developer_paths=bad,blocked=v['blocked']))
controllers=[v for v in logs if not Path(v['executable']).is_relative_to(a)]
logs=[v for v in logs if Path(v['executable']).is_relative_to(a)]
assert logs and not any(v['developer_paths'] for v in logs),[v for v in logs if v['developer_paths']]
previous=json.loads((o/'registry-before.json').read_text())
for k,v in previous.items():
 pre,view,name=k.split('|')
 with winreg.OpenKey(winreg.HKEY_CURRENT_USER,pre+'\\NativeMessagingHosts\\'+name,0,winreg.KEY_READ|int(view)) as key:assert winreg.QueryValueEx(key,'')[0]==v,k
old={'dist/HorizonteDownloader-0.9.12/HorizonteDownloader-0.9.12.exe':'cca5cd606c3408bd2e050458aa2f07572eec656905ceda19d115aa4f707b27a4','dist/HorizonteDownloader-0.9.12.2-final/HorizonteDownloader-0.9.12.2.exe':'e61e5b3716f4a652ed29931d3479a537ca11443c84bd0b5d588d5bfc1e6feef2'}
for p,h in old.items():assert sha(r/p)==h,p
unchanged=[]
for p in ['app/review_audio.py','app/review_player.py','app/transcription.py','app/advanced_engine.py']:
 baseline=subprocess.check_output(['git','show','v0.9.12.2-candidate:'+p],cwd=r);assert (r/p).read_bytes()==baseline;unchanged.append(p)
for p in (a/'companion/extension').iterdir():
 if p.name not in ('manifest.json','native-target.js'):
  baseline=subprocess.check_output(['git','show','v0.9.12.3-companion-candidate:companion/extension/'+p.name],cwd=r)
  assert p.read_bytes()==baseline,p;unchanged.append('companion/extension/'+p.name)
manifest=json.loads((a/'advanced-runtime-manifest.json').read_text())
# Final audit records the added tokenizer, code copies and exact runtime inventory.
runtime=a/'advanced-runtime';files=[p for p in runtime.rglob('*') if p.is_file() and '__pycache__' not in p.parts and not ('tmp' in p.relative_to(runtime).parts)]
manifest.update(files=len(files),logical_bytes=sum(p.stat().st_size for p in files),nltk_offline_included=True)
manifest['critical_sha256']['data/diarization-095/cache/nltk/tokenizers/punkt_tab.zip']=sha(runtime/'data/diarization-095/cache/nltk/tokenizers/punkt_tab.zip')
for p,h in manifest['critical_sha256'].items():assert sha(runtime/p)==h,p
assert not [p for p in runtime.rglob('*') if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction())]
(a/'advanced-runtime-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
report=dict(passed=True,guarded_processes=len(logs),developer_dependency_found=False,guarded_process_audits=logs,test_controllers_outside_candidate=controllers,
 old_registrations_unchanged=len(previous),original_executables_unchanged=old,unchanged_product_files=unchanged,
 installation_relative_marker=json.loads((a/'advanced-runtime.json').read_text()),runtime_has_junctions=False,
 executable_sha256=sha(a/'HorizonteDownloader-0.9.12.4.exe'))
(o/'integrity.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ('guarded_process_audits','unchanged_product_files','original_executables_unchanged')}))
