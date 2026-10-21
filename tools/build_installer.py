"""Package the canonical source-verified build; never a separate stale payload."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def compiler():
    paths=[ROOT/'tools-local/InnoSetup6/ISCC.exe',Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'Programs/Inno Setup 6/ISCC.exe']
    paths.append(Path.home()/'AppData/Local/Programs/Inno Setup 6/ISCC.exe')
    for key in ('ProgramFiles(x86)','ProgramFiles'):
        paths.append(Path(os.environ.get(key,'C:/Program Files (x86)'))/'Inno Setup 6/ISCC.exe')
    found=shutil.which('ISCC.exe')
    if found:paths.append(Path(found))
    for path in paths:
        if path.is_file():return path
    raise RuntimeError('Inno Setup não encontrado.')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--candidate',action='store_true')
    parser.add_argument('--version',choices=('0.8.2','0.9.3','0.9.9','0.9.9.1'),default='0.9.3')
    parser.add_argument('--reuse-payload',action='store_true',help='Compatibility flag; the canonical distribution is always verified.')
    parser.add_argument('--output-dir',default='distribuicao-0.9.3');args=parser.parse_args()
    modern=args.version in ('0.9.3','0.9.9','0.9.9.1')
    basename=f'HorizonteDownloader-Setup-{args.version}' if modern else 'HorizonteDownloader_Setup_0.8.2'
    script=f'installer/HorizonteDownloader-{args.version}.iss' if modern else 'installer/HorizonteDownloader.iss'
    info=f'installer/installer-info-{args.version}.txt' if modern else 'installer/installer-info.txt'
    audit=json.loads((ROOT/'installer/license-audit.json').read_text(encoding='utf-8'))
    if not args.candidate and not audit['ready_for_distribution']:
        raise RuntimeError('Auditoria de fontes correspondentes pendente; use --candidate somente para validação local.')
    build=json.loads((ROOT/'build-source-manifest.json').read_text(encoding='utf-8'))
    for name,digest in build['source_files'].items():
        if sha(ROOT/name)!=digest:raise RuntimeError('Código ou tradução mudou desde a compilação: '+name)
    exe=Path(build['executable']).resolve();distribution=exe.parent
    if exe.name!=f'HorizonteDownloader-{args.version}.exe':raise RuntimeError('Versão do executável diferente da versão solicitada.')
    if not distribution.is_relative_to((ROOT/'dist').resolve()):raise RuntimeError('Distribuição fora do projeto.')
    if sha(exe)!=build['exe_sha256']:raise RuntimeError('Executável divergente da compilação registrada.')
    config=distribution/'companion/host_config.json'
    if config.is_file() and json.loads(config.read_text(encoding='utf-8')).get('qa') is True:
        raise RuntimeError('QA portable payload: do not package as a production installer. Prepare a separate production payload first.')
    # Test the exact artifact to be packaged, without development tools on PATH.
    runtime_path=ROOT/'data/installer-runtime-check.json';runtime_path.parent.mkdir(exist_ok=True)
    runtime_path.unlink(missing_ok=True)
    env=dict(os.environ,PATH=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32'))
    for key in ('PYTHONHOME','PYTHONPATH'):env.pop(key,None)
    subprocess.run([str(exe),'--runtime-check',str(runtime_path)],env=env,capture_output=True,timeout=90,check=True)
    runtime=json.loads(runtime_path.read_text(encoding='utf-8'))
    if not runtime.get('frozen') or not runtime.get('javascript',{}).get('permission_probe_passed') or not all(runtime.get('ejs_scripts_match',{}).values()):
        raise RuntimeError('Diagnóstico das dependências do executável não aprovado.')
    from packaging.version import Version
    lock=dict(line.strip().split('==',1) for line in (ROOT/'requirements.lock.txt').read_text(encoding='utf-8').splitlines() if '==' in line and not line.startswith('#'))
    for package,actual in (('yt-dlp',runtime['yt_dlp_code_version']),('yt-dlp-ejs',runtime['ejs_code_version'])):
        if Version(actual)!=Version(lock[package]):raise RuntimeError('Dependência embutida divergente do lock: '+package)
    output=(ROOT/args.output_dir).resolve()
    if output==ROOT.resolve() or not output.is_relative_to(ROOT.resolve()):raise RuntimeError('Pasta de saída fora do projeto.')
    if any(output.glob(basename+'*')):raise RuntimeError('Preserve a compilação anterior e escolha outra pasta de saída.')
    manifest=[]
    for path in sorted(distribution.rglob('*')):
        if not path.is_file():continue
        name=path.relative_to(distribution)
        if path.suffix.lower() in ('.sqlite3','.log','.part','.wav','.mp3','.mp4') or any(part in ('data','downloads','.venv') for part in name.parts):
            raise RuntimeError('Arquivo não distribuível na compilação: '+name.as_posix())
        manifest.append(dict(file=name.as_posix(),bytes=path.stat().st_size,sha256=sha(path)))
    (ROOT/'installer/payload-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Canonical executable verified: '+build['exe_sha256'],flush=True)
    installer_inputs={name:sha(ROOT/name) for name in (script,info)}
    subprocess.run([str(compiler()),'/DDistributionRoot='+str(distribution),'/O'+str(output),'/F'+basename,str(ROOT/script)],cwd=ROOT,check=True)
    for name,digest in installer_inputs.items():assert sha(ROOT/name)==digest,'Installer input changed during compilation: '+name
    for name,digest in build['source_files'].items():assert sha(ROOT/name)==digest,'Source changed during packaging: '+name
    assert sha(exe)==build['exe_sha256']
    parts=[dict(file=path.name,bytes=path.stat().st_size,sha256=sha(path)) for path in sorted(output.glob(basename+'*')) if path.suffix in ('.exe','.bin')]
    for part in parts:(output/(part['file']+'.sha256')).write_text(part['sha256']+'  '+part['file']+'\n',encoding='utf-8')
    report=dict(version=args.version,candidate_only=args.candidate,compiled_exe_sha256=build['exe_sha256'],parts=parts,total_bytes=sum(p['bytes'] for p in parts),packaged_runtime=runtime,installer_source_files=installer_inputs)
    (output/'BUILD.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
