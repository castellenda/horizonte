"""One bounded anonymous metadata probe. Never writes signed media URLs or tokens."""
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import worker
from yt_dlp.version import __version__

def main():
    events = []
    def emit(event, **values):
        if event == 'catalog':
            catalog = values.get('catalog', values)
            values = dict(id=catalog.get('id'), title=catalog.get('title'),
                          extraction_url=catalog.get('extraction_url'),
                          formats=len(catalog.get('formats', [])),
                          heights=sorted({f['height'] for f in catalog.get('formats', []) if f.get('height')}))
        # Native diagnostics can contain signed CDN addresses; retain only route logs.
        elif event == 'complete':
            values = dict(verification=values['verification'])
        elif event != 'log' or not values.get('message', '').startswith(('Analisando Vimeo', 'O extrator informou', 'Vimeo temporariamente')):
            return
        events.append(dict(event=event, **values))
    worker.emit = emit
    report = dict(time=datetime.datetime.now().astimezone().isoformat(), yt_dlp=__version__,
                  url='https://vimeo.com/826026805', cookies_used=False, download_executed=False)
    try:
        job = dict(action='analyze', url=report['url'], scope='video')
        if '--download' in sys.argv:
            job.update(action='download', kind='video', container='mp4', selected_has_video=True,
                       destination=str(ROOT / 'data/vimeo-082-diagnostic/download'),
                       plan=dict(format='bv[height<=360]+ba/b[height<=360]', expect_video=True, expect_audio=True))
            report['download_executed'] = True
        if '--frozen' in sys.argv:
            import tempfile
            with tempfile.TemporaryDirectory(dir=ROOT / 'data') as folder:
                path = Path(folder) / 'job.json'
                path.write_text(json.dumps(job), encoding='utf-8')
                exe = ROOT / 'dist/HorizonteDownloader-0.8.2/HorizonteDownloader-0.8.2.exe'
                result = subprocess.run([str(exe), '--worker', str(path)], capture_output=True,
                                        text=True, encoding='utf-8', timeout=75,
                                        env=dict(os.environ, DOWNLOADER_DATA=folder))
                report['executable'] = str(exe)
                report['exit_code'] = result.returncode
                for line in result.stdout.splitlines():
                    try:
                        item = json.loads(line)
                    except ValueError:
                        continue
                    emit(item.pop('event'), **item)
        else:
            worker.execute(job)
        if '--download' not in sys.argv:
            report['analysis_passed'] = any(e['event'] == 'catalog' for e in events)
        if '--download' in sys.argv:
            report['download_passed'] = any(e['event'] == 'complete' and e['verification'].get('decoded_without_errors') for e in events)
    except Exception as exc:
        text = str(exc).lower()
        report.update(analysis_passed=False, error_type=type(exc).__name__,
                      error_category='web_client_login' if 'web client only works when logged-in' in text else
                      'network' if any(s in text for s in ('resolve', 'getaddrinfo', 'connection', 'timed out')) else 'extraction_failed')
    report['events'] = events
    out = ROOT / 'data/vimeo-082-diagnostic'
    out.mkdir(parents=True, exist_ok=True)
    name = ('download' if '--download' in sys.argv else 'metadata') + ('-frozen' if '--frozen' in sys.argv else '') + '.json'
    (out / name).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=True), flush=True)

if __name__ == '__main__':
    main()
