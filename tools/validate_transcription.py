"""Real local HTTP audio, Whisper and exports. Input media never ships."""
import argparse
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from app.paths import media_tools


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,required=True);parser.add_argument('--frozen',action='store_true');parser.add_argument('--executable',type=Path);parser.add_argument('--short-only',action='store_true');args=parser.parse_args()
    base=ROOT/'data'/'transcription-validation'/time.strftime('%Y%m%d-%H%M%S');base.mkdir(parents=True)
    fixture=base/'http';fixture.mkdir();ffmpeg,ffprobe=media_tools()
    subprocess.run([ffmpeg,'-nostdin','-v','error','-y','-ss','60','-i',str(args.input),'-t','25','-ac','1','-ar','16000',str(fixture/'short.wav')],check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if not args.short_only:
        shutil.copy2(args.input,fixture/'podcast.wav')
        subprocess.run([ffmpeg,'-nostdin','-v','error','-y','-stream_loop','3','-i',str(args.input),'-t','2400','-c','copy',str(fixture/'long-repeated.wav')],check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(fixture)))
    threading.Thread(target=server.serve_forever,daemon=True).start();results=[]
    scenarios=[('short-gpu','short.wav','cuda',150),('short-cpu','short.wav','cpu',240)]
    if not args.short_only:scenarios += [('podcast-10min-gpu','podcast.wav','cuda',300),('long-40min-repeated-gpu','long-repeated.wav','cuda',600)]
    exe=args.executable or ROOT/'dist/HorizonteDownloader-0.7/HorizonteDownloader-0.7.exe'
    try:
        for name,filename,device,timeout in scenarios:
            identifier=uuid.uuid4().hex;state=base/name;job=dict(id=identifier,action='transcribe',url=f'http://127.0.0.1:{server.server_port}/{filename}',destination=str(base/'exports'/name),language='pt',device=device,output='both')
            job_path=base/(name+'.json');job_path.write_text(json.dumps(job),encoding='utf-8')
            command=[str(exe),'--transcribe-worker',str(job_path)] if args.frozen else [sys.executable,str(ROOT/'main.py'),'--transcribe-worker',str(job_path)]
            started=time.monotonic();process=subprocess.run(command,env=dict(os.environ,DOWNLOADER_DATA=str(state),PATH=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32')) if args.frozen else dict(os.environ,DOWNLOADER_DATA=str(state)),capture_output=True,text=True,encoding='utf-8',timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            events=[json.loads(line) for line in process.stdout.splitlines() if line.startswith('{')]
            (base/(name+'-events.json')).write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf-8')
            complete=next((event for event in events if event['event']=='complete'),None)
            result=dict(scenario=name,frozen=args.frozen,exit_code=process.returncode,seconds=round(time.monotonic()-started,3),passed=False)
            if complete:
                paths=[Path(path) for path in complete['paths']]
                assert len(paths)==2 and all(path.stat().st_size>0 for path in paths)
                text=paths[0].read_text(encoding='utf-8');srt=paths[1].read_text(encoding='utf-8')
                assert '-->' in srt and len(text)>150
                task=state/'transcription/tasks'/identifier;assert not (task/'media').exists()
                checkpoint=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'))
                rows=checkpoint['segments'];assert all(0<=s['start']<=s['end']<=complete['duration'] for s in rows)
                assert all(a['start']<=b['start'] for a,b in zip(rows,rows[1:]))
                result.update(passed=process.returncode==0,device=complete['device'],compute_type=complete['compute_type'],segments=len(rows),duration=complete['duration'],characters=len(text),last_timestamp=rows[-1]['end'],temporary_audio_removed=True,outputs=[str(p) for p in paths])
            else:result.update(error=next((e['message'] for e in reversed(events) if e['event'] in ('error','log')),process.stderr[-2000:]))
            results.append(result);print(json.dumps(result,ensure_ascii=True),flush=True)
            (base/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
            (ROOT/('transcription-validation-frozen.json' if args.frozen else 'transcription-validation-source.json')).write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    finally:server.shutdown();server.server_close()


if __name__=='__main__':main()
