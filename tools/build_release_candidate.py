"""Build installer from a fully enumerated, hashed, production-only payload."""
import json,os,hashlib,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];A=(R/'dist/HorizonteDownloader-1.0.0-rc5').resolve()
OUT=R.parent/'Builds-e-Instaladores/V1.0-Distribuicao/RC5';OUT.mkdir(parents=True,exist_ok=True)
assert not list(OUT.glob('*Setup*')),'Never overwrite an existing RC installer'
files=[p for p in A.rglob('*') if p.is_file() and not any(n in p.relative_to(A).parts for n in ('qa-state','validation','.git','.venv','__pycache__','.cache','tests','test','include')) and p.suffix.lower() not in ('.lib','.a','.pdb','.obj','.cpp','.h','.hpp','.c','.cmake')]
assert not [p for p in files if any(n in p.relative_to(A).parts for n in ('qa-state','validation','.git','.venv','__pycache__'))]
assert not list((A/'advanced-runtime/app').glob('*.py'))
assert not list((A/'advanced-runtime/experiments').rglob('*.py'))
assert 'com.horizonte.downloader"' in (A/'companion/extension/native-target.js').read_text()
# Deduplicate identical hardlinks by source path in Inno, preserving every destination.
canonical={};hashes={};inventory=[];entries=[]
for p in sorted(files):
 st=p.stat();identity=(st.st_dev,st.st_ino);src=canonical.setdefault(identity,p)
 if identity not in hashes:
  critical=p.suffix in ('.exe','.json','.pyc','.pem') and p.stat().st_size<50*1024*1024
  if critical:
   h=hashlib.sha256()
   with p.open('rb') as f:
    for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
   hashes[identity]=h.hexdigest()
  else:hashes[identity]=None
 rel=p.relative_to(A);dest='{app}'+('\\'+str(rel.parent) if str(rel.parent)!='.' else '')
 source_name=str(R/'p5'/src.relative_to(A))
 entries.append(f'Source: "{source_name}"; DestDir: "{dest}"; DestName: "{p.name}"; Flags: ignoreversion')
 inventory.append(dict(path=rel.as_posix(),bytes=st.st_size,sha256=hashes[identity]))
# The old advanced manifest described source modules; replace only our new RC metadata.
record=dict(version='1.0.0-rc5',files=len(files),logical_bytes=sum(p.stat().st_size for p in files),
 unique_source_files=len(canonical),unique_source_bytes=sum(p.stat().st_size for p in canonical.values()),files_sha256=inventory)
(R/'data/rc5-payload-manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
(R/'installer/payload-rc5.iss').write_text('\n'.join(entries)+'\n',encoding='utf-8-sig')
compiler=Path(os.environ['LOCALAPPDATA'])/'Programs/Inno Setup 6/ISCC.exe'
with (R/'build-installer-rc5.log').open('wb') as stream:
 process=subprocess.run([str(compiler),'/Qp','/DOutputRoot='+str(OUT),str(R/'installer/HorizonteDownloader-1.0.0-rc5.iss')],cwd=R/'installer',stdout=stream,stderr=subprocess.STDOUT)
print(json.dumps(dict(code=process.returncode,files=len(files),logical_bytes=record['logical_bytes'],deduplicated_bytes=record['unique_source_bytes'],output=str(OUT))))
raise SystemExit(process.returncode)
