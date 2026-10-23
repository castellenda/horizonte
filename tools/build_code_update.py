"""Recompile Python code while retaining the verified, unchanged onedir resources.

This is a PyInstaller source build, never a binary patch. No payload is changed
until the caller copies the newly compiled EXE and refreshes its manifest.
"""
import argparse,hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def inputs():
    files=[ROOT/'entry/production.py',ROOT/'main.py',ROOT/'installer/version_info.txt',ROOT/'requirements.lock.txt']
    files+=list((ROOT/'experiments/diarization095').glob('*.py'))
    files+=list((ROOT/'companion').glob('*.py'))+list((ROOT/'companion/extension').glob('*'))+list((ROOT/'app').glob('*.py'))+list((ROOT/'translations').glob('*'))+list((ROOT/'assets').glob('*'))
    return {p.relative_to(ROOT).as_posix():digest(p) for p in files if p.is_file()}
before=inputs()
parser=argparse.ArgumentParser();parser.add_argument('--output-dir',default='dist/HorizonteDownloader-0.8.2')
parser.add_argument('--version',default='0.8.2')
parser.add_argument('--qa',action='store_true',help='Package an isolated QA host, extension and data namespace')
parser.add_argument('--production',action='store_true',help='Use production entry point without QA diagnostics')
parser.add_argument('--advanced-runtime',action='store_true',help='Package self-contained offline advanced runtime')
parser.add_argument('--qa-host',help='Version-specific QA-only Native Messaging name')
parser.add_argument('--resource-checkpoint',type=Path,default=ROOT/'CHECKPOINT.json',help='Verified checkpoint record for unchanged resources')
args=parser.parse_args()
if args.qa_host and not args.qa:parser.error('--qa-host requires --qa')
if not re.fullmatch(r'\d+\.\d+(?:\.\d+){0,2}',args.version):parser.error('Invalid numeric application version')
modern=tuple(map(int,args.version.split('.')))>=(0,9,6)
if modern and len(args.version.split('.')) not in (3,4):parser.error('Use major.minor.patch or major.minor.patch.fix')
version_numbers=tuple(map(int,args.version.split('.')))
file_numbers=version_numbers+(0,) if len(version_numbers)==3 else version_numbers
file_string='.'.join(map(str,file_numbers))
if modern and subprocess.run(['git','show-ref','--verify','--quiet',f'refs/tags/v{args.version}-candidate'],cwd=ROOT).returncode==0:raise RuntimeError('This version was already checkpointed; use the next sequential version.')
exe_version='0.9.3' if args.version in ('0.9.4','0.9.5') else args.version;distribution=(ROOT/args.output_dir).resolve()
if not distribution.is_relative_to((ROOT/'dist').resolve()) or distribution==(ROOT/'dist').resolve():raise RuntimeError('Build output must be a distribution inside dist.')
if modern and distribution.exists() and any(distribution.iterdir()):raise RuntimeError('A release directory already exists. Never overwrite a delivered version.')
distribution.mkdir(parents=True,exist_ok=True)
def checkpoint_distribution():
    recorded=json.loads(args.resource_checkpoint.read_text(encoding='utf-8'))
    executable=(ROOT/recorded['executable']).resolve()
    if not executable.is_relative_to((ROOT/'dist').resolve()) or not executable.is_file() or digest(executable)!=recorded['executable_sha256']:
        raise RuntimeError('Checkpoint executable is unavailable or changed; cannot reuse its resources.')
    return executable.parent,recorded
if not (distribution/'_internal/python312.dll').is_file():
    resource=ROOT/'dist/HorizonteDownloader-0.8.1-youtube-test/_internal'
    if not resource.is_dir():resource=checkpoint_distribution()[0]/'_internal'
    if not (resource/'python312.dll').is_file():raise RuntimeError('Verified dependency bundle unavailable; no dependencies were downloaded.')
    # Immutable resources are hard-linked below. Reserve space for code/build
    # output and independent catalogs, not another copy of the model/runtime.
    mutable=sum(p.stat().st_size for p in resource.rglob('*') if p.is_file() and 'translations' in p.parts)
    required=512*1024*1024+mutable
    if shutil.disk_usage(distribution).free < required:
        raise RuntimeError('Insufficient free space for code compilation and independent catalogs; existing versions were preserved.')
    def resource_copy(source,target):
        # NTFS links keep unchanged resources self-contained without another
        # 4 GB copy. Translation catalogs must be independent before updating.
        if 'translations' in Path(source).parts:return shutil.copy2(source,target)
        try:os.link(source,target)
        except OSError as exc:raise RuntimeError('NÃ£o foi possÃ­vel reutilizar recurso por link NTFS; compilaÃ§Ã£o interrompida para evitar cÃ³pias de vÃ¡rios GB.') from exc
        return target
    shutil.copytree(resource,distribution/'_internal',copy_function=resource_copy,dirs_exist_ok=True)
