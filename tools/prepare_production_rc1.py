"""Production payload curation; only the NEW RC directory may be changed."""
import os,json,py_compile,shutil,hashlib,importlib.metadata as md
from pathlib import Path
R=Path(__file__).resolve().parents[1]
A=(R/'dist/HorizonteDownloader-1.0.0-rc5').resolve();BASE=(R/'dist/HorizonteDownloader-0.9.12.4').resolve()
assert A!=BASE and A.name=='HorizonteDownloader-1.0.0-rc5'
assert not (A/'production-payload.json').exists(),'RC payload was already finalized'
(A/'installation.json').write_text(json.dumps(dict(schema=1,version='1.0.0-rc5',data_namespace='Horizonte Downloader 1.0',channel='release-candidate'),indent=2),encoding='utf-8')
runtime=A/'advanced-runtime'
removed=[]
# Compile only application-owned runtime modules; vendor Python sources are required runtime libraries.
for folder in ('app','experiments/diarization095'):
 for p in list((runtime/folder).glob('*.py')):
  if 'check' not in p.stem:
   py_compile.compile(str(p),cfile=str(p.with_suffix('.pyc')),dfile=p.relative_to(runtime).as_posix(),doraise=True)
  removed.append(p.relative_to(A).as_posix());p.unlink()
p=runtime/'experiments/__init__.py';py_compile.compile(str(p),cfile=str(p.with_suffix('.pyc')),dfile='experiments/__init__.py',doraise=True);p.unlink()
# Immutable DLLs are linked to the verified baseline, never modified in place.
for home in ('asr-python','advanced-python'):
 for dll in ('msvcp140.dll','vcruntime140.dll','vcruntime140_1.dll'):
  p=runtime/home/dll
  if not p.exists():os.link(A/'_internal'/dll,p)
# Exact staged inventory, no traversal into reparse points or old releases.
for root,dirs,files in os.walk(runtime,topdown=False):
 root=Path(root)
 for name in files:
  p=root/name;parts=p.relative_to(runtime).parts
  dev=any(x in ('__pycache__','.cache','tests','test','turtledemo','idlelib') for x in parts)
  dev=dev or any(x in ('pip','PyInstaller','_pyinstaller_hooks_contrib','pefile.py','peutils.py','altgraph') or x.startswith(('pip-','pyinstaller-','pyinstaller_hooks_contrib-','altgraph-','pefile-')) for x in parts)
  if dev:
   assert p.is_relative_to(A) and not p.is_symlink();removed.append(p.relative_to(A).as_posix());p.unlink()
 for name in dirs:
  p=root/name
  if p.is_dir() and not any(p.iterdir()):p.rmdir()
# No QA namespace in shipped companion or startup.
assert json.loads((A/'companion/host_config.json').read_text())=={'application':'../HorizonteDownloader-1.0.0.5.exe'}
assert 'qa' not in (A/'companion/extension/native-target.js').read_text().lower()
licenses=A/'licenses';shutil.copytree(R/'installer/licenses',licenses)
# Collect notices and exact declared versions from BOTH bundled environments.
components=[]
for envname in ('asr-python','advanced-python'):
 site=runtime/envname/'Lib/site-packages'
 for dist in md.distributions(path=[str(site)]):
  name=dist.metadata.get('Name','unknown');ver=dist.version;dest=licenses/'runtime'/envname/(name+'-'+ver)
  notices=[]
  for relative in dist.files or []:
   parts=Path(relative).parts
   if any(n.lower().startswith(('license','copying','notice','copyright')) for n in parts):
    source=Path(dist.locate_file(relative))
    if source.is_file() and source.resolve().is_relative_to(site.resolve()):
     target=dest/Path(relative).name;target.parent.mkdir(parents=True,exist_ok=True)
     # Preserve collisions from differing notices under distinct relative names.
     if target.exists():target=dest/str(relative).replace('/','_').replace('\\','_')
     shutil.copy2(source,target);notices.append(str(target.relative_to(licenses)))
  components.append(dict(name=name,version=ver,environment=envname,license=dist.metadata.get('License-Expression') or dist.metadata.get('License'),notices=notices))
shutil.copytree(R/'third-party',licenses/'upstream',dirs_exist_ok=True)
(A/'licenses/components.json').write_text(json.dumps(components,ensure_ascii=False,indent=2),encoding='utf-8')
(A/'licenses/MODELS.md').write_text('''# Modelos incluídos (inalterados)
- Whisper large-v3-turbo, OpenAI / conversão mobiuslabsgmbh: MIT. Revisão e hashes: advanced-runtime/models/model-manifest.json.
- Alinhamento wav2vec2-large-xlsr-53-portuguese, Jonatas Grosman: Apache-2.0. Model card original junto ao modelo.
- pyannote speaker-diarization-community-1, equipe pyannote: CC-BY-4.0, revisão 3533c8cf8e369892e6b79ff1bf80f7b0286a54ee. Sem alterações nos pesos. https://huggingface.co/pyannote/speaker-diarization-community-1
- Tokenização NLTK Punkt: avisos upstream incluídos; dados offline preservados.

Esta é uma RC para avaliação local. Fontes correspondentes de FFmpeg/Qt e revisão final das condições NVIDIA/terceiros ainda são pendências antes de redistribuição a terceiros. Textos e inventário acompanham o pacote; este aviso não substitui obrigações das licenças.
''',encoding='utf-8')
# Remove inherited development-only note link; replace with production notices as a NEW file.
p=A/'_internal/THIRD-PARTY.md'
if p.exists():p.unlink()
(A/'THIRD-PARTY.md').write_text((A/'licenses/MODELS.md').read_text(encoding='utf-8'),encoding='utf-8')
(A/'production-payload.json').write_text(json.dumps(dict(version='1.0.0-rc5',base='0.9.12.4',project_sources='sourceless bytecode only; vendor runtime Python libraries retained',qa_removed=True,excluded_count=len(removed),credential_files_included=False),indent=2),encoding='utf-8')
critical=['app/advanced_engine.pyc','experiments/diarization095/pipeline.pyc','asr-python/python.exe','advanced-python/python.exe','data/diarization-095/models/community-1/config.yaml']
(A/'advanced-runtime-manifest.json').write_text(json.dumps(dict(version='1.0.0-rc5',layout='standalone-python-sourceless-project-runtime',workspace_required=False,critical_sha256={p:hashlib.sha256((runtime/p).read_bytes()).hexdigest() for p in critical}),indent=2),encoding='utf-8')
(R/'data/rc5-curation.json').write_text(json.dumps(dict(removed=removed,components=len(components)),indent=2),encoding='utf-8')
print(json.dumps(dict(application=str(A),removed_development_files=len(removed),components=len(components))))
