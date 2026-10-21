"""Real workers, queue, pipe and lifecycle; only an owned HTTP server/state."""
import argparse,json,os,subprocess,sys,threading,time,uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from companion.windows import exchange
from companion.protocol import encode,read_frame


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--app');args=parser.parse_args()
    base=Path(args.output).resolve();base.mkdir(parents=True,exist_ok=True)
    executable=Path(args.app).resolve() if args.app else Path(sys.executable)
    state=executable.parent/'qa-state' if args.app else base/'state'
    os.environ['DOWNLOADER_DATA']=str(state);state.mkdir(parents=True,exist_ok=True)
    if (state/'multi-downloads.json').exists():raise RuntimeError('Use fresh isolated QA state')
    env=dict(os.environ);env.pop('QT_QPA_PLATFORM',None);env.pop('QT_SCALE_FACTOR',None)
    media=base/'sample.mp4'
    subprocess.run([str(ROOT/'bin/ffmpeg.exe'),'-nostdin','-v','error','-n','-f','lavfi','-i','testsrc=size=320x180:rate=24',
                    '-f','lavfi','-i','sine=frequency=440:sample_rate=16000','-t','6','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',str(media)],check=True)
    payload=media.read_bytes();http_requests=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*unused):pass
        def do_GET(self):
            http_requests.append(self.path)
            if self.path.endswith('.mp4'):
                self.send_response(200);self.send_header('Content-Type','video/mp4');self.send_header('Content-Length',str(len(payload)));self.end_headers()
                try:
                    for start in range(0,len(payload),2048):self.wfile.write(payload[start:start+2048]);self.wfile.flush();time.sleep(.06)
                except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
            else:self.send_error(404)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    def request(command='ping',**values):return dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**values)
    def wait(fn,label,seconds=50):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            try:
                value=fn()
                if value:return value
            except (OSError,ValueError,KeyError):pass
            time.sleep(.12)
        raise RuntimeError('Timeout '+label)
    def observed():return json.loads((state/'qa-observed.json').read_text(encoding='utf-8'))
    def send(command='ping',**values):return exchange(request(command,**values),5000)
    def control(**values):
        value=dict(nonce=uuid.uuid4().hex,**values);tmp=state/'control.tmp';tmp.write_text(json.dumps(value),encoding='utf-8');os.replace(tmp,state/'qa-control.json');time.sleep(.3)
    process=None;report=dict(passed=False,frozen=bool(args.app),checks={},requests=[])
    def start(background=True):
        nonlocal process
        previous=None
        try:previous=observed()['pid']
        except OSError:pass
        command=[str(executable)]+([] if args.app else [str(ROOT/'main.py')])+['--qa-observe']+(['--background'] if background else [])
        process=subprocess.Popen(command,cwd=executable.parent if args.app else ROOT,env=env,stdout=subprocess.DEVNULL,stderr=open(base/'app-error.log','ab'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        wait(lambda:observed()['pid']!=previous and send().get('connected'),'normal main startup')
    def complete(identity):
        return next((t for t in observed()['tasks'] if t['id']==identity and t['state']=='completed' and t['available']),None)
    try:
        start(False);control(destination=str(base/'exports'));first=send('enqueue',url=f'http://127.0.0.1:{server.server_port}/one.mp4');assert first['persisted']
        identity=first['task_ids'][0];wait(lambda:observed()['active']==identity,'visible queue worker');control(hide=True)
        wait(lambda:not observed()['visible'],'X hides');wait(lambda:complete(identity),'hidden real download')
        assert observed()['tray_visible'] and observed()['history']==1
        report['checks']['visible_to_hidden_worker_and_history']=True
        pid=observed()['pid'];second=send('enqueue',url=f'http://127.0.0.1:{server.server_port}/two.mp4');wait(lambda:complete(second['task_ids'][0]),'second hidden download')
        assert observed()['pid']==pid and not observed()['visible'];report['checks']['hidden_enqueue_same_instance']=True
        command=[str(executable)]+([] if args.app else [str(ROOT/'main.py')])
        subprocess.run(command+['--background'],env=env,cwd=ROOT,timeout=15,check=True);assert not observed()['visible']
        subprocess.run(command,env=env,cwd=ROOT,timeout=15,check=True);wait(lambda:observed()['visible'],'second normal launch restores')
        assert observed()['pid']==pid;report['checks']['single_instance_normal_and_silent_invocation']=True
        control(auto=False);third=send('enqueue',url=f'http://127.0.0.1:{server.server_port}/three.mp4');time.sleep(.6)
        assert observed()['active'] is None;report['checks']['auto_off_persists_without_worker']=True
        control(pause=True,auto=True);fourth=send('enqueue',url=f'http://127.0.0.1:{server.server_port}/four.mp4');assert fourth['queue_state']=='paused'
        assert observed()['active'] is None
        for width,height in ((1672,1000),(1100,800),(850,650)):control(settings=True,resize=[width,height],capture=f'settings-{width}.png')
        control(exit=True);process.wait(timeout=15);report['checks']['complete_exit']=True
        start(True);assert not observed()['visible'] and observed()['paused'] and observed()['active'] is None
        assert observed()['history']==2;report['checks']['restart_preserves_pause_and_never_starts_old_tasks']=True
        opened=send('open',url=f'http://127.0.0.1:{server.server_port}/open.mp4');assert opened['ok']
        wait(lambda:observed()['visible'],'explicit Open restores');assert observed()['active'] is None
        report['checks']['open_restores_without_download']=True
        control(pause=False);wait(lambda:complete(fourth['task_ids'][0]),'explicit resume FIFO');assert complete(third['task_ids'][0])
        report['checks']['manual_resume_fifo']=True
        report['history']=observed()['history'];report['final_pid']=observed()['pid'];report['passed']=True
        control(exit=True);process.wait(timeout=15)
    except Exception as exc:report['error']=repr(exc)
    finally:
        if process and process.poll() is None:
            try:control(exit=True);process.wait(timeout=12)
            except Exception:
                subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        server.shutdown();report['requests']=http_requests;(base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report));return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
