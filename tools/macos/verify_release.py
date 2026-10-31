"""Verify recovery directly from mounted DMG and streamed ZIP; no retained extraction."""
from pathlib import Path
import argparse, hashlib, json, os, stat, tempfile, zipfile
from manage_environment import ROOT, INSTALLATION, atomic, bundle_manifest, identity, run, sha


def verify(folder, reference, output):
    folder=Path(folder);reference=Path(reference);items=[]
    for line in (folder/'SHA256SUMS.txt').read_text().splitlines():
        expected,name=line.split('  ',1)
        if Path(name).name!=name or name not in [p.name for p in folder.iterdir() if p.suffix in ['.dmg','.zip']]:
            raise ValueError('Unexpected package path in checksums')
        p=folder/name
        if sha(p)!=expected:raise ValueError('Package checksum mismatch: '+name)
        items.append(p)
    if len(items)!=2 or {p.suffix for p in items}!={'.dmg','.zip'}:raise ValueError('Expected exactly one DMG and one ZIP')
    expected=bundle_manifest(reference);dmg=next(p for p in items if p.suffix=='.dmg');archive=next(p for p in items if p.suffix=='.zip')
    actual={}
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            p=Path(item.filename)
            if p.is_absolute() or '..' in p.parts:raise ValueError('Unsafe archive entry')
            if item.is_dir() or not p.parts or p.parts[0]!='Horizon Downloader.app':continue
            relative=p.relative_to('Horizon Downloader.app').as_posix();mode=item.external_attr>>16
            if stat.S_ISLNK(mode):value=dict(link=z.read(item).decode())
            else:
                h=hashlib.sha256()
                with z.open(item) as f:
                    for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
                value=dict(bytes=item.file_size,mode=stat.S_IMODE(mode),sha256=h.hexdigest())
            actual[relative]=value
    if actual!=expected:raise ValueError('ZIP content/modes/links differ from the active application')
    run(['/usr/bin/hdiutil','verify',dmg])
    with tempfile.TemporaryDirectory(prefix='horizon-recovery-',dir=ROOT/'builds') as tmp:
        mount=Path(tmp)/'mounted';mount.mkdir()
        run(['/usr/bin/hdiutil','attach','-readonly','-nobrowse','-mountpoint',mount,dmg])
        try:
            app=mount/'Horizon Downloader.app'
            if bundle_manifest(app)!=expected:raise ValueError('DMG recovery differs from active application')
            run(['/usr/bin/codesign','--verify','--deep','--strict',app])
            run([app/'Contents/MacOS/Horizon Downloader','-c','from app.runtime import diagnostics; diagnostics()'],cwd='/private/tmp')
        finally:run(['/usr/bin/hdiutil','detach',mount])
    report=dict(ok=True,app_identity=identity(reference),files_and_links=len(expected),zip_stream_verified=True,
                dmg_mounted_and_full_manifest_verified=True,recovery_runtime_diagnostics=True,
                persistent_extracted_app_created=False,packages=[dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p)) for p in items])
    atomic(Path(output),report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--release',required=True);p.add_argument('--app',default=str(INSTALLATION));p.add_argument('--output',required=True);a=p.parse_args()
    print(json.dumps(verify(a.release,a.app,a.output),indent=2))
