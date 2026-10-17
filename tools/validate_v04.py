"""Real local media transfers through Vimeo routing; metadata is an owned fixture.

This exercises the integration, not Vimeo's remote service or CDN.
Run validate_v02.py first to generate owned media.
"""
import copy
import datetime
import functools
import http.server
import json
import subprocess
import sys
import threading
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from yt_dlp import YoutubeDL
from app import worker
from app.catalog import automatic_selection
from app.paths import media_tools

ffmpeg, ffprobe = media_tools()
base = ROOT / 'data/vimeo-validation'
output = base / datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
output.mkdir(parents=True)
sources = ROOT / 'data/validation-0.7/sources'
url = 'https://vimeo.com/826026805'
player = 'https://player.vimeo.com/video/826026805'


def command(args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=120)
    if r.returncode: raise RuntimeError(r.stderr)
    return r.stdout


formats = [dict(format_id=f'v{height}', url=(sources/f'v{height}-25.mp4').as_uri(),
                ext='mp4', height=height, vcodec='avc1', acodec='none') for height in (720, 1080)]
formats.append(dict(format_id='audio', url=(sources/'audio.m4a').as_uri(), ext='m4a',
                    vcodec='none', acodec='mp4a.40.2', abr=128))
fixture = {'id':'owned-vimeo', 'title':'Owned Vimeo integration fixture', 'duration':1,
           'extractor':'vimeo', 'extractor_key':'Vimeo', 'formats':formats}
calls, events, records = [], [], []


def extract(ydl, address, download=True, **kwargs):
    calls.append(address)
    assert download is False, 'Vimeo route resolution must never start a transfer'
    if address == url: raise RuntimeError('The web client only works when logged-in')
    assert address == player
    ydl.params['enable_file_urls'] = True
    ydl.params['logger'].warning('Optional XML/MPD manifest failed; usable formats remain')
    return ydl.process_ie_result(copy.deepcopy(fixture), download=False)


with patch.object(YoutubeDL, 'extract_info', extract), patch('app.worker.emit', lambda e, **v:events.append({'event':e, **v})):
    worker.execute({'action':'analyze', 'url':url})
    catalog = next(e['catalog'] for e in events if e['event']=='catalog')
    assert catalog['source_url'] == url and catalog['extraction_url'] == player
    for name, kind, container, height in (
            ('720-mp4', 'video', 'mp4', 720), ('1080-mp4', 'video', 'mp4', 1080),
            ('1080-mkv', 'video', 'mkv', 1080), ('audio-mp3', 'audio', 'mp3', None)):
        calls.clear(); events.clear()
        selected, plan = automatic_selection(catalog, kind, container, height)
        result = worker.execute({'action':'download', 'url':url, 'kind':kind, 'container':container,
                                 'destination':str(output/name), 'plan':plan})
        assert calls == [url, player], calls
        v = result['verification']
        assert v['audio'] and v['decoded_without_errors']
        assert any(e['event']=='progress' for e in events)
        record = {'scenario':name, 'routing_original_then_player':True, 'verification':v}
        if kind == 'video':
            assert v['video'] and v['start_delta_seconds'] < .05
            args = ['-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-']
            before = command([ffmpeg,'-nostdin','-v','error','-i',sources/f'v{height}-25.mp4',*args])
            after = command([ffmpeg,'-nostdin','-v','error','-i',result['path'],*args])
            assert before == after
            record['encoded_video_unchanged'] = True
        records.append(record)

# Actual native HLS transfer from an owned loopback server, with optional MPD warning.
hls = output/'hls'; hls.mkdir()
command([ffmpeg,'-nostdin','-v','error','-i',sources/'v1080-25.mp4','-i',sources/'audio.m4a',
         '-map','0:v','-map','1:a','-c','copy','-f','hls','-hls_time','1','-hls_list_size','0',hls/'index.m3u8'])
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(hls)))
thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
try:
    fixture['formats'] = [dict(format_id='hls1080', url=f'http://127.0.0.1:{server.server_port}/index.m3u8',
                               protocol='m3u8_native', ext='mp4', height=1080, vcodec='avc1', acodec='mp4a.40.2')]
    events.clear(); calls.clear()
    with patch.object(YoutubeDL, 'extract_info', extract), patch('app.worker.emit', lambda e, **v:events.append({'event':e, **v})):
        worker.execute({'action':'analyze', 'url':url})
        catalog = next(e['catalog'] for e in events if e['event']=='catalog')
        _, plan = automatic_selection(catalog, 'video', 'mp4', 1080)
        result = worker.execute({'action':'download', 'url':url, 'kind':'video', 'container':'mp4',
                                 'destination':str(output/'hls-download'), 'plan':plan})
        assert result['verification']['video'] and result['verification']['audio']
        assert result['verification']['decoded_without_errors']
        records.append({'scenario':'native-local-hls-with-optional-mpd-warning', 'verification':result['verification']})
finally:
    server.shutdown(); server.server_close(); thread.join()

report = {'version':'0.4', 'metadata_fixture':True, 'real_local_transfers_and_ffmpeg':True,
          'public_vimeo_tested':False, 'perceptual_playback_tested':False, 'scenarios':records}
(base/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
