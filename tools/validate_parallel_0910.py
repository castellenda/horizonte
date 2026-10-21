"""Owned HTTP fixtures, real existing engines, real IPC and isolated QA state."""
import argparse,hashlib,json,os,subprocess,sys,threading,time,uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from companion.windows import exchange
from app import transcription_project as projects

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--app');parser.add_argument('--simple-only',action='store_true');args=parser.parse_args()
    base=Path(args.output).resolve();base.mkdir(parents=True,exist_ok=True)
    executable=Path(args.app).resolve() if args.app else Path(sys.executable)
    state=executable.parent/'qa-state' if args.app else base/'state'
    if (state/'companion-transcriptions.json').exists():raise RuntimeError('Fresh QA state required')
    state.mkdir(parents=True,exist_ok=True);os.environ['DOWNLOADER_DATA']=str(state)
    env=dict(os.environ);env.pop('QT_QPA_PLATFORM',None);env.pop('QT_SCALE_FACTOR',None)
    media=base/'video.mp4'
    subprocess.run([str(ROOT/'bin/ffmpeg.exe'),'-nostdin','-v','error','-n','-f','lavfi','-i','testsrc=size=320x180:rate=24','-i',str(ROOT/'data/diarization-095/fixtures/two.wav'),'-shortest','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',str(media)],check=True)
    payload=media.read_bytes();speech=(ROOT/'data/diarization-095/fixtures/two.wav').read_bytes();release=threading.Event();requests=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*unused):pass
        def do_HEAD(self):self.serve(True)
        def do_GET(self):self.serve(False)
        def serve(self,head):
            requests.append(dict(path=self.path,method=self.command,time=time.time()))
            if 'missing' in self.path:self.send_error(404);return
            wav=self.path.endswith('.wav');data=speech if wav else payload
            self.send_response(200);self.send_header('Content-Type','audio/wav' if wav else 'video/mp4');self.send_header('Content-Length',str(len(data)));self.end_headers()
            if head:return
            try:
                for offset in range(0,len(data),4096):
                    self.wfile.write(data[offset:offset+4096]);self.wfile.flush()
                    if 'held' in self.path and offset>=16384:release.wait(300)
                    if 'speech' in self.path:time.sleep(.02)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}'
    def send(command='ping',**values):return exchange(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**values),5000)
    def observed():return json.loads((state/'qa-observed.json').read_text(encoding='utf-8'))
    def control(**values):
        temp=state/'control.tmp';temp.write_text(json.dumps(dict(nonce=uuid.uuid4().hex,**values)),encoding='utf-8');os.replace(temp,state/'qa-control.json');time.sleep(.3)
    report=dict(passed=False,frozen=bool(args.app),checks={},samples=[],results=[]);lastsample=0
    def wait(fn,label,seconds=300):
        nonlocal lastsample
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            try:
                snapshot=observed()
                if time.monotonic()-lastsample>=1:report['samples'].append(snapshot);lastsample=time.monotonic()
                value=fn()
                if value:return value
            except (OSError,ValueError,KeyError):pass
            time.sleep(.15)
        raise RuntimeError('Timeout '+label)
    def status(identity):return send('transcript_status',task_id=identity)['task']
    def finish(identity):
        task=wait(lambda:(value if (value:=status(identity))['state'] in ('completed','failed','cancelled','interrupted') else None),'transcription completion')
        if task['state']!='completed':raise RuntimeError('Transcription failed: '+json.dumps(task))
        report['results'].append(task);return task
    def download(identity,statewanted='completed'):
        return next((t for t in observed()['tasks'] if t['id']==identity and t['state']==statewanted),None)
    def transcribe(speakers=False,timecodes=False,path='/speech.wav'):
        result=send('transcribe',url=url+path,speakers=speakers,timecodes=timecodes)
        if not result.get('ok'):raise RuntimeError(json.dumps(result))
        return result['task_id']
    process=None
    try:
        command=[str(executable)]+([] if args.app else [str(ROOT/'main.py')])+['--qa-observe']
        process=subprocess.Popen(command,cwd=executable.parent if args.app else ROOT,env=env,stdout=subprocess.DEVNULL,stderr=open(base/'app-error.log','ab'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        wait(lambda:send().get('connected'),'startup',30);control(destination=str(base/'downloads'),transcription_destination=str(base/'transcripts'),transcription_language='pt',transcription_device='auto')
        first=transcribe();wait(lambda:observed()['transcription_active']==first,'transcription active')
        duplicate=send('transcribe',url=url+'/speech.wav',speakers=False,timecodes=False);assert duplicate['code']=='TRANSCRIPTION_BUSY'
        one=send('enqueue',url=url+'/quick.mp4')['task_ids'][0];wait(lambda:download(one),'download during transcription')
        assert status(first)['state']=='processing';report['checks']['download_completes_while_transcription_continues']=True
        control(hide=True);wait(lambda:not observed()['visible'],'hidden');finish(first);assert not observed()['visible'];report['checks']['hidden_transcription_continues']=True
        # Reverse order: real HTTP transfer remains active until its server releases.
        two=send('enqueue',url=url+'/held.mp4')['task_ids'][0];wait(lambda:download(two,'downloading'),'download transfer')
        second=transcribe();wait(lambda:observed()['transcription_active']==second and observed()['download_worker_pid'] and observed()['transcription_worker_pid'],'two independent worker pids')
        both=observed();assert both['download_worker_pid']!=both['transcription_worker_pid'];report['checks']['independent_workers_reverse_order']=both
        failed_download=send('enqueue',url=url+'/missing.mp4')['task_ids'][0]
        finish(second);assert download(two,'downloading');report['checks']['transcription_completes_while_download_continues']=True
        release.set();wait(lambda:download(two),'released download');wait(lambda:download(failed_download,'failed'),'download failure')
        # Download failure during a new transcription does not cancel the latter.
        third=transcribe();bad=send('enqueue',url=url+'/missing-2.mp4')['task_ids'][0];wait(lambda:download(bad,'failed'),'download failure while ASR active');assert status(third)['state']=='processing';finish(third)
        report['checks']['download_failure_does_not_cancel_transcription']=True
        release.clear();four=send('enqueue',url=url+'/held-again.mp4')['task_ids'][0];wait(lambda:download(four,'downloading'),'download for extraction error')
        badtrans=transcribe(path='/missing.wav');wait(lambda:status(badtrans)['state']=='failed','transcription extraction failure');assert download(four,'downloading');release.set();wait(lambda:download(four),'download after ASR error')
        report['checks']['transcription_failure_does_not_cancel_download']=True
        # Known language incompatibility is rejected before spawning any worker.
        control(transcription_language='en');result=send('transcribe',url=url+'/speech.wav',speakers=True,timecodes=True);assert result['code']=='ADVANCED_LANGUAGE_UNSUPPORTED';assert observed()['transcription_active'] is None
        control(transcription_language='pt');report['checks']['advanced_language_rejected_before_start']=True
        if not args.simple_only:
            for speakers,timecodes in ((False,True),(True,False),(True,True)):
                identity=transcribe(speakers,timecodes);task=finish(identity)
                assert task['speakers']==speakers and task['timecodes']==timecodes
                report['checks'][f'advanced_{speakers}_{timecodes}']=True
        # Copy the full real project with chunk verification; Open never restarts ML.
        cursor=0;token=None;parts=[]
        while True:
            value=send('transcript_text',task_id=first,cursor=cursor,**({'copy_token':token} if token else {}));assert value['ok'];parts.append(value['text']);token=value['copy_token'];cursor=value['next_cursor']
            if cursor is None:break
        project_path=state/'transcription/projects'/first/'project.json';project=projects.load(project_path);text=''.join(parts)
        assert text==projects.render(project,False,False)[0];assert hashlib.sha256(text.encode()).hexdigest()==value['sha256'];assert len(text)>30
        assert send('transcript_open',task_id=first)['ok'];wait(lambda:observed()['visible'] and observed()['project_id']==first,'project restores');assert observed()['transcription_active'] is None
        for width,height in ((1672,1000),(1100,800),(850,650)):control(resize=[width,height],capture=f'transcription-{width}.png')
        report['checks']['full_copy_exact_project_open_no_reprocessing']=dict(task_id=first,characters=len(text),sha256=value['sha256'])
        control(exit=True);process.wait(20)
        # Durable result survives process restart, with same task/project identifiers.
        process=subprocess.Popen(command+['--background'],cwd=executable.parent if args.app else ROOT,env=env,stdout=subprocess.DEVNULL,stderr=open(base/'app-error.log','ab'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        wait(lambda:send().get('connected'),'restart',30);assert status(first)['state']=='completed';assert not observed()['visible'];assert send('transcript_text',task_id=first,cursor=0)['text']==parts[0]
        report['checks']['durable_result_after_restart']=True;control(exit=True);process.wait(20);report['passed']=True
    except Exception as exc:
        import traceback
        report['error']=traceback.format_exc()
    finally:
        release.set()
        if process and process.poll() is None:
            try:control(exit=True);process.wait(12)
            except Exception:subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        server.shutdown();report['requests']=requests;(base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('requests','samples')}));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
