"""Check actual installer contents against the final source build and UI captures."""
import hashlib,json,os,shutil,sqlite3,subprocess,uuid
from pathlib import Path
from PySide6.QtGui import QImage
ROOT=Path(__file__).resolve().parents[1]
work=ROOT/'data/final-installer-content-0.8.1-r2';work.mkdir(exist_ok=True)
setup=ROOT/'distribuicao-0.8.1-r2/HorizonteDownloader_Setup_0.8.1.exe'
tool=ROOT.parent/'4k-downloader-0.6/data/installer-layout-tools/innounp.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected=json.loads((ROOT/'build-source-manifest.json').read_text())['exe_sha256']
found=list(work.rglob('HorizonteDownloader-0.8.1.exe'))
if len(found)!=1 or sha(found[0])!=expected:
    r=subprocess.run([str(tool),'-x','-b','-y','-u','-d'+str(work),str(setup),'*HorizonteDownloader-0.8.1.exe'],capture_output=True,timeout=240)
    (work/'extraction.log').write_bytes(r.stdout+r.stderr)
    assert r.returncode==0,(r.returncode,r.stdout,r.stderr)
found=list(work.rglob('HorizonteDownloader-0.8.1.exe'));assert len(found)==1,found
assert sha(found[0])==expected
if not all(any(q.parent.name=='translations' and q.parent.parent.name=='_internal' and sha(q)==sha(p) for q in work.rglob(p.name)) for p in (ROOT/'translations').glob('*.qm')):
    r=subprocess.run([str(tool),'-x','-b','-y','-u','-d'+str(work),str(setup),'*.qm'],capture_output=True,timeout=300)
    (work/'catalog-extraction.log').write_bytes(r.stdout+r.stderr)
    assert r.returncode==0,(r.returncode,r.stderr)
catalogs=[]
for p in (ROOT/'translations').glob('*.qm'):
    matches=[q for q in work.rglob(p.name) if q.parent.name=='translations' and q.parent.parent.name=='_internal'];assert len(matches)==1,(p.name,matches)
    assert sha(matches[0])==sha(p),p.name
    catalogs.append(p.name)
temporary=ROOT/'dist/HorizonteDownloader-0.8.1-r2'/('_installer-content-'+uuid.uuid4().hex+'.exe')
assert not temporary.exists() and temporary.resolve().is_relative_to(ROOT.resolve())
rows=[]
try:
    shutil.copy2(found[0],temporary)
    for scale in ('1','1.5'):
        for language in ('pt_BR','en','es','de'):
            state=work/('state-'+language+'-'+scale);state.mkdir(exist_ok=True)
            with sqlite3.connect(state/'downloads.sqlite3') as db:
                db.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY,value TEXT NOT NULL)')
                for key,value in [('interface_language',language),('destination',str(ROOT/'data/frozen-ui-v081-r2'/scale/'exports')),('transcription_destination',str(ROOT/'data/frozen-ui-v081-r2'/scale/'exports'))]:
                    db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(key,value))
            capture=work/(language+'-'+scale+'.png')
            env=dict(os.environ,DOWNLOADER_DATA=str(state),QT_QPA_FONTDIR='C:/Windows/Fonts',PATH='C:/Windows/System32',QT_SCALE_FACTOR=scale)
            for name in ('PYTHONHOME','PYTHONPATH'):env.pop(name,None)
            r=subprocess.run([str(temporary),'--transcription-check',str(capture)],env=env,capture_output=True,timeout=60)
            assert r.returncode==0,(r.returncode,r.stderr)
            actual=QImage(str(capture));reference=QImage(str(ROOT/f'qa/0.8.1-r2/frozen-ui/{language}-{scale}.png'))
            width,height=actual.width(),round(800*float(scale));fmt=QImage.Format.Format_RGBA8888
            assert actual.copy(0,0,width,height).convertToFormat(fmt)==reference.copy(0,0,width,height).convertToFormat(fmt),(language,scale)
            rows.append(dict(language=language,scale=scale,actual_installer_executable_rendered=True,pixels_match_final_build=True))
finally:
    if temporary.exists():temporary.unlink()
report=dict(passed=True,executable_sha256=expected,translation_catalogs_match=catalogs,results=rows,complete_installation_test=False,resources_reused_from_canonical_distribution=True)
(work/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
