"""Generate owned media, serve over HTTP, download with the actual worker, inspect and decode.

This is a real local transfer, not evidence that a public platform works.
"""
import functools
import hashlib
import http.server
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.catalog import download_plan
from app.paths import media_tools, data_dir


def invoke(job, directory):
    path = directory / 'job.json'; path.write_text(json.dumps(job), encoding='utf-8')
    completed = subprocess.run([sys.executable, str(ROOT / 'main.py'), '--worker', str(path)],
                               capture_output=True, text=True, encoding='utf-8', timeout=180)
    events = [json.loads(line) for line in completed.stdout.splitlines() if line.startswith('{')]
    if completed.returncode:
        raise RuntimeError(json.dumps(events, ensure_ascii=False) + completed.stderr)
    return events


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass


def main():
    ffmpeg, _ = media_tools()
    with tempfile.TemporaryDirectory(dir=data_dir()) as temp:
        directory = Path(temp)
        source = directory / 'owned-source.mp4'
        subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=320x180:rate=25',
                        '-f', 'lavfi', '-i', 'sine=frequency=880:sample_rate=48000', '-t', '3',
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-movflags', '+faststart', str(source)], check=True)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(directory)))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/owned-source.mp4'
            events = invoke({'action': 'analyze', 'url': url}, directory)
            catalog = next(item['catalog'] for item in events if item['event'] == 'catalog')
            selected = catalog['formats'][0]
            plan = download_plan(catalog, selected, 'video', 'mp4')
            plan['expect_audio'] = True  # The generated test fixture is known to contain audio.
            events = invoke({'action': 'download', 'url': url, 'plan': plan, 'kind': 'video',
                             'container': 'mp4', 'destination': str(directory / 'output')}, directory)
            complete = next(item for item in events if item['event'] == 'complete')
            assert complete['verification']['video'] == ['h264']
            assert complete['verification']['audio'] == ['aac']
            assert complete['verification']['decoded_without_errors']
            assert complete['verification']['start_delta_seconds'] < 0.1
            target = Path(complete['path'])
            # For direct MP4, no recoding/remuxing should be necessary: exact bytes prove timestamps survived.
            assert hashlib.sha256(source.read_bytes()).digest() == hashlib.sha256(target.read_bytes()).digest()
            report = {'test': 'local HTTP download of generated owned content',
                      'public_platform_test': False, 'source_equals_download_sha256': True,
                      'verification': complete['verification'], 'progress_events': sum(e['event'] == 'progress' for e in events)}
            (data_dir() / 'integration-local.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=5)


if __name__ == '__main__': main()
