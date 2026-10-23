import os,sys,json,hashlib,subprocess,re
from pathlib import Path
R=Path(__file__).resolve().parents[1];I=R.parent/'Builds-e-Instaladores/Teste-RC4';A=(R/'dist/HorizonteDownloader-1.0.0-rc4').resolve();O=R/'data/rc4-installed-tests'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
manifest=json.loads((R/'data/rc4-payload-manifest.json').read_text(encoding='utf-8'));checked=0;hashed=0
for row in manifest['files_sha256']:
 p=I/row['path'];assert p.is_file() and p.stat().st_size==row['bytes'],row['path'];checked+=1
 if row['sha256']:assert sha(p)==row['sha256'],row['path'];hashed+=bool(row['sha256'])
model=json.loads((I/'advanced-runtime/models/model-manifest.json').read_text(encoding='utf-8'))
for file,row in model['files'].items():assert sha(I/'advanced-runtime/models/whisper-turbo'/file)==row['sha256'],file
for name in ('popup.css','popup.js','popup.html','background.js','source.js','messages.js'):
 assert sha(I/'companion/extension'/name)==sha(R/'dist/HorizonteDownloader-0.9.12.4/companion/extension'/name),name
build=json.loads((R/'build-source-manifest.json').read_text(encoding='utf-8'));assert all(sha(R/p)==digest for p,digest in build['source_files'].items())
assert sha(I/'HorizonteDownloader-1.0.0.4.exe')==build['exe_sha256']
baseline=json.loads(subprocess.check_output(['git','show','v0.9.12.4-candidate:CHECKPOINT.json'],cwd=R));assert sha(R/baseline['executable'])==baseline['executable_sha256']
for file in (I/'advanced-runtime.json',I/'companion/host_config.json',I/'installation.json'):
 assert str(R).lower() not in file.read_text(encoding='utf-8').lower()
files=[x['path'] for x in manifest['files_sha256']]
for name in files:
 assert not any(x in Path(name).parts for x in ('.git','.venv','qa-state','__pycache__'))
 assert not any(x.lower() in ('token','token.txt','.env','cookies.txt','credentials.json') for x in Path(name).parts),name
report=dict(passed=True,installed_inventory_files=checked,critical_hashes=hashed,whisper_files_verified=len(model['files']),application_sha256=build['exe_sha256'],baseline_09124_preserved=True,companion_visual_and_logic_assets_identical_to_09124=True,relative_configuration=True,frozen_source_hashes_match=True,project_qa_sources_removed=True)
(O/'payload-integrity.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
