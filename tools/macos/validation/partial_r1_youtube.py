"""Explicit opt-in integration check; retains owned fixtures and evidence under logs. Run from candidate/source."""
import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from yt_dlp import YoutubeDL
from app.runtime import extraction_options
from app.catalog import summarize
from app.playlists import select_playlist_format
from app.partial_download import create
from app.worker import execute
root=Path(os.environ.get('HORIZONTE_PROJECT_ROOT',str(Path.home()/'Developer/Horizonte-Downloader')))/'logs/macos-v1-0-1-r1';os.environ['DOWNLOADER_DATA']=str(root/'youtube-state')
url='https://www.youtube.com/watch?v=msDUOx00g90'
try:
 with YoutubeDL(dict(extraction_options(),quiet=True,noplaylist=True,cachedir=False,socket_timeout=20,retries=1)) as y:info=y.extract_info(url,download=False)
 catalog=summarize(info);heights=sorted({f['height'] for f in catalog['formats'] if f.get('height')})
 result=dict(url=url,id=catalog['id'],duration=catalog['duration'],offered_heights=heights,results=[])
 (root/'youtube-real-results.json').write_text(json.dumps(result,indent=2))
 for kind,container,height in [('video','mp4',720),('video','mp4',1080),('audio','mp3',None)]:
  if height and height not in heights:continue
  selected,plan=select_playlist_format(catalog,kind,container,height)
  job=dict(action='download',url=url,destination=str(root/'youtube-downloads'),kind=kind,container=container,height=height,selected_height=selected.get('height'),selected_has_video=selected['has_video'],plan=plan,clip=create(url,catalog['id'],catalog['duration'],'00:05','00:10'))
  item=execute(job);result['results'].append(item)
  (root/'youtube-real-results.json').write_text(json.dumps(result,indent=2))
except BaseException as e:
 (root/'youtube-error.txt').write_text(str(e));raise
