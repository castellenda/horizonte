"""Collect exact installed license files; never claim source compliance from links alone."""
import hashlib,json,shutil,subprocess,sys,urllib.request
from pathlib import Path
from importlib.metadata import distribution
ROOT=Path(__file__).resolve().parent.parent
TARGET=ROOT/'installer'/'licenses'
LICENSE_URLS={
 'LGPL-3.0.txt':'https://www.gnu.org/licenses/lgpl-3.0.txt',
 'GPL-2.0.txt':'https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt',
}

def collect(fetch=False):
 TARGET.mkdir(parents=True,exist_ok=True)
 records=[]
 for name in ('yt-dlp','PySide6_Essentials','shiboken6','pyinstaller','curl_cffi','cffi','certifi','requests','urllib3','idna','charset-normalizer','mutagen','pycryptodomex','yt-dlp-ejs','faster-whisper','ctranslate2','av','onnxruntime','numpy','tokenizers','huggingface-hub','pyyaml','protobuf','flatbuffers','tqdm','hf-xet','filelock','fsspec','typing-extensions','colorama'):
  d=distribution(name); dest=TARGET/name; dest.mkdir(exist_ok=True)
  files=[]
  for f in d.files or []:
   rel=Path(str(f)); parts=[v.lower() for v in rel.parts]
   if '.dist-info' not in str(f): continue
   if 'licenses' in parts or rel.name.lower().startswith(('copying','license','notice','copyright')):
    src=Path(d.locate_file(f))
    if src.is_file():
     target=dest/rel.name; shutil.copy2(src,target); files.append(target.name)
  records.append({'name':name,'version':d.version,'declared_license':d.metadata.get('License-Expression') or d.metadata.get('License'),'copied_notices':files})
 python_license=Path(sys.base_prefix)/'LICENSE.txt'
 if not python_license.exists(): raise RuntimeError('Licença Python não encontrada.')
 shutil.copy2(python_license,TARGET/'Python-LICENSE.txt')
 shutil.copy2(ROOT/'third-party/ffmpeg/LICENSE.txt',TARGET/'GPL-3.0.txt')
 info=subprocess.run([str(ROOT/'bin/ffmpeg.exe'),'-version'],capture_output=True,text=True,check=True).stdout
 (TARGET/'FFmpeg-build.txt').write_text(info,encoding='utf-8')
 provenance=json.loads((ROOT/'bin/provenance.json').read_text())
 (TARGET/'FFmpeg-provenance.json').write_text(json.dumps(provenance,indent=2),encoding='utf-8')
 if (ROOT/'third-party/transcription').is_dir():
  shutil.copytree(ROOT/'third-party/transcription',TARGET/'transcription',dirs_exist_ok=True)
 failures=[]
 for name,url in LICENSE_URLS.items():
  path=TARGET/name
  if fetch and not path.exists():
   try:
    request=urllib.request.Request(url,headers={'User-Agent':'Horizonte-Packaging/0.3'})
    with urllib.request.urlopen(request,timeout=40) as response: content=response.read()
    if len(content)<500 or content.lstrip().lower().startswith((b'<html',b'<!doctype')): raise ValueError('Texto de licença inválido')
    path.write_bytes(content)
   except Exception as exc: failures.append(f'{name}: {exc}')
 missing=[name for name in LICENSE_URLS if not (TARGET/name).is_file()]
 report={'components':records,'missing_license_texts':missing,'fetch_errors':failures,
         'corresponding_sources_complete':False,
         'source_review_required':'Reunir e disponibilizar fontes correspondentes do FFmpeg e bibliotecas estaticamente vinculadas, e conferir fontes Qt/PySide6 antes de redistribuir. URLs de projetos não substituem esse trabalho.',
         'ready_for_distribution':False}
 (ROOT/'installer/license-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False,indent=2))
 return report

if __name__=='__main__':
 report=collect('--fetch' in sys.argv)
 if '--fetch' in sys.argv and report['missing_license_texts']: raise SystemExit(1)
