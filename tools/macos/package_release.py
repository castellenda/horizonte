"""Package a reviewed app without retaining staging or a second release .app."""
from pathlib import Path
import argparse, json, os, plistlib, shutil, subprocess, tempfile
from manage_environment import ROOT, INSTALLATION, clone_bundle, run, sha


def package(app, destination):
    app=Path(app).resolve();destination=Path(destination)
    if destination.is_symlink() or destination.resolve().parent!=(ROOT/'releases').resolve():
        raise ValueError('Output must be a direct child of the project releases directory')
    if (ROOT/'releases').is_symlink() or destination.exists():
        raise FileExistsError('No existing release can be overwritten')
    info=plistlib.loads((app/'Contents/Info.plist').read_bytes());version=info['CFBundleShortVersionString']
    short=version[:-2] if version.endswith('.0') else version
    guide=Path(__file__).resolve().parents[2]/'docs'/('distribution-v'+short)
    if not guide.is_dir():raise ValueError('Review version-specific recipient guides first: '+str(guide))
    run(['/usr/bin/codesign','--verify','--deep','--strict',app]);destination.mkdir(parents=True)
    for p in guide.iterdir():
        if p.is_file():shutil.copy2(p,destination/p.name)
    name='Horizon Downloader macOS v'+short
    # Only temporary owned staging. APFS clones are independent and remain portable.
    with tempfile.TemporaryDirectory(prefix='horizon-package-',dir=ROOT/'builds') as tmp:
        stage=Path(tmp);clone_bundle(app,stage/'Horizon Downloader.app');(stage/'Applications').symlink_to('/Applications')
        for p in destination.iterdir():
            if p.is_file():shutil.copy2(p,stage/p.name)
        run(['/usr/bin/hdiutil','create','-srcfolder',stage,'-volname',name,'-format','UDZO','-imagekey','zlib-level=6',destination/(name+'.dmg')])
    if not os.environ.get('HORIZONTE_NO_ZIP'):  # v1.0.2: the DMG is the distributed file; the ZIP is optional
        run(['/usr/bin/ditto','-c','-k','--sequesterRsrc','--keepParent',app,destination/(name+'.zip')])
    records=[dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(destination.iterdir()) if p.suffix in ['.dmg','.zip']]
    (destination/'SHA256SUMS.txt').write_text(''.join(r['sha256']+'  '+r['name']+'\n' for r in records))
    (destination/'PACKAGES.json').write_text(json.dumps(records,indent=2));return records


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--app',default=str(INSTALLATION));p.add_argument('--destination',required=True);a=p.parse_args()
    print(json.dumps(package(a.app,a.destination),indent=2))
