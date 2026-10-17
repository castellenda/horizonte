"""Real local media, original-file hashes, offline Whisper and recovery."""
import argparse,hashlib,json,os,subprocess,sys,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app.paths import media_tools

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--frozen',type=Path);parser.add_argument('--short-only',action='store_true');args=parser.parse_args()
    base=ROOT/'data/v07-local'/time.strftime('%Y%m%d-%H%M%S');fixtures=base/'fixtures';fixtures.mkdir(parents=True)
    original=ROOT.parent/'4k-downloader-0.6/data/transcription-validation'
    speech=sorted(original.glob('*/http/short.wav'))[-1]
    podcast=sorted(original.glob('*/http/podcast.wav'))[-1]
    ffmpeg,ffprobe=media_tools();flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    def convert(output,extra,video=False):
        command=[ffmpeg,'-nostdin','-v','error','-y']
        if video:command+=['-f','lavfi','-i','color=c=green:s=160x90:r=5','-i',str(speech),'-map','0:v:0','-map','1:a:0','-t','25']
        else:command+=['-i',str(speech),'-vn']
        subprocess.run(command+extra+[str(output)],check=True,capture_output=True,creationflags=flags)
    plans=[('wav',['-c:a','pcm_s16le'],False),('mp3',['-c:a','libmp3lame','-b:a','128k'],False),('m4a',['-c:a','aac','-b:a','128k'],False),('flac',['-c:a','flac'],False),('opus',['-c:a','libopus','-b:a','64k'],False),('mp4',['-c:v','libx264','-preset','ultrafast','-c:a','aac'],True),('mkv',['-c:v','libx264','-preset','ultrafast','-c:a','aac'],True),('mov',['-c:v','libx264','-preset','ultrafast','-c:a','aac'],True),('webm',['-c:v','libvpx-vp9','-deadline','realtime','-cpu-used','8','-c:a','libopus'],True),('avi',['-c:v','mpeg4','-c:a','libmp3lame'],True)]
    results=[]
    def save():
        report=dict(frozen=bool(args.frozen),results=results,passed=all(row['passed'] for row in results),fixture_note='Clean Portuguese speech; long fixture repeats the existing ten-minute recording.')
        (base/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        (ROOT/('validation-v07-local-frozen.json' if args.frozen else 'validation-v07-local-source.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    def worker(path,output='both',device='cuda',expect_error=False,cancel=False,job=None,offline=False,name=None):
        state=base/(name or (path.suffix.lstrip('.')+'-'+device));state.mkdir(exist_ok=True)
        job=job or dict(id=uuid.uuid4().hex,action='transcribe',source='local',file=str(path),url='',destination=str(base/'exports'),language='pt',device=device,output=output)
        job_file=state/'job.json';job_file.write_text(json.dumps(job,ensure_ascii=False),encoding='utf-8')
        command=([str(args.frozen)] if args.frozen else [sys.executable,str(ROOT/'main.py')])+['--transcribe-worker',str(job_file)]
        env=dict(os.environ,DOWNLOADER_DATA=str(state/'state'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HTTP_PROXY='http://127.0.0.1:9',HTTPS_PROXY='http://127.0.0.1:9',NO_PROXY='')
        if device=='auto':env['CUDA_VISIBLE_DEVICES']='-1'
        if offline and not args.frozen:
            # Block Python networking in this worker, in addition to offline
            # model flags and unreachable per-process proxies. No firewall edits.
            guard=state/'offline.py'
            guard.write_text("import socket,runpy,sys\nsys.path.insert(0,"+repr(str(ROOT))+")\ndef blocked(*args,**kwargs):raise RuntimeError('Unexpected network request during local transcription')\nsocket.socket.connect=blocked\nsocket.create_connection=blocked\nsys.argv="+repr([str(ROOT/'main.py'),'--transcribe-worker',str(job_file)])+"\nrunpy.run_path(sys.argv[0],run_name='__main__')\n",encoding='utf-8')
            command=[sys.executable,str(guard)]
        before=sha(path) if path.is_file() else None;started=time.monotonic();events=[];cancelled=False;max_temp=0
        process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',env=env,creationflags=flags)
        task=state/'state/transcription/tasks'/job['id']
        for line in process.stdout:
            if time.monotonic()-started>900:process.kill();raise TimeoutError(name)
            if not line.startswith('{'):continue
            event=json.loads(line);events.append(event)
            if (task/'media').exists():max_temp=max(max_temp,sum(p.stat().st_size for p in (task/'media').glob('*') if p.is_file()))
            if cancel and not cancelled and (task/'checkpoint.json').exists():
                checkpoint=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'))
                if checkpoint['blocks']:(task/'cancel').touch();cancelled=True
        code=process.wait(timeout=30);stderr=process.stderr.read();after=sha(path) if path.is_file() else None
        (state/'events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf-8');(state/'stderr.log').write_text(stderr,encoding='utf-8')
        complete=next((event for event in events if event['event']=='complete'),None)
        row=dict(name=name or state.name,exit_code=code,seconds=round(time.monotonic()-started,3),source_preserved=before==after,temporary_media_removed=not (task/'media').exists(),maximum_temporary_bytes=max_temp,passed=False)
        assert before==after,'Original source changed'
        if cancel:
            assert cancelled and code==2 and not complete
            checkpoint=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'));assert checkpoint['blocks'] and len(checkpoint['blocks'])<2
            row.update(passed=True,committed_blocks=checkpoint['blocks'])
        elif expect_error:
            assert code==1 and not complete and any(e['event']=='error' for e in events)
            row.update(passed=True,error=next(e['message'] for e in events if e['event']=='error'))
        else:
            assert code==0 and complete,(row,events[-3:],stderr)
            paths=[Path(p) for p in complete['paths']];assert all(p.is_file() for p in paths)
            text='\n'.join(p.read_text(encoding='utf-8') for p in paths)
            assert len(text)>100
            assert len(paths)==(2 if output=='both' else 1)
            if output in ('both','srt'):assert '-->' in text
            checkpoint=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'))
            assert len(checkpoint['blocks'])==len(set(checkpoint['blocks']))
            assert all(0<=s['start']<=s['end']<=complete['duration'] for s in checkpoint['segments'])
            assert all(a['start']<=b['start'] for a,b in zip(checkpoint['segments'],checkpoint['segments'][1:]))
            row.update(passed=True,device=complete['device'],compute_type=complete['compute_type'],duration=complete['duration'],segments=complete['segments'],characters=len(text),outputs=[str(p) for p in paths])
            if device=='auto':assert complete['device']=='cpu'
        assert row['temporary_media_removed'];results.append(row);save();print(json.dumps(row,ensure_ascii=True),flush=True)
        return task,job,row
    for index,(extension,options,video) in enumerate(plans if not args.short_only else [plans[0],plans[5]]):
        file=fixtures/('Podcast — áudio 東京.'+extension);convert(file,options,video)
        worker(file,output=('txt' if extension=='mp3' else 'srt' if extension=='m4a' else 'both'),name='local-'+extension,offline=extension=='wav')
    worker(fixtures/'Podcast — áudio 東京.wav',device='cpu',name='explicit-cpu')
    worker(fixtures/'Podcast — áudio 東京.wav',device='auto',name='auto-cpu-fallback')
    corrupt=fixtures/'corrupt.mp4';corrupt.write_bytes(b'this is not a video')
    worker(corrupt,expect_error=True,name='corrupt-file')
    worker(fixtures/'missing.wav',expect_error=True,name='missing-file')
    silent=fixtures/'silent-video.mp4'
    subprocess.run([ffmpeg,'-nostdin','-v','error','-y','-f','lavfi','-i','color=s=160x90:d=1','-an','-c:v','libx264',str(silent)],check=True,capture_output=True,creationflags=flags)
    worker(silent,expect_error=True,name='video-without-audio')
    if not args.short_only:
        task,job,row=worker(podcast,cancel=True,name='cancel-local')
        checkpoint=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'));committed=list(checkpoint['segments'])
        (task/'cancel').unlink();resumed=json.loads((task/'task.json').read_text(encoding='utf-8'))
        _,_,resumed_row=worker(podcast,job=resumed,name='cancel-local')
        after=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'))
        assert all(segment in after['segments'] for segment in committed);assert len(after['blocks'])==2
        results[-1]['resumed_committed_blocks_without_repeating']=True;save()
        # Existing exports are preserved even when the same completed task is rerun.
        old_outputs={p:sha(Path(p)) for p in resumed_row['outputs']}
        worker(podcast,job=resumed,name='cancel-local')
        assert all(sha(Path(p))==value for p,value in old_outputs.items())
        results[-1]['previous_exports_preserved']=True;save()
        long=fixtures/'podcast-2h-repeated.wav'
        subprocess.run([ffmpeg,'-nostdin','-v','error','-y','-stream_loop','11','-i',str(podcast),'-t','7200','-ac','1','-ar','16000','-c:a','pcm_s16le',str(long)],check=True,capture_output=True,creationflags=flags)
        _,_,row=worker(long,name='two-hour-local-repeated',offline=True)
        assert row['duration']>=7199 and row['maximum_temporary_bytes']<12*1024*1024
    save();print(base)
if __name__=='__main__':main()
