"""Check distribution without Python/FFmpeg on PATH; isolate test state."""
import json,marshal,os,sqlite3,subprocess,sys,types
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader
ROOT=Path(__file__).resolve().parent.parent
EXE=ROOT/'dist/HorizonteDownloader-0.8.1-r2/HorizonteDownloader-0.8.1.exe'
CHECKS=ROOT/'data/installer-package-check-0.8.1-r2'; CHECKS.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,DOWNLOADER_DATA=str(CHECKS/'state'),PATH=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32'),QT_QPA_FONTDIR=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'Fonts'))
for name in ('PYTHONHOME','PYTHONPATH'): env.pop(name,None)
flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
def run(args):
 result=subprocess.run([str(v) for v in args],env=env,cwd=CHECKS,capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=flags,timeout=90)
 return result

shot=CHECKS/'window.png'
r=run([EXE,'--self-check',shot]); assert r.returncode==0,r.stdout+r.stderr
info=json.loads(shot.with_suffix('.json').read_text(encoding='utf-8'))
runtime_path=CHECKS/'runtime.json'
r=run([EXE,'--runtime-check',runtime_path]); assert r.returncode==0,r.stdout+r.stderr
runtime=json.loads(runtime_path.read_text(encoding='utf-8'))
assert runtime['frozen'] and runtime['native_impersonation_configured'] and runtime['impersonation_targets']
r=run([EXE.parent/'_internal/bin/node.exe','--version']);assert r.returncode==0,r.stderr
node_version=r.stdout.strip()
assert info['icon_exists']
assert Path(info['default_download_directory']).name=='Horizonte Downloader'
assert not Path(info['default_download_directory']).is_relative_to(EXE.parent)
assert Path(info['data_directory'])==CHECKS/'state'
custom=CHECKS/'custom-destination'
with sqlite3.connect(CHECKS/'state/downloads.sqlite3') as db:
 db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('destination',str(custom)))
r=run([EXE,'--self-check',CHECKS/'reopened.png']); assert r.returncode==0,r.stdout+r.stderr
assert json.loads((CHECKS/'reopened.json').read_text(encoding='utf-8'))['saved_destination']==str(custom)
job=CHECKS/'invalid-job.json'; job.write_text(json.dumps({'action':'analyze','url':'invalid'}))
r=run([EXE,'--worker',job]); assert r.returncode==1,r.stdout+r.stderr
assert any(json.loads(line).get('event')=='error' for line in r.stdout.splitlines() if line.startswith('{'))
versions={}
for name in ('ffmpeg.exe','ffprobe.exe'):
 r=run([EXE.parent/'_internal/bin'/name,'-version']); assert r.returncode==0,r.stderr
 versions[name]=r.stdout.splitlines()[0]
clip=CHECKS/'media-check.mp4'
r=run([EXE.parent/'_internal/bin/ffmpeg.exe','-nostdin','-v','error','-y','-f','lavfi','-i','color=c=green:s=1280x720:r=25','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','1','-c:v','libx264','-preset','ultrafast','-c:a','aac',clip]); assert r.returncode==0,r.stderr
r=run([EXE.parent/'_internal/bin/ffprobe.exe','-v','error','-show_streams','-of','json',clip]); assert r.returncode==0,r.stderr
streams=json.loads(r.stdout)['streams']; assert {s['codec_type'] for s in streams}=={'video','audio'}
r=run([EXE.parent/'_internal/bin/ffmpeg.exe','-nostdin','-v','error','-i',clip,'-f','null','-']); assert r.returncode==0,r.stderr
archive=CArchiveReader(str(EXE)); pyz=archive.open_embedded_archive('PYZ.pyz')
private=[]; count=0
def inspect(code):
 global count
 if isinstance(code,types.CodeType):
  count+=1
  if str(ROOT).lower() in code.co_filename.lower() or 'users/phcbr' in code.co_filename.lower().replace('\\','/'): private.append(code.co_filename)
  for value in code.co_consts: inspect(value)
for name in pyz.toc:
 if name=='app' or name.startswith('app.'): inspect(pyz.extract(name))
assert not private,private
for name,entry in archive.toc.items():
 if entry[-1]=='s': inspect(marshal.loads(archive.extract(name)))
assert not private,private
assert (EXE.parent/'_internal/python312.dll').is_file()
assert not (EXE.parent/'data').exists()
report={'gui_rendered':True,'isolated_path_no_external_python_ffmpeg':True,'invalid_url_ipc':True,'bundled_media_tools':versions,'ffmpeg_encode_probe_decode':True,'destination_persisted':True,'icon_loaded':True,'compiled_code_objects_without_private_paths':count,'default_download_directory':info['default_download_directory'],'installation_tested':False,'shortcuts_tested':False,'uninstallation_tested':False,'public_download_tested':False,'clean_windows_tested':False}
report.update(impersonation_in_frozen_package=True, impersonation_target_count=len(runtime['impersonation_targets']), node_version=node_version)
(CHECKS/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2))
