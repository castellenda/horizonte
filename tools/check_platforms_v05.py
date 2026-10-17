"""Bounded extraction attempts with the packaged application, no credentials.

The TikTok URL comes from the supplied reference. Remaining provider smoke
URLs are public extractor test samples. No result is inferred from routing.
"""
import json
import os
import subprocess
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
EXE=ROOT/'dist/HorizonteDownloader-0.6/HorizonteDownloader-0.6.exe'
base=ROOT/'data/platform-check-0.6'; base.mkdir(parents=True,exist_ok=True)
URLS=[
    ('YouTube','https://www.youtube.com/watch?v=jNQXAC9IVRw'),
    ('Vimeo','https://vimeo.com/826026805'),
    ('X','https://twitter.com/starwars/status/665052190608723968'),
    ('TikTok','https://www.tiktok.com/@brunavisconti/video/7697388470813150516?is_from_webapp=1&sender_device=pc'),
    ('Instagram Reels','https://www.instagram.com/reel/Chunk8-jurw/'),
    ('XVideos','https://www.xvideos.com/video65982001/what_s_her_name'),
    ('Pornhub','https://www.pornhub.com/view_video.php?viewkey=ph5af5fef7c2aa7'),
]
results=[]
for index,(name,url) in enumerate(URLS):
    job=base/f'job-{index}.json'; job.write_text(json.dumps(dict(action='analyze',url=url,scope='video')),encoding='utf-8')
    started=time.monotonic(); timed_out=False
    process=subprocess.Popen([str(EXE),'--worker',str(job)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        env=dict(os.environ,DOWNLOADER_DATA=str(base/'state')),text=True,encoding='utf-8',errors='replace')
    try:
        stdout,stderr=process.communicate(timeout=75)
    except subprocess.TimeoutExpired:
        timed_out=True
        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=15)
        stdout,stderr=process.communicate(timeout=15)
    events=[json.loads(line) for line in stdout.splitlines() if line.startswith('{')]
    (base/f'events-{index}.json').write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf-8')
    catalogs=[e['catalog'] for e in events if e['event']=='catalog']
    playlists=[e['playlist'] for e in events if e['event']=='playlist']
    errors=[e['message'] for e in events if e['event']=='error']
    result=dict(platform=name,url=url,compiled_worker=True,elapsed=round(time.monotonic()-started,2),
                extraction_passed=process.returncode==0 and bool(catalogs or playlists),timeout=timed_out,
                exit_code=process.returncode,error='Timeout do teste (75 segundos)' if timed_out else errors[-1] if errors else stderr,
                resolutions=sorted({f['height'] for c in catalogs for f in c['formats'] if f.get('height')}),
                thumbnail_metadata=any(c.get('thumbnail') for c in catalogs),
                author_metadata=any(c.get('author') for c in catalogs),full_download_tested=False)
    results.append(result); (base/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False),flush=True)
