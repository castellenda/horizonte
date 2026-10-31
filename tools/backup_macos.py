"""Owned local snapshots. Original RC6 backup/ is never a rotation target."""
from pathlib import Path
import os,sys,json,hashlib,zipfile,subprocess,tempfile,sqlite3,datetime,stat,shutil
SOURCE=Path(__file__).resolve().parents[1]
ROOT=SOURCE.parents[1]
ROTATION=ROOT/'backups-rotativos'
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def git(*args):
    env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
    return subprocess.check_output(['/usr/bin/git','-c','core.hooksPath=/dev/null',*args],env=env,stderr=subprocess.STDOUT,text=True)
def create():
    raise RuntimeError('Legacy full-environment snapshots disabled by policy 2026-10-31; use tools/macos/manage_environment.py preparar-atualizacao')
    if ROOT.is_symlink() or SOURCE.is_symlink() or ROTATION.is_symlink():raise ValueError('Unexpected symlink')
    ROTATION.mkdir(mode=0o700,exist_ok=True)
    head=git('-C',str(SOURCE),'rev-parse','HEAD').strip()
    snapshot_id=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+head[:8]
    folder=ROTATION/snapshot_id;folder.mkdir(mode=0o700)
    manifest={}; omitted=[]
    try:
        git('-C',str(SOURCE),'bundle','create',str(folder/'history.bundle'),'--all')
        with zipfile.ZipFile(folder/'snapshot.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
            def add_tree(base,prefix):
                for path in sorted(base.rglob('*')):
                    rel=path.relative_to(base)
                    if '.git' in rel.parts or '__pycache__' in rel.parts or path.name=='.DS_Store':continue
                    name=prefix+'/'+rel.as_posix()
                    if path.is_symlink():
                        item=zipfile.ZipInfo(name);item.create_system=3;item.external_attr=(stat.S_IFLNK|0o777)<<16
                        target=os.readlink(path);archive.writestr(item,target);manifest[name]={'symlink':target}
                    elif path.is_file():
                        archive.write(path,name);manifest[name]={'sha256':sha(path),'bytes':path.stat().st_size}
            add_tree(SOURCE,'source')
            add_tree(ROOT/'docs','project-docs')
            launch=ROOT/'Abrir Horizonte RC6.command';archive.write(launch,'Abrir Horizonte RC6.command')
            manifest['Abrir Horizonte RC6.command']={'sha256':sha(launch),'bytes':launch.stat().st_size}
            # Consistent backup of the app's own state only; never delete its live data.
            state=Path.home()/'Library/Application Support/Horizonte Downloader'
            with tempfile.TemporaryDirectory(prefix='rc6-state-',dir='/private/tmp') as temp:
                target=Path(temp)
                if state.exists():
                    for path in state.rglob('*'):
                        if path.is_symlink() or not path.is_file():continue
                        rel=path.relative_to(state)
                        if path.name.endswith(('-wal','-shm')) or path.name=='application.lock':continue
                        copy=target/rel;copy.parent.mkdir(parents=True,exist_ok=True)
                        if path.suffix in ('.sqlite3','.sqlite','.db'):
                            original=sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True);output=sqlite3.connect(copy)
                            original.backup(output);output.close();original.close()
                        else:shutil.copy2(path,copy)
                    add_tree(target,'user-state')
        (folder/'files.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
        # Restoration test: every archive file, complete extraction, Git restoration and Python imports.
        with tempfile.TemporaryDirectory(prefix='rc6-restore-',dir='/private/tmp') as temp:
            restored=Path(temp)
            with zipfile.ZipFile(folder/'snapshot.zip') as archive:
                assert archive.testzip() is None
                for item in archive.infolist():
                    name=item.filename;dest=restored/name
                    if not dest.resolve().is_relative_to(restored):raise ValueError('Archive path escape')
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    data=archive.read(item)
                    if stat.S_ISLNK(item.external_attr>>16):dest.symlink_to(data.decode())
                    else:dest.write_bytes(data);dest.chmod((item.external_attr>>16)&0o777 or 0o600)
            for name,meta in manifest.items():
                p=restored/name
                assert os.readlink(p)==meta['symlink'] if 'symlink' in meta else sha(p)==meta['sha256'],name
            git('clone','--bare',str(folder/'history.bundle'),str(restored/'restored.git'))
            assert git('--git-dir='+str(restored/'restored.git'),'rev-parse','HEAD').strip()==head
            git('--git-dir='+str(restored/'restored.git'),'fsck','--full')
            p=subprocess.run([str(restored/'source/.venv/bin/python'),'-c','import platform,PySide6,yt_dlp,curl_cffi; assert platform.machine()=="arm64"'],capture_output=True,text=True)
            if p.returncode:raise RuntimeError(p.stderr)
        metadata={'schema':1,'owner':'Horizonte-Downloader-macos-rotation','source':str(SOURCE),'head':head,'identifier':snapshot_id,'restoration_test':'PASS','entries':len(manifest),'snapshot_sha256':sha(folder/'snapshot.zip'),'bundle_sha256':sha(folder/'history.bundle'),'manifest_sha256':sha(folder/'files.json'),'includes_venv':True,'external_runtime':'Homebrew Python 3.12 required; no OS tools copied','successor_validated':False}
        (folder/'BACKUP.json').write_text(json.dumps(metadata,indent=2))
        for path in folder.iterdir():path.chmod(0o400)
        print(json.dumps({'backup':str(folder),**metadata},indent=2))
    except BaseException:
        # Incomplete snapshots remain for diagnosis; never prune on failure.
        (folder/'FAILED.txt').write_text('Snapshot/restoration validation failed; no rotation performed.\n')
        raise
def finalize(folder,validation):
    raise RuntimeError('Automatic irreversible backup pruning disabled by policy 2026-10-31; originals and existing recovery backups are protected')
    folder=Path(folder).resolve();validation=Path(validation).resolve()
    if folder.parent!=ROTATION or folder.is_symlink():raise ValueError('Not an owned rotation directory')
    info=json.loads((folder/'BACKUP.json').read_text())
    evidence=json.loads(validation.read_text())
    if not evidence.get('ok') or evidence.get('head')!=git('-C',str(SOURCE),'rev-parse','HEAD').strip():
        raise ValueError('Current revision lacks successful final validation')
    if info.get('owner')!='Horizonte-Downloader-macos-rotation' or info.get('restoration_test')!='PASS':raise ValueError('Backup not validated')
    if sha(folder/'snapshot.zip')!=info['snapshot_sha256'] or sha(folder/'history.bundle')!=info['bundle_sha256'] or sha(folder/'files.json')!=info['manifest_sha256']:raise ValueError('Backup checksum mismatch')
    git('-C',str(SOURCE),'merge-base','--is-ancestor',info['head'],evidence['head'])
    if info['head']==evidence['head']:raise ValueError('No successor revision')
    info.update(successor_validated=True,successor=evidence['head'],validation_sha256=sha(validation))
    meta=folder/'BACKUP.json';meta.chmod(0o600);meta.write_text(json.dumps(info,indent=2));meta.chmod(0o400)
    removed=[];skipped=[]
    for candidate in ROTATION.iterdir():
        if candidate==folder:continue
        try:
            if candidate.is_symlink() or not candidate.is_dir():raise ValueError('unexpected entry')
            record=json.loads((candidate/'BACKUP.json').read_text())
            if record.get('owner')!=info['owner'] or record.get('restoration_test')!='PASS' or not record.get('successor_validated'):raise ValueError('unvalidated ownership/state')
            if record.get('source')!=str(SOURCE):raise ValueError('different source')
            if set(p.name for p in candidate.iterdir())!={'BACKUP.json','files.json','snapshot.zip','history.bundle'}:raise ValueError('unpreserved additional files')
            if sha(candidate/'snapshot.zip')!=record['snapshot_sha256'] or sha(candidate/'history.bundle')!=record['bundle_sha256'] or sha(candidate/'files.json')!=record['manifest_sha256']:raise ValueError('checksum mismatch')
            git('-C',str(SOURCE),'merge-base','--is-ancestor',record['head'],info['head'])
            removed.extend(str(p) for p in candidate.rglob('*'));removed.append(str(candidate))
            shutil.rmtree(candidate)
        except (ValueError,OSError,subprocess.CalledProcessError) as error:
            skipped.append({'path':str(candidate),'reason':str(error)})
    report={'kept':str(folder),'removed':removed,'skipped':skipped,'successor':evidence['head']}
    path=ROOT/'logs'/('BACKUP_ROTATION-'+folder.name+'.json');path.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('operation',choices=['create','finalize']);parser.add_argument('--backup');parser.add_argument('--validation');args=parser.parse_args()
    if args.operation=='create':create()
    else:
        if not args.backup or not args.validation:parser.error('finalize requires --backup and --validation')
        finalize(args.backup,args.validation)