windows=Path(os.environ.get('SystemRoot','C:/Windows'))
os.environ['PATH']=os.pathsep.join(map(str,[Path(sys.executable).parent,Path(sys.base_prefix),Path(sys.base_prefix)/'DLLs',windows/'System32',windows]))
spec=ROOT/'HorizonteDownloader-0.8.2.spec'
if not spec.is_file():spec=ROOT.parent/'HorizonteDownloader-0.8.2.spec'
source=spec.read_text(encoding='utf-8')
assert 'exclude_binaries=True' in source
source=source[:source.index('coll = COLLECT(')]
if modern or args.version in ('0.9','0.9.1','0.9.2','0.9.3','0.9.4','0.9.5'):
    source=source.replace("name='HorizonteDownloader-0.8.2'",f"name='HorizonteDownloader-{exe_version}'")
    version=(ROOT/'installer/version_info.txt').read_text(encoding='utf-8').replace('(0,8,2,2)',str(file_numbers).replace(' ','') if modern or args.version in ('0.9.1','0.9.2','0.9.3','0.9.4','0.9.5') else '(0,9,0,1)').replace('(0,8,2,0)',str(file_numbers).replace(' ','') if modern or args.version in ('0.9.1','0.9.2','0.9.3','0.9.4','0.9.5') else '(0,9,0,0)').replace('0.8.2.2',file_string if modern or args.version in ('0.9.1','0.9.2','0.9.3','0.9.4','0.9.5') else '0.9.0.1').replace('0.8.2',args.version)
    version=version.replace(f'HorizonteDownloader-{args.version}.exe',f'HorizonteDownloader-{exe_version}.exe')
    version_path=ROOT/f'build-native-host/version-{args.version}.txt';version_path.parent.mkdir(exist_ok=True)
    version_path.write_text(version,encoding='utf-8')
    source=source.replace(str(ROOT/'installer/version_info.txt').replace('\\','/'),str(version_path).replace('\\','/'))
if args.production:
    source=source.replace('pathex=[],','pathex='+repr([str(ROOT)])+',')
    source=source.replace(str(ROOT/'main.py').replace('\\','/'),str(ROOT/'entry/production.py').replace('\\','/'))
    excluded=["app."+p.stem for p in (ROOT/'app').glob('*.py') if 'check' in p.stem]
    source=source.replace('excludes=[],','excludes='+repr(excluded)+',')

target=ROOT/'transcription-code-only.spec';target.write_text(source,encoding='utf-8')
from PyInstaller.__main__ import run
run(['--noconfirm','--workpath',str(ROOT/'build-code'),'--distpath',str(ROOT/'code-build'),str(target)])
output=ROOT/f'build-code/transcription-code-only/HorizonteDownloader-{exe_version}.exe'
assert output.is_file()
assert inputs()==before,'Source changed during compilation; rebuild before packaging.'
shutil.copy2(output,distribution/output.name)
shutil.copytree(ROOT/'translations',distribution/'_internal/translations',dirs_exist_ok=True)
if modern or args.version in ('0.9','0.9.1','0.9.2','0.9.3','0.9.4','0.9.5'):
    companion=distribution/'companion';companion.mkdir(exist_ok=True)
    from companion.packaging import prepare_extension
    prepare_extension(ROOT/'companion/extension',companion/'extension',qa=args.qa,host_name=args.qa_host)
    host=ROOT/f'dist/companion-{exe_version}/HorizonteCompanionHost.exe'
    if not host.is_file():
        baseline,recorded=checkpoint_distribution();host=baseline/'companion/HorizonteCompanionHost.exe'
        expected={value for key,value in recorded.get('additional_artifacts',{}).items() if key.endswith('/companion/HorizonteCompanionHost.exe')}
        if not host.is_file() or digest(host) not in expected:raise RuntimeError('Verified existing Companion host unavailable; no host was rebuilt.')
    shutil.copy2(host,companion/'HorizonteCompanionHost.exe')
    (companion/'host_config.json').write_text(json.dumps(dict(application=f'../HorizonteDownloader-{exe_version}.exe',**({'qa':True,**({'qa_host':args.qa_host} if args.qa_host else {})} if args.qa else {}))),encoding='utf-8')
if args.advanced_runtime:
    from tools.package_advanced_runtime import package
    package(ROOT,distribution)
(ROOT/'build-source-manifest.json').write_text(json.dumps(dict(source_files=before,exe_sha256=digest(output),executable=str(distribution/output.name),dependencies_reused_without_changes=True),indent=2),encoding='utf-8')
print('Recompiled executable: '+str(output))
