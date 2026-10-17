"""Real local-media playlist tests, with platform metadata extraction replaced.

No claim of public-platform/HTTP testing. Uses real yt-dlp transfers and FFmpeg.
"""
import copy
import datetime
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from yt_dlp import YoutubeDL
from app import worker
from app.paths import media_tools
from app.playlist_queue import QueueFile


def main():
    sources = ROOT / 'data' / 'validation-0.7' / 'sources'
    if not (sources / 'v2160-25.mp4').exists():
        from tools.validate_v02 import main as generate
        generate()
    directory = ROOT / 'data' / 'playlist-validation-0.7'
    directory.mkdir(exist_ok=True)
    output = directory / datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    output.mkdir()
    base = 'https://example.invalid/'
    root_url = base + 'playlist'
    profiles = {'1': [(720, 25)], '3': [(720, 25), (1080, 25), (1080, 50)], '5': [(720, 25), (2160, 25)]}
    flat = {'_type': 'playlist', 'id': 'owned-list', 'title': 'Playlist: teste / 100%', 'entries': [
        {'id': str(i), 'title': f'Owned video {i}', 'url': base + str(i)} if i != 4 else None
        for i in range(1, 6)]}
    calls = Counter(); events = []; cancellation = {'enabled': False, 'fired': False, 'current': None, 'manifest': None}

    def fixture_extract(ydl, url, download=True, *args, **kwargs):
        calls[url] += 1
        if url == root_url: return copy.deepcopy(flat)
        key = url.rsplit('/', 1)[-1]
        if key not in profiles: raise RuntimeError('Fixture: vídeo privado ou removido')
        formats = []
        for height, fps in profiles[key]:
            path = sources / f'v{height}-{fps}.mp4'
            formats.append({'format_id': f'v{height}-{fps}', 'url': path.resolve().as_uri(), 'ext': 'mp4',
                'vcodec': 'avc1', 'acodec': 'none', 'height': height, 'width': int(height * 16 / 9), 'fps': fps,
                'filesize': path.stat().st_size, 'tbr': path.stat().st_size * 8 / 1000})
        audio = sources / 'audio.m4a'
        formats.append({'format_id': 'aac', 'url': audio.resolve().as_uri(), 'ext': 'm4a', 'vcodec': 'none',
                        'acodec': 'mp4a.40.4', 'abr': 128, 'filesize': audio.stat().st_size})
        ydl.params['enable_file_urls'] = True
        return ydl.process_ie_result({'id': key, 'title': f'Owned video {key}', 'duration': 1,
                                     'webpage_url': url, 'formats': formats}, download=download)

    def capture(event, **value):
        events.append(dict(event=event, **value))
        if event == 'queue_created': cancellation['manifest'] = value['manifest']
        if event == 'queue_item' and value['status'] == 'running': cancellation['current'] = value['index']
        if event == 'progress' and cancellation['enabled'] and not cancellation['fired'] and cancellation['current'] == 3:
            QueueFile.load(cancellation['manifest']).cancel_path.touch()
            cancellation['fired'] = True

    def start(selected, height=None, kind='video', container='mp4'):
        events.clear()
        worker.execute({'action': 'playlist_download', 'playlist': playlist, 'selected': selected,
                        'policy': {'kind': kind, 'container': container, 'height': height}, 'destination': str(output)})
        return QueueFile.load(next(e['manifest'] for e in events if e['event'] == 'queue_created'))

    def inspect(queue, expected):
        _, ffprobe = media_tools()
        records = []
        for item in queue.state['items']:
            if item['status'] != 'verified': continue
            path = Path(item['result']['path'])
            assert path.name.startswith(f"{item['index']:04d} - ")
            result = subprocess.run([ffprobe, '-v', 'error', '-show_streams', '-of', 'json', str(path)],
                                    capture_output=True, text=True, encoding='utf-8', check=True, timeout=30)
            streams = json.loads(result.stdout)['streams']
            videos = [s for s in streams if s['codec_type'] == 'video']
            assert any(s['codec_type'] == 'audio' for s in streams)
            if queue.state['policy']['kind'] == 'audio':
                assert not videos
            else:
                assert videos[0]['height'] == expected[item['index']]
            records.append({'index': item['index'], 'filename': path.name, 'height': videos[0]['height'] if videos else None})
        return records

    with patch.dict(os.environ, {'DOWNLOADER_DATA': str(directory / 'state')}), patch.object(YoutubeDL, 'extract_info', fixture_extract), patch('app.worker.emit', capture):
        worker.execute({'action': 'analyze', 'url': root_url, 'scope': 'playlist'})
        playlist = next(e['playlist'] for e in events if e['event'] == 'playlist')
        assert playlist['count'] == 5 and not playlist['items'][3]['available']
        full = start([1, 2, 3, 5])
        assert [i['status'] for i in full.state['items']] == ['verified', 'failed', 'verified', 'verified']
        full_records = inspect(full, {1: 720, 3: 1080, 5: 2160})
        before = calls.copy()
        worker.execute({'action': 'playlist_download', 'manifest': str(full.path)})
        assert all(calls[base + str(index)] == before[base + str(index)] for index in (1, 3, 5))
        subset = start([5, 3], height=1080)
        subset_records = inspect(subset, {3: 1080, 5: 720})
        assert [r['index'] for r in subset_records] == [3, 5]
        audio = start([1, 2, 3, 5], kind='audio', container='mp3')
        audio_records = inspect(audio, {})
        assert len(audio_records) == 3 and all(r['filename'].endswith('.mp3') for r in audio_records)
        cancellation.update(enabled=True, fired=False)
        interrupted = start([1, 3, 5], height=1080)
        assert cancellation['fired'] and interrupted.state['status'] == 'cancelled'
        assert interrupted.state['items'][0]['status'] == 'verified'
        parts = list(Path(interrupted.state['directory']).glob('*.part'))
        assert parts, 'Expected retained partial transfer'
        before = calls.copy(); cancellation['enabled'] = False
        worker.execute({'action': 'playlist_download', 'manifest': str(interrupted.path)})
        resumed = QueueFile.load(interrupted.path)
        assert resumed.state['status'] == 'complete'
        assert calls[base + '1'] == before[base + '1'], 'Verified item was re-extracted'
        resumed_records = inspect(resumed, {1: 720, 3: 1080, 5: 720})
    report = {'version': '0.7', 'mode': 'real local file transfer / platform metadata fixture',
              'public_platform_tested': False, 'full_playlist_with_unavailable': full_records,
              'subset_and_resolution_fallback': subset_records, 'audio_playlist': audio_records,
              'cancelled_during_transfer': True, 'partial_retained': True, 'resumed': resumed_records,
              'verified_items_not_reextracted_or_redownloaded': True,
              'unique_playlist_folders': len({q.state['directory'] for q in (full, subset, audio, interrupted)}) == 4}
    (directory / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
