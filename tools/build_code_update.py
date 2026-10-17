"""Recompile Python code while retaining the verified, unchanged onedir resources.

This is a PyInstaller source build, never a binary patch. No payload is changed
until the caller copies the newly compiled EXE and refreshes its manifest.
"""
import hashlib,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def inputs():
    files=[ROOT/'main.py',ROOT/'installer/version_info.txt',ROOT/'requirements.lock.txt']
    files+=list((ROOT/'app').glob('*.py'))+list((ROOT/'translations').glob('*'))+list((ROOT/'assets').glob('*'))
    return {p.relative_to(ROOT).as_posix():digest(p) for p in files if p.is_file()}
before=inputs()
distribution=ROOT/'dist/HorizonteDownloader-0.8.1';distribution.mkdir(parents=True,exist_ok=True)
if not (distribution/'_internal/python312.dll').is_file():
    resource=ROOT/'dist/HorizonteDownloader-0.8/_internal'
    if not resource.is_dir():raise RuntimeError('Run build_exe.py to collect a fresh dependency bundle.')
    required=sum(p.stat().st_size for p in resource.rglob('*') if p.is_file())
    if shutil.disk_usage(ROOT).free < required + 3500*1024*1024:
        raise RuntimeError('Espaço insuficiente para preservar a 0.8 e gerar a distribuição 0.8.1.')
    shutil.copytree(resource,distribution/'_internal',dirs_exist_ok=True)
windows=Path(os.environ.get('SystemRoot','C:/Windows'))
os.environ['PATH']=os.pathsep.join(map(str,[Path(sys.executable).parent,Path(sys.base_prefix),Path(sys.base_prefix)/'DLLs',windows/'System32',windows]))
spec=ROOT/'HorizonteDownloader-0.8.1.spec'
if not spec.is_file():spec=ROOT.parent/'HorizonteDownloader-0.8.1.spec'
source=spec.read_text(encoding='utf-8')
assert 'exclude_binaries=True' in source
source=source[:source.index('coll = COLLECT(')]
target=ROOT/'transcription-code-only.spec';target.write_text(source,encoding='utf-8')
from PyInstaller.__main__ import run
run(['--noconfirm','--workpath',str(ROOT/'build-code'),'--distpath',str(ROOT/'code-build'),str(target)])
output=ROOT/'build-code/transcription-code-only/HorizonteDownloader-0.8.1.exe'
assert output.is_file()
assert inputs()==before,'Source changed during compilation; rebuild before packaging.'
shutil.copy2(output,distribution/output.name)
shutil.copytree(ROOT/'translations',distribution/'_internal/translations',dirs_exist_ok=True)
(ROOT/'build-source-manifest.json').write_text(json.dumps(dict(source_files=before,exe_sha256=digest(output),executable=str(distribution/output.name),dependencies_reused_without_changes=True),indent=2),encoding='utf-8')
print('Recompiled executable: '+str(output))
