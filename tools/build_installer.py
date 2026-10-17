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
    parser.add_argument('--reuse-payload',action='store_true',help='Compatibility flag; the canonical distribution is always verified.')
    parser.add_argument('--output-dir',default='distribuicao-0.8.1-r2');args=parser.parse_args()
    audit=json.loads((ROOT/'installer/license-audit.json').read_text(encoding='utf-8'))
    if not args.candidate and not audit['ready_for_distribution']:
        raise RuntimeError('Auditoria de fontes correspondentes pendente; use --candidate somente para validação local.')
    build=json.loads((ROOT/'build-source-manifest.json').read_text(encoding='utf-8'))
    for name,digest in build['source_files'].items():
        if sha(ROOT/name)!=digest:raise RuntimeError('Código ou tradução mudou desde a compilação: '+name)
    exe=Path(build['executable']).resolve();distribution=exe.parent
    if not distribution.is_relative_to((ROOT/'dist').resolve()):raise RuntimeError('Distribuição fora do projeto.')
    if sha(exe)!=build['exe_sha256']:raise RuntimeError('Executável divergente da compilação registrada.')
    output=(ROOT/args.output_dir).resolve()
    if output==ROOT.resolve() or not output.is_relative_to(ROOT.resolve()):raise RuntimeError('Pasta de saída fora do projeto.')
    if any(output.glob('HorizonteDownloader_Setup_0.8.1*')):raise RuntimeError('Preserve a compilação anterior e escolha outra pasta de saída.')
    manifest=[]
    for path in sorted(distribution.rglob('*')):
        if not path.is_file():continue
        name=path.relative_to(distribution)
        if path.suffix.lower() in ('.sqlite3','.log','.part','.wav','.mp3','.mp4') or any(part in ('data','downloads','.venv') for part in name.parts):
            raise RuntimeError('Arquivo não distribuível na compilação: '+name.as_posix())
        manifest.append(dict(file=name.as_posix(),bytes=path.stat().st_size,sha256=sha(path)))
    (ROOT/'installer/payload-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Canonical executable verified: '+build['exe_sha256'],flush=True)
    subprocess.run([str(compiler()),'/DDistributionRoot='+str(distribution),'/O'+str(output),'/FHorizonteDownloader_Setup_0.8.1',str(ROOT/'installer/HorizonteDownloader.iss')],cwd=ROOT,check=True)
    for name,digest in build['source_files'].items():assert sha(ROOT/name)==digest,'Source changed during packaging: '+name
    assert sha(exe)==build['exe_sha256']
    parts=[dict(file=path.name,bytes=path.stat().st_size,sha256=sha(path)) for path in sorted(output.glob('HorizonteDownloader_Setup_0.8.1*')) if path.suffix in ('.exe','.bin')]
    report=dict(version='0.8.1',candidate_only=args.candidate,compiled_exe_sha256=build['exe_sha256'],parts=parts,total_bytes=sum(p['bytes'] for p in parts))
    (output/'BUILD.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
