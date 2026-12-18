"""c041: the sticker preview, made as a small local file.

c040 handed the player the site's address directly; on YouTube the player opens it without the request headers yt-dlp
uses, and the site answers 403 (the preview stayed on the cover). Now the worker takes a light version (up to 360p) of
a short stretch around the 10 seconds - yt-dlp finds the addresses and their headers, FFmpeg cuts exactly from the
start and makes a small MP4 - and the editor plays that file in a loop. Moving the window inside the stretch is
instant; moving it outside fetches the next stretch (a few seconds).
"""
import subprocess
from pathlib import Path

FORMAT = ('bv*[height<=360][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=360]+ba/bv*[height<=480]+ba'
          '/b[height<=480]/bv*+ba/b')
OUTPUT_ARGS = ['-vf', 'scale=-2:min(360\\,ih)', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '30', '-pix_fmt', 'yuv420p',
               '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart']
SPAN = 20.0      # long videos: seconds fetched at a time around the window (the window moves freely inside)
WHOLE_UP_TO = 20 * 60   # videos up to 20 min: the whole video, light, fetched once at full speed (every move is instant)
WHOLE_FORMAT = ('bv*[height<=240][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=360][vcodec^=avc1]+ba[ext=m4a]'
                '/bv*[height<=360]+ba/b[height<=360]/wv*+wa/w')


QUICK_FROM = 30.0   # c046: videos longer than this (and up to WHOLE_UP_TO) show a quick stretch first, the whole behind it


def quick_span(start, total):
    """c046: the quick first stretch around the window (never the whole video, so the worker cuts it)."""
    a = max(0.0, float(start) - 5.0)
    if total: a = max(0.0, min(a, float(total) - SPAN))
    b = a + SPAN
    if total: b = min(float(total) - .6, b) if a == 0 else min(float(total), b)
    return a, b


def span_for(start, total):
    """The stretch to fetch for a window starting at `start`: the whole video when it is short enough, otherwise a
    little before the window, SPAN long, inside the video."""
    if total and float(total) <= WHOLE_UP_TO: return 0.0, float(total)
    a = max(0.0, float(start) - 5.0)
    if total: a = max(0.0, min(a, float(total) - SPAN))
    b = a + SPAN
    if total: b = min(float(total), b)
    return a, b


def header_args(headers):
    headers = dict(headers or {})
    agent = headers.pop('User-Agent', None) or headers.pop('user-agent', None)
    args = []
    if agent: args += ['-user_agent', agent]
    rest = ''.join(f'{key}: {value}\r\n' for key, value in headers.items())
    if rest: args += ['-headers', rest]
    return args


def preview_command(ffmpeg, inputs, a, b, target):
    """inputs: [(url, headers)], one (video with sound) or two (video, sound). Accurate cut from a, 360p, small."""
    command = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y']
    for url, headers in inputs:
        if str(url).startswith('http'): command += ['-reconnect', '1', '-reconnect_streamed', '1', '-reconnect_delay_max', '4']
        command += header_args(headers) + ['-ss', f'{a:.3f}', '-i', url]
    command += ['-t', f'{max(1.0, b - a):.3f}', '-map', '0:v:0']
    command += ['-map', '1:a:0?'] if len(inputs) > 1 else ['-map', '0:a:0?']
    command += ['-vf', 'scale=-2:min(360\\,ih)', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '30', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', str(target)]
    return command


def chosen_inputs(info):
    formats = info.get('requested_formats') or [info]
    inputs = []
    for item in formats:
        if item.get('url'): inputs.append((item['url'], item.get('http_headers') or info.get('http_headers') or {}))
    return inputs


def run(options, url, **settings):
    """A YoutubeDL of its own: yt-dlp reads 'format' when it is created (changing it later has no effect)."""
    from yt_dlp import YoutubeDL
    settings = dict(options, **settings); settings.pop('format_sort', None)
    with YoutubeDL(settings) as ydl: ydl.extract_info(url, download=True)


def progress_hook(report):
    """c042: yt-dlp's progress as one percent for the whole preview. The picture comes first (most of the bytes), the
    sound after: the picture counts for 0-90 %, the sound for 90-99 %. Reports only when the number changes."""
    files, last = [], [-1]
    def hook(d):
        if d.get('status') != 'downloading': return
        name = d.get('filename') or ''
        if name not in files: files.append(name)
        total = d.get('total_bytes') or d.get('total_bytes_estimate')
        if not total: return
        part = min(1.0, (d.get('downloaded_bytes') or 0) / total)
        percent = int(part * 90) if files.index(name) == 0 else 90 + int(part * 9)
        if percent > last[0]: last[0] = percent; report(percent)
    return hook


def fetch_whole(options, url, target, report=None):
    """Short videos: the whole video in its lightest version (240p-360p, no re-encoding), at full download speed."""
    target = Path(target); target.parent.mkdir(parents=True, exist_ok=True); stem = str(target.with_suffix(''))
    if report: options = dict(options, progress_hooks=[progress_hook(report)])
    run(options, url, format=WHOLE_FORMAT, merge_output_format='mp4', outtmpl={'default': stem + '.%(ext)s'},
        paths={'home': str(target.parent), 'temp': str(target.parent)}, overwrites=True, noprogress=True,
        concurrent_fragment_downloads=4)
    return made_file(target, stem, None)


def made_file(target, stem, last):
    made = sorted(Path(target.parent).glob(Path(stem).name + '.*'), key=lambda item: item.stat().st_mtime)
    made = [item for item in made if item.suffix.lower() in ('.mp4', '.mkv', '.webm', '.mov') and item.stat().st_size > 0]
    if not made: raise RuntimeError('Não consegui carregar a prévia. ' + str(last or '')[-300:])
    final = made[-1]
    if final != target:
        try: final.replace(target); final = target
        except OSError: pass
    return final


def fetch_preview(options, url, a, b, target, ffmpeg, cancelled=lambda: False, total=0, report=None):
    """The light preview file for the stretch a-b. Short videos (a=0, b=total <= WHOLE_UP_TO): the whole video at full
    speed. Otherwise yt-dlp cuts the stretch itself (the clip download's FFmpeg transport, which YouTube accepts)."""
    if a == 0 and ((not total and not b) or (total and b >= total - .5 and total <= WHOLE_UP_TO)):   # c046: b=0 - length unknown
        try: return fetch_whole(options, url, target, report)
        except Exception:
            if cancelled(): raise
            b = min(b, SPAN) if b else SPAN   # fall back to a stretch from the start
    from yt_dlp.utils import download_range_func
    target = Path(target); target.parent.mkdir(parents=True, exist_ok=True)
    stem = str(target.with_suffix(''))
    settings = dict(format=FORMAT, download_ranges=download_range_func(None, [(float(a), float(b))]),
                    external_downloader='ffmpeg', force_keyframes_at_cuts=True, merge_output_format='mp4',
                    external_downloader_args={'ffmpeg_o': OUTPUT_ARGS}, outtmpl={'default': stem + '.%(ext)s'},
                    paths={'home': str(target.parent), 'temp': str(target.parent)}, overwrites=True, noprogress=True)
    last = None
    for attempt in range(2):   # the site sometimes refuses one range request; fresh addresses usually go through
        if cancelled(): raise RuntimeError('cancelado')
        try:
            run(options, url, **settings); last = None; break
        except Exception as exc:
            last = exc
    return made_file(target, stem, last)
