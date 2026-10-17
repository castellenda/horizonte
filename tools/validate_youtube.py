"""Bounded public-provider validation of a packaged EXE, without credentials.

Logs retain event counts and redacted errors, never media URLs or raw catalogs.
This exercises the durable queue model and real frozen workers, not GUI clicks.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.download_queue import DownloadQueue


def safe(value):
    value = re.sub(r'https?://\S+', '[URL omitted]', str(value))
    return re.sub(r'(?i)(cookie|authorization|token|proxy)[^\n]*', r'\1 [omitted]', value)


def verified_completion(events):
    return any(e['event'] == 'complete' or (e['event'] == 'queue_complete' and
               e.get('verified', 0) > 0 and e.get('failed', 0) == 0) for e in events)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    args = parser.parse_args()
    exe = args.executable.resolve()
    base = ROOT / 'data/youtube-diagnostic' / ('validation-' + uuid.uuid4().hex)
    base.mkdir(parents=True)
    env = dict(os.environ, DOWNLOADER_DATA=str(base / 'state'), PATH='C:/Windows/System32')
    for key in ('PYTHONHOME', 'PYTHONPATH'): env.pop(key, None)
    reports = []

    def run(name, job, transcribe=False):
        path = base / (name + '-job.json')
        path.write_text(json.dumps(job), encoding='utf-8')
        start = time.monotonic()
        result = subprocess.run([str(exe), '--transcribe-worker' if transcribe else '--worker', str(path)],
                                env=env, capture_output=True, timeout=100)
        events = [json.loads(line) for line in result.stdout.decode('utf-8', 'replace').splitlines() if line.startswith('{')]
        complete = verified_completion(events)
        report = dict(scenario=name, frozen=True, exit_code=result.returncode, completed=complete,
                      elapsed=round(time.monotonic() - start, 2),
                      events={kind: sum(e['event'] == kind for e in events) for kind in {e['event'] for e in events}},
                      errors=[safe(e.get('message') or e.get('error', '')) for e in events
                              if e['event'] == 'error' or (e['event'] == 'queue_item' and e.get('status') == 'failed')],
                      queue_results=[{k: e[k] for k in ('verified', 'failed', 'total') if k in e}
                                     for e in events if e['event'] == 'queue_complete'],
                      messages=[safe(e.get('message', '')) for e in events if e['event'] == 'log'])
        reports.append(report)
        (base / 'report.json').write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(report, ensure_ascii=True), flush=True)
        return events, report

    url = 'https://www.youtube.com/watch?v=jNQXAC9IVRw'
    common = dict(url=url, kind='video', container='mp4', destination=str(base / 'exports'))
    run('individual-video', dict(common, action='download', selected_has_video=True,
        plan=dict(format='best[height<=360][ext=mp4]/best[height<=360]', expect_video=True, expect_audio=True)))
    queue = DownloadQueue(base / 'queue.json')
    queue.add([url, 'https://www.youtube.com/watch?v=aqz-KE-bpKQ'], dict(common, action='queued_download', height=360))
    while item := queue.begin():
        _, report = run('queue-' + str(len(reports)), item['job'])
        queue.update(item['id'], status='completed' if report['completed'] else 'failed',
                     error='; '.join(report['errors']))
    run('audio-extraction', dict(common, action='queued_download', kind='audio', container='mp3'))
    run('url-transcription', dict(id=uuid.uuid4().hex, action='transcribe', source='url', url=url,
        language=None, device='auto', output='both', destination=str(base / 'transcripts')), transcribe=True)
    playlist_url = 'https://www.youtube.com/playlist?list=PLt5yu3-wZAlSLRHmI1qNm0wjyVNWw1pCU'
    events, _ = run('playlist-discovery', dict(action='analyze', url=playlist_url, scope='playlist'))
    playlist = next((e['playlist'] for e in events if e['event'] == 'playlist'), None)
    if playlist:
        selected = [i['index'] for i in playlist['items'] if i['available']][:1]
        if selected:
            run('playlist-download', dict(action='playlist_download', playlist=playlist, selected=selected,
                policy=dict(kind='video', container='mp4', height=360), destination=str(base / 'playlist-exports')))
    print('Report: ' + str(base / 'report.json'))


if __name__ == '__main__': main()
