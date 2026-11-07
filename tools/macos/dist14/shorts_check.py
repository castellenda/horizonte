"""Real Short, inside an app runtime: what each "p" selects (argv: out_dir, label) and, for the new build, a full
1080p download + a 3 s cut, verified. Uses only the app's own modules (catalog/playlists/worker)."""
import json, os, sys, subprocess, uuid
from pathlib import Path
out, label = Path(sys.argv[1]), sys.argv[2]; out.mkdir(parents=True, exist_ok=True)
from yt_dlp import YoutubeDL
from app.catalog import summarize, available_resolutions
from app.playlists import select_playlist_format
url = 'https://www.youtube.com/shorts/GR9lNJISviw'
with YoutubeDL(dict(quiet=True, skip_download=True)) as y: info = y.extract_info(url, download=False)
c = summarize(info); report = dict(label=label, listed=available_resolutions(c, 'mp4'), picks={})
for p in (1080, 720, 360):
    f, _ = select_playlist_format(c, 'video', 'mp4', p)
    src = next(x for x in info['formats'] if str(x.get('format_id')) == f['format_id'])
    report['picks'][p] = f"{src.get('width')}x{src.get('height')}"
if len(sys.argv) > 3:
    for name, extra in (('full_1080', {}), ('clip_1080', dict(clip=dict(schema=1, task_id=uuid.uuid4().hex, source_url=url, video_id=info['id'], source_duration=info['duration'], start=1, end=4)))):
        job = dict(id=uuid.uuid4().hex, action='queued_download', kind='video', container='mp4', height=1080, url=url, destination=str(out / name), **extra)
        p = out / (name + '.json'); p.write_text(json.dumps(job))
        r = subprocess.run([sys.executable, '--worker', str(p)], capture_output=True, text=True, timeout=600)
        done = next((json.loads(l) for l in r.stdout.splitlines() if l.startswith('{') and '"complete"' in l), None)
        report[name] = dict(exit=r.returncode, verification=(done or {}).get('verification'), error=r.stderr[-600:] if not done else None)
print(json.dumps(report, ensure_ascii=False, indent=1))
