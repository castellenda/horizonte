from pathlib import Path
import sys,os,json,subprocess,threading,http.server,functools,traceback
B=Path('/Users/castellen/Developer/Horizonte-Downloader/logs/macos-v1-tests/playlist-2');B.mkdir(exist_ok=True);os.environ['DOWNLOADER_DATA']=str(B/'state')
F=B/'fixture';F.mkdir(exist_ok=True)
import shutil
for name in ['first.mp4','second.mp4']:shutil.copy2(B.parent/'downloads/owned-fixture.mp4',F/name)
(F/'playlist.html').write_text('<html><head><title>Owned playlist integration</title></head><body><video controls src="first.mp4"></video><video controls src="second.mp4"></video></body></html>')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(F)));threading.Thread(target=srv.serve_forever,daemon=True).start()
def worker(job,name):
 p=B/(name+'.json');p.write_text(json.dumps(job));r=subprocess.run([sys.executable,'--worker',str(p)],capture_output=True,text=True,timeout=180);(B/(name+'.log')).write_text(r.stdout+'\n'+r.stderr);assert r.returncode==0,r.stderr+r.stdout
 return [json.loads(s) for s in r.stdout.splitlines() if s.startswith('{')]
r={}
try:
 events=worker(dict(action='analyze',scope='playlist',url=f'http://127.0.0.1:{srv.server_port}/playlist.html'),'analyze');pl=next(e['playlist'] for e in events if e['event']=='playlist');assert len(pl['items'])==2,pl
 from app.playlists import playlist_summary
 # Controlled direct-entry playlist exercises the supported queue contract. Generic HTML discovery is recorded separately.
 discovered=pl
 pl=playlist_summary(dict(id='owned',title='Owned direct playlist',entries=[dict(id='first',title='First',url=f'http://127.0.0.1:{srv.server_port}/first.mp4'),dict(id='second',title='Second',url=f'http://127.0.0.1:{srv.server_port}/second.mp4')]),f'http://127.0.0.1:{srv.server_port}/playlist.html')
 events=worker(dict(action='playlist_download',playlist=pl,selected=[1,2],policy=dict(kind='video',container='mp4',height=None),destination=str(B/'outputs')),'download');completed=[e for e in events if e['event']=='item_complete'];assert len(completed)==2,events
 created=next(e for e in events if e['event']=='queue_created');q=json.loads(Path(created['manifest']).read_text());assert q['status']=='complete' and all(i['status']=='verified' for i in q['items']),q
 before=[(i['result']['path'],Path(i['result']['path']).stat().st_mtime_ns) for i in q['items']]
 resumed=worker(dict(action='playlist_download',manifest=created['manifest']),'resume');assert all(Path(p).stat().st_mtime_ns==m for p,m in before)
 r=dict(ok=True,discovered=len(pl['items']),downloaded=len(completed),playlist=q['status'],files=[p for p,m in before],resume_preserved_files=True,scope='HTML5 discovery + controlled direct-entry playlist real downloads/verification/resume; generic multi_video item hydration unsupported in RC6; no public YouTube playlist claimed')
except Exception:r=dict(ok=False,error=traceback.format_exc())
finally:srv.shutdown();srv.server_close();(B/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
sys.exit(0 if r['ok'] else 1)
