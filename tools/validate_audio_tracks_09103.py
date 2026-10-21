"""Controlled extractor metadata, real HTTP, yt-dlp, FFmpeg and final PCM evidence."""
import json,os,sys,subprocess,threading,traceback,uuid
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
base=ROOT/'data/companion-09103/audio-tracks';base.mkdir(parents=True,exist_ok=True)
os.environ['DOWNLOADER_DATA']=str(base/'state')
from app.paths import media_tools
ffmpeg,ffprobe=media_tools()
for name,hz in [('original',440),('dub',880),('ptpt',660)]:
    subprocess.run([ffmpeg,'-nostdin','-v','error','-y','-f','lavfi','-i',f'sine=frequency={hz}:duration=3','-c:a','aac',str(base/(name+'.m4a'))],check=True)
subprocess.run([ffmpeg,'-nostdin','-v','error','-y','-f','lavfi','-i','color=black:s=160x90:d=3','-an','-c:v','libx264',str(base/'video.mp4')],check=True)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(base)));threading.Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}';run_id=uuid.uuid4().hex[:8]
from yt_dlp import YoutubeDL as RealYDL
from yt_dlp.extractor.common import InfoExtractor
class TracksIE(InfoExtractor):
    _VALID_URL=r'http://127\.0\.0\.1:\d+/track-case/(?P<id>[\w-]+)'
    def _real_extract(self,url):
        formats=[dict(format_id='v',url=origin+'/video.mp4',ext='mp4',vcodec='avc1',acodec='none',width=160,height=90)]
        for name,lang,note,pref in [('original','en','English (original)',0),('ptpt','pt-PT','Portuguese Portugal',1),('dub','pt-BR','Portuguese dubbed',5)]:
            formats.append(dict(format_id=name,url=origin+'/'+name+'.m4a',ext='m4a',vcodec='none',acodec='mp4a.40.2',language=lang,format_note=note,language_preference=pref,abr=128))
        return dict(id=self._match_id(url),title='Controlled tracks '+self._match_id(url),duration=3,language='pt',formats=formats)
class YDL(RealYDL):
    def __init__(self,*a,**kw):super().__init__(*a,auto_init=False,**kw);self.add_info_extractor(TracksIE(self));self.add_default_info_extractors()
def frequency(path):
    import numpy as np
    raw=subprocess.check_output([ffmpeg,'-nostdin','-v','error','-i',str(path),'-t','2','-ac','1','-ar','16000','-f','f32le','pipe:1'])
    samples=np.frombuffer(raw,dtype='<f4');return round(float(np.fft.rfftfreq(len(samples),1/16000)[np.argmax(abs(np.fft.rfft(samples)))]),1)
from app import worker
from app.transcription import extract_audio
report=dict(passed=False,controlled_extractor=True,real_media=True,outputs=[])
try:
    with patch('yt_dlp.YoutubeDL',YDL):
        for fmt in ('mp4','mkv','mp3','m4a'):
            for lang,hz in [(None,440),('pt-PT',660)]:
                events=[];job=dict(action='queued_download',url=origin+'/track-case/'+fmt+str(hz)+'-'+run_id,kind='audio' if fmt in ('mp3','m4a') else 'video',container=fmt,height=None,destination=str(base/'outputs'),audio_language=lang)
                with patch('app.worker.emit',side_effect=lambda e,**v:events.append((e,v))):worker.execute(job)
                result=next(v for e,v in events if e=='complete');path=Path(result['path']);actual=frequency(path);assert abs(actual-hz)<2,(fmt,lang,actual)
                report['outputs'].append(dict(format=fmt,requested_language=lang,path=str(path),frequency_hz=actual,audio_logs=[v['message'] for e,v in events if e=='log' and v['message'].startswith('Audio selected')]))
                print(fmt,lang,actual,flush=True)
        for lang,hz in [(None,440),('pt-BR',880)]:
            media=base/('transcription-'+str(hz)+'-'+run_id);media.mkdir(exist_ok=True);events=[]
            path,metadata=extract_audio(dict(url=origin+'/track-case/transcript'+str(hz)+'-'+run_id,action='transcribe',audio_language=lang),media,lambda e,**v:events.append((e,v)),lambda:None)
            actual=frequency(path);assert abs(actual-hz)<2,(lang,actual)
            report['outputs'].append(dict(role='transcription',frequency_hz=actual,metadata=metadata,path=str(path)))
    report['passed']=True
except Exception:report['error']=traceback.format_exc()
finally:server.shutdown()
(base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report));raise SystemExit(not report['passed'])
