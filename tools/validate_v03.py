"""Real local-media regression for unknown-codec MP4 and selected multi-video posts."""
import copy,datetime,json,os,subprocess,sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
from yt_dlp import YoutubeDL
from app import worker
from app.catalog import automatic_selection
from app.paths import media_tools
from app.playlists import playlist_summary

ffmpeg,ffprobe=media_tools();base=ROOT/'data/compatibility-0.7';base.mkdir(parents=True,exist_ok=True)
output=base/datetime.datetime.now().strftime('%Y%m%d-%H%M%S');output.mkdir()
sources=ROOT/'data/validation-0.7/sources'
def command(args):
 r=subprocess.run([str(a) for a in args],capture_output=True,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=120)
 if r.returncode:raise RuntimeError(r.stderr)
 return r.stdout
formats=[]
for height in (240,480):
 path=output/f'owned-{height}.mp4'
 command([ffmpeg,'-nostdin','-v','error','-i',sources/'v720-25.mp4','-i',sources/'audio.m4a','-map','0:v','-map','1:a','-vf',f'scale=-2:{height}','-c:v','libx264','-preset','ultrafast','-c:a','copy','-shortest',path])
 formats.append({'format_id':f'{height}p','url':path.as_uri(),'height':height,'width':round(height*16/9),'vcodec':'unknown','acodec':'unknown','ext':'mp4'})
fixture={'id':'owned-muxed','title':'Owned unknown codecs','duration':1,'formats':formats}
events=[];records=[]
def extract(ydl,url,download=True,**kwargs):
 ydl.params['enable_file_urls']=True
 info=copy.deepcopy(fixture)
 info.setdefault('extractor_key','Twitter' if info.get('extractor')=='twitter' else 'Generic')
 for entry in info.get('entries',[]):
  entry.setdefault('extractor_key','Twitter');entry.setdefault('extractor','twitter')
 return ydl.process_ie_result(info,download=download)
def emit(e,**v):events.append(dict(event=e,**v))
with patch.object(YoutubeDL,'extract_info',extract),patch('app.worker.emit',emit):
 for height in (240,480):
  events.clear();worker.execute({'action':'analyze','url':'https://example.invalid/owned'})
  c=next(e['catalog'] for e in events if e['event']=='catalog');selected,plan=automatic_selection(c,'video','mp4',height)
  result=worker.execute({'action':'download','url':'https://example.invalid/owned','kind':'video','container':'mp4','destination':str(output/f'muxed-{height}'),'plan':plan})
  assert result['verification']['audio'] and result['verification']['video']
  assert result['verification']['decoded_without_errors'] and result['verification']['start_delta_seconds']<.05
  records.append({'scenario':f'unknown-muxed-{height}','verification':result['verification']})
 # A post represented by the native extractor as a playlist, with full metadata.
 entries=[]
 for index in (1,2):
  entries.append({'id':f'owned-{index}','title':f'Owned post item {index}','duration':1,'playlist_index':index,'formats':[
   {'format_id':'video','url':(sources/'v720-25.mp4').as_uri(),'ext':'mp4','height':720,'width':1280,'vcodec':'avc1','acodec':'none'},
   {'format_id':'audio','url':(sources/'audio.m4a').as_uri(),'ext':'mp4','vcodec':'none','acodec':'unknown','abr':128}]})
 fixture={'_type':'playlist','extractor':'twitter','id':'owned-post','title':'Owned post','entries':entries}
 post_url='https://x.com/example/status/1234567890'
 playlist=playlist_summary(fixture,post_url)
 # Respect native yt-dlp playlist_items filtering and verify item 2 really wins.
 result=worker.execute({'action':'playlist_download','playlist':playlist,'selected':[2],'policy':{'kind':'video','container':'mp4','height':720},'destination':str(output/'post')})
 assert len(result['items'])==1 and result['items'][0]['status']=='verified'
 item=result['items'][0];assert item['result']['title']=='Owned post item 2';assert Path(item['result']['path']).name.startswith('0002 - ')
 assert item['result']['verification']['audio'] and item['result']['verification']['decoded_without_errors']
 records.append({'scenario':'native-playlist-second-post-video','verification':item['result']['verification'],'correct_item':True})
report={'metadata_fixture':True,'real_local_transfers_and_ffmpeg':True,'public_platform_tested':False,'scenarios':records}
(base/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
