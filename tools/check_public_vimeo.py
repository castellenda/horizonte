"""Record actual packaged-extractor attempts; never infer download success."""
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT/'dist/HorizonteDownloader-0.5/HorizonteDownloader-0.5.exe'
directory = ROOT/'data/public-vimeo'; directory.mkdir(parents=True, exist_ok=True)
report = []
for video_id in ('826026805', '1043674568', '76979871', '1091024797', '1134754448', '1175849012'):
    url = 'https://vimeo.com/' + video_id
    job = directory/(video_id+'.json')
    job.write_text(json.dumps({'action':'analyze','url':url,'scope':'video'}), encoding='utf-8')
    started = time.monotonic()
    try:
        # GUI subsystem: no CREATE_NO_WINDOW needed for the application itself.
        result = subprocess.run([str(EXE),'--worker',str(job)], capture_output=True,
                                text=True, encoding='utf-8', errors='replace', timeout=90,
                                env=dict(os.environ, DOWNLOADER_DATA=str(directory/'state')))
        events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
        (directory/(video_id+'-events.json')).write_text(json.dumps(events, indent=2), encoding='utf-8')
        catalogs = [e['catalog'] for e in events if e['event']=='catalog']
        errors = [e.get('message') for e in events if e['event']=='error']
        report.append(dict(id=video_id, url=url, exit_code=result.returncode,
                           analysis_passed=bool(catalogs), error=errors[-1] if errors else result.stderr,
                           resolutions=sorted({f.get('height') for c in catalogs for f in c['formats'] if f.get('height')}),
                           elapsed=round(time.monotonic()-started,2), download_executed=False))
    except subprocess.TimeoutExpired:
        report.append(dict(id=video_id,url=url,analysis_passed=False,error='Timeout de 90 segundos',download_executed=False))
    (directory/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report[-1]), flush=True)
