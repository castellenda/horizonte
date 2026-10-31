"""Real local smoke checks, with isolated jobs and no user downloads/transcripts changed."""
from pathlib import Path
import argparse, hashlib, http.server, json, os, sqlite3, struct, subprocess, sys, threading, time, uuid
from manage_environment import ROOT, atomic, identity, run


def user_fingerprint():
    base=Path.home()/'Library/Application Support/Horizonte Downloader'
    result={}
    for name in ['multi-downloads.json','companion-transcriptions.json']:
        p=base/name
        if p.is_file():result[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    db=base/'downloads.sqlite3'
    if db.exists():
        with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as c:
            for (table,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
                safe=table.replace('"','""')
                rows=c.execute('SELECT * FROM "'+safe+'"').fetchall()
                result['table:'+table]=hashlib.sha256(repr(sorted(rows,key=repr)).encode()).hexdigest()
    return result


def validate(app, output, private_host=False):
    app=Path(app).resolve();output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    root=ROOT/'logs/environment-validation'/uuid.uuid4().hex;root.mkdir(parents=True)
    exe=app/'Contents/MacOS/Horizon Downloader';before=user_fingerprint();started=time.monotonic()
    report=dict(ok=False,app=str(app),run=str(root),checks={},evidence={},date=time.strftime('%Y-%m-%d'))
    process=None;host=None;server=None
    env=dict(os.environ,DOWNLOADER_DATA=str(root/'state'),PYTHONDONTWRITEBYTECODE='1',
             HF_HUB_OFFLINE='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',HF_HUB_DISABLE_TELEMETRY='1')
    profile=root/'isolation.sb'
    profile.write_text('(version 1)\n(allow default)\n(deny file-read* (subpath "/opt/homebrew") (subpath '+json.dumps(str(ROOT/'source'))+'))\n(deny file-write* (subpath '+json.dumps(str(app))+'))\n')
    prefix=['/usr/bin/sandbox-exec','-f',str(profile)] if sys.platform=='darwin' else []
    def execute(arguments,name,timeout=240):
        r=subprocess.run(prefix+[str(x) for x in arguments],cwd='/private/tmp',env=env,
                         capture_output=True,text=True,timeout=timeout)
        (root/(name+'.log')).write_text(r.stdout+'\n'+r.stderr)
        if r.returncode:raise RuntimeError(name+' failed; see '+str(root/(name+'.log')))
        return r.stdout
    try:
        run(['/usr/bin/codesign','--verify','--deep','--strict',app])
        report['bundle_identity']=identity(app)
        execute([exe,'-c','from app.runtime import diagnostics; print(diagnostics())'],'runtime')
        report['checks']['startup']=True
        fixture=ROOT/'logs/macos-v1-tests/downloads/owned-fixture.mp4'
        audio=ROOT/'logs/macos-v1-tests/fixtures/two.wav'
        if not fixture.is_file() or not audio.is_file():raise ValueError('Explicit owned validation fixtures are missing; no substitutes downloaded')
        payload=fixture.read_bytes()
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_HEAD(self):self.respond(False)
            def do_GET(self):self.respond(True)
            def respond(self,body):
                if self.path!='/owned-fixture.mp4':self.send_error(404);return
                self.send_response(200);self.send_header('Content-Type','video/mp4');self.send_header('Content-Length',str(len(payload)));self.end_headers()
                if body:self.wfile.write(payload)
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        job=dict(id=uuid.uuid4().hex,action='queued_download',kind='video',container='mp4',height=None,
                 url=f'http://127.0.0.1:{server.server_port}/owned-fixture.mp4',destination=str(root/'downloads'))
        p=root/'download.json';p.write_text(json.dumps(job));text=execute([exe,'--worker',p],'download')
        events=[json.loads(x) for x in text.splitlines() if x.startswith('{')]
        complete=next(e for e in events if e.get('event')=='complete')
        if not Path(complete['path']).is_file():raise ValueError('Downloaded output missing')
        report['checks']['download']=True;report['evidence']['download']=complete
        for device in ['cpu','mlx']:
            value=dict(id=uuid.uuid4().hex,action='transcribe',device=device,source='local',file=str(audio),
                       language='pt',output='both',destination=str(root/device))
            p=root/(device+'.json');p.write_text(json.dumps(value))
            text=execute([exe,'--transcribe-worker',p],device,360)
            events=[json.loads(x) for x in text.splitlines() if x.startswith('{')]
            complete=next(e for e in events if e.get('event')=='complete')
            if complete['device']!=device or len(complete['paths'])!=2 or not all(Path(x).is_file() and Path(x).stat().st_size for x in complete['paths']):
                raise ValueError('Incorrect actual transcription backend/output')
            report['checks'][device]=True
            report['evidence'][device]=dict(device=complete['device'],compute_type=complete.get('compute_type'),paths=complete['paths'])
        if private_host:
            config=root/'host_config.macos.json'
            config.write_text(json.dumps(dict(schema=1,mode='bundle',application=str(exe),python=str(exe),source_root=str(app/'Contents/Resources/app'),data_directory=str(root/'state'))))
            env['HORIZONTE_HOST_CONFIG']=str(config)
            process=subprocess.Popen([str(exe),'--background'],env=env,cwd='/private/tmp',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        else:
            env.pop('DOWNLOADER_DATA',None)
            config=Path.home()/'Library/Application Support/Horizonte Downloader/companion/host_config.macos.json'
            env['HORIZONTE_HOST_CONFIG']=str(config)
        host=subprocess.Popen([str(app/'Contents/MacOS/Horizon-NativeHost'),'chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'],
                              env=env,cwd='/private/tmp',stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        def request(command):
            packet=json.dumps(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command)).encode()
            host.stdin.write(struct.pack('<I',len(packet))+packet);host.stdin.flush()
            # A bounded read cannot leave a validation hanging indefinitely.
            import select
            ready,_,_=select.select([host.stdout],[],[],20)
            if not ready:raise TimeoutError('Native host response timeout')
            header=host.stdout.read(4)
            if len(header)!=4:raise ValueError('Native host closed unexpectedly')
            size=struct.unpack('<I',header)[0]
            if not 0<size<1024*1024:raise ValueError('Invalid frame size')
            return json.loads(host.stdout.read(size))
        deadline=time.monotonic()+25
        while True:
            response=request('ping')
            if response.get('connected'):break
            if not private_host:
                response=request('open')
                if response.get('connected'):break
            if time.monotonic()>deadline:raise TimeoutError('App/Companion did not connect')
            time.sleep(.1)
        report['checks']['companion']=True;report['evidence']['host']=response
        after=user_fingerprint()
        report['checks']['user_data_preserved']=before==after
        report['evidence']['user_data_hashes_unchanged']=before==after
        if before!=after:raise ValueError('User data changed during validation; review before approval')
        report['ok']=True
    except BaseException as error:
        report['error']=str(error)
    finally:
        if host:
            if host.stdin:host.stdin.close()
            try:host.wait(timeout=5)
            except subprocess.TimeoutExpired:host.terminate();host.wait(timeout=5)
        if process:
            # Only the test-only, private-namespace process started above is stopped.
            process.terminate();process.wait(timeout=15)
        if server:server.shutdown();server.server_close()
        report['seconds']=round(time.monotonic()-started,2)
        atomic(output,report)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--app',required=True);parser.add_argument('--output',required=True);parser.add_argument('--private-host',action='store_true');args=parser.parse_args()
    result=validate(args.app,args.output,args.private_host);print(json.dumps(result,ensure_ascii=False,indent=2));sys.exit(0 if result['ok'] else 1)
