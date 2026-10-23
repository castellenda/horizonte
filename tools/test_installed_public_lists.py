import os,sys,json,subprocess,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];I=R.parent/'Builds-e-Instaladores/Teste-RC4';O=R/'data/rc4-installed-tests';EXE=I/'HorizonteDownloader-1.0.0.4.exe'
env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PATH=os.environ['SystemRoot']+';'+os.environ['SystemRoot']+'\\System32')
for key in ('PYTHONPATH','PYTHONHOME','DOWNLOADER_DATA','SSL_CERT_FILE','REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE','NODE_EXTRA_CA_CERTS'):env.pop(key,None)
report=dict(passed=False,cases=[],max_downloads_per_list=2,via='actual installed executable, existing playlist worker/FIFO; not browser popup')
urls=[('mix','https://www.youtube.com/watch?v=NJi6ts5D5s8&list=RDEMmH_-bTjGciVIiWf6odw9OA&start_radio=1'),('playlist','https://www.youtube.com/watch?v=UuaiMZu0_0U&list=PL-Yk6AuaitGcx3Xc1YCp-bGOXG0wbw67z')]
def worker(job,label,timeout):
 path=O/(label+'-job.json');path.write_text(json.dumps(job),encoding='utf-8');p=subprocess.run([str(EXE),'--worker',str(path)],cwd=I,env=env,capture_output=True,timeout=timeout)
 (O/(label+'.log')).write_bytes(p.stdout+p.stderr)
 events=[json.loads(line) for line in p.stdout.splitlines() if line.startswith(b'{')];return p.returncode,events
try:
 for label,address in urls:
  row=dict(type=label,url=address);report['cases'].append(row)
  code,events=worker(dict(action='analyze',url=address,scope='mix' if label=='mix' else 'playlist',**({'mix_limit':10} if label=='mix' else {})),label+'-analysis',240)
  playlist=next((e['playlist'] for e in events if e.get('event')=='playlist'),None)
  row['analysis_returncode']=code;row['analysis_errors']=[e for e in events if e.get('event')=='error']
  if code or not playlist:row['passed']=False;continue
  selected=[x['index'] for x in playlist['items'] if x['available']][:2];assert 0<len(selected)<=2
  row.update(title=playlist['title'],enumerated=playlist['count'],selected=selected)
  code,events=worker(dict(action='playlist_download',playlist=playlist,selected=selected,policy=dict(kind='video',container='mp4',height=144),destination=str(O/'public-lists')),label+'-download',600)
  done=next((e for e in events if e.get('event')=='queue_complete'),None);row['completion']=done;row['returncode']=code;row['passed']=code==0 and done is not None and done['verified']==len(selected) and done['failed']==0
  row['files']=[]
  if done:
   manifest=json.loads(Path(done['manifest']).read_text());assert len(manifest['items'])<=2
   for item in manifest['items']:
    if item['status']=='verified':
     output=Path(item['result']['path']);assert output.is_file();row['files'].append(dict(title=item['title'],path=str(output),bytes=output.stat().st_size,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),verification=item['result']['verification']))
 report['passed']=all(c.get('passed') for c in report['cases']) and len(report['cases'])==2
except Exception:
 import traceback;report['error']=traceback.format_exc()
finally:
 (O/'public-lists.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True))
raise SystemExit(not report['passed'])
