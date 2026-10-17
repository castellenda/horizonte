"""Exercise real yt-dlp file transfers, FFmpeg merge/remux/conversion and verification.

Only source metadata extraction is replaced with an owned, generated local
fixture. This does not claim to test any public platform or HTTP connectivity.
"""
import copy
import datetime
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from yt_dlp import YoutubeDL
from app import worker
from app.catalog import automatic_selection, download_plan
from app.paths import data_dir, media_tools


def command(args):
    result = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding='utf-8',
                            errors='replace', timeout=180, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode: raise RuntimeError(result.stderr[-3000:])
    return result.stdout


def main():
    ffmpeg, ffprobe = media_tools()
    directory = data_dir() / 'validation-0.7'
    directory.mkdir(exist_ok=True)
    originals = directory / 'sources'; originals.mkdir(exist_ok=True)
    run_directory = directory / 'runs' / datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    run_directory.mkdir(parents=True)
    formats = []
    for height, width, fps in [(720, 1280, 25), (1080, 1920, 25), (1080, 1920, 50), (2160, 3840, 25)]:
        name = f'v{height}-{fps}'
        path = originals / (name + '.mp4')
        if not path.exists():
            command([ffmpeg, '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                     f'color=c=0x225544:size={width}x{height}:rate={fps}', '-t', '1',
                     '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '18', '-pix_fmt', 'yuv420p', str(path)])
        formats.append({'format_id': name, 'url': path.resolve().as_uri(), 'ext': 'mp4', 'width': width,
                        'height': height, 'fps': fps, 'vcodec': 'avc1.640033', 'acodec': 'none',
                        'filesize': path.stat().st_size, 'tbr': path.stat().st_size * 8 / 1000})
    audio = originals / 'audio.m4a'
    if not audio.exists():
        command([ffmpeg, '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=880:sample_rate=48000',
                 '-t', '1', '-c:a', 'aac', '-b:a', '128k', str(audio)])
    formats.append({'format_id': 'aac', 'url': audio.resolve().as_uri(), 'ext': 'm4a', 'vcodec': 'none',
                    'acodec': 'mp4a.40.3', 'abr': 128, 'asr': 48000, 'audio_channels': 1, 'filesize': audio.stat().st_size})
    fixture = {'id': 'owned-v02', 'title': 'Generated owned media', 'duration': 1,
               'webpage_url': 'https://example.invalid/owned-fixture', 'formats': formats}
    events = []

    def extract_fixture(ydl, url, download=True, *args, **kwargs):
        ydl.params['enable_file_urls'] = True
        return ydl.process_ie_result(copy.deepcopy(fixture), download=download)

    def capture(event, **values):
        events.append({'event': event, **values})

    scenarios = []
    with patch.object(YoutubeDL, 'extract_info', extract_fixture), patch('app.worker.emit', capture):
        worker.execute({'action': 'analyze', 'url': fixture['webpage_url']})
        catalog = next(item['catalog'] for item in events if item['event'] == 'catalog')
        for name, height, kind, container, manual in [
            ('4k-auto-mp4', 2160, 'video', 'mp4', False),
            ('1080-auto-mp4', 1080, 'video', 'mp4', False),
            ('720-auto-mp4', 720, 'video', 'mp4', False),
            ('1080-manual-mkv', 1080, 'video', 'mkv', True),
            ('audio-original', None, 'audio', 'original', False),
            ('audio-mp3', None, 'audio', 'mp3', False)]:
            events.clear()
            if manual:
                selected = next(f for f in catalog['formats'] if f['format_id'] == 'v1080-25')
                plan = download_plan(catalog, selected, kind, container)
            else:
                selected, plan = automatic_selection(catalog, kind, container, height)
            worker.execute({'action': 'download', 'url': fixture['webpage_url'], 'kind': kind, 'container': container,
                            'plan': plan, 'destination': str(run_directory / name), 'selected_has_video': selected['has_video']})
            result = next(item for item in events if item['event'] == 'complete')
            probe = json.loads(command([ffprobe, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', result['path']]))
            videos = [s for s in probe['streams'] if s['codec_type'] == 'video']
            audios = [s for s in probe['streams'] if s['codec_type'] == 'audio']
            assert audios
            assert result['verification']['decoded_without_errors']
            record = {'scenario': name, 'plan': plan['format'], 'path': result['path'], 'verified': True}
            if kind == 'video':
                assert videos[0]['height'] == height
                original = originals / (selected['format_id'] + '.mp4')
                # Encoded video payload equality demonstrates no recompression in merge/remux.
                hash_args = ['-map', '0:v:0', '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-']
                before = command([ffmpeg, '-nostdin', '-v', 'error', '-i', original, *hash_args])
                after = command([ffmpeg, '-nostdin', '-v', 'error', '-i', result['path'], *hash_args])
                assert before == after, 'Encoded video payload changed'
                assert result['verification']['start_delta_seconds'] < .05
                record.update(height=height, fps=videos[0]['avg_frame_rate'], video_payload_unchanged=True,
                              start_delta_seconds=result['verification']['start_delta_seconds'])
                if name == '1080-auto-mp4': assert selected['format_id'] == 'v1080-50'
                if manual: assert selected['format_id'] == 'v1080-25'
            else:
                assert not videos
                assert audios[0]['codec_name'] == ('mp3' if container == 'mp3' else 'aac')
                record['audio_codec'] = audios[0]['codec_name']
            values = [e['percent'] for e in events if e['event'] == 'progress']
            assert values == sorted(values), 'Transfer progress went backwards'
            scenarios.append(record)
        # A real transfer failure is triggered with a nonexistent local fixture.
        broken = copy.deepcopy(fixture)
        broken['formats'][0]['url'] = (originals / 'does-not-exist.mp4').resolve().as_uri()
        fixture = broken
        selected = next(f for f in catalog['formats'] if f['format_id'] == 'v720-25')
        try:
            worker.execute({'action': 'download', 'url': fixture['webpage_url'], 'kind': 'video', 'container': 'mp4',
                            'plan': download_plan(catalog, selected, 'video', 'mp4'), 'destination': str(run_directory / 'failure')})
        except Exception:
            failure_handled = True
        else:
            raise AssertionError('Expected a transfer failure')
    report = {'version': '0.7', 'test_mode': 'real local-file transfers; metadata extraction fixture',
              'public_platform_tested': False, 'perceptual_playback_tested': False,
              'failure_scenario_raised': failure_handled, 'scenarios': scenarios}
    (directory / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
