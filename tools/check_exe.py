"""Offline checks of the packaged GUI, worker IPC and bundled media tools."""
import json
import os
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent.parent
exe = root / 'dist' / 'HorizonteDownloader-0.5' / 'HorizonteDownloader-0.5.exe'
checks = root / 'data' / 'package-check-0.4-playlists'
checks.mkdir(parents=True, exist_ok=True)
environment = dict(os.environ, DOWNLOADER_DATA=str(checks / 'runtime'),
                   QT_QPA_FONTDIR=str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'Fonts'))
flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def run(args):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True,
                          encoding='utf-8', errors='replace', env=environment,
                          creationflags=flags, timeout=90)


result = run([exe, '--self-check', checks / 'window.png'])
if result.returncode:
    raise RuntimeError('Packaged GUI failed: ' + result.stdout + result.stderr)
job = checks / 'invalid-job.json'
job.write_text(json.dumps({'action': 'analyze', 'url': 'invalid'}), encoding='utf-8')
result = run([exe, '--worker', job])
events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
assert result.returncode == 1, result.stdout + result.stderr
assert any(item['event'] == 'error' and 'URL' in item['message'] for item in events), events
versions = {}
for name in ('ffmpeg.exe', 'ffprobe.exe'):
    result = run([exe.parent / '_internal' / 'bin' / name, '-version'])
    assert result.returncode == 0, result.stderr
    versions[name] = result.stdout.splitlines()[0]
report = {'gui_started_and_rendered': True, 'packaged_worker_ipc': True,
          'invalid_url_rejected': True, 'bundled_media_tools': versions,
          'public_download_tested': False}
(checks / 'result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
