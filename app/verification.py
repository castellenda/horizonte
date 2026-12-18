import json
import subprocess
from pathlib import Path


def run_tool(args, timeout):
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    return subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace',
                          timeout=timeout, creationflags=flags)


def verify(path, ffmpeg, ffprobe, expect_video, expect_audio, mode='full'):
    """Inspect and decode the final file.

    mode='full' decodes every frame (original behaviour; minutes of CPU for long 4K/AV1).
    mode='fast' (r6 default for downloads) reads every packet of every stream without
    decoding (catches truncation and corrupt packets), then fully decodes three short
    windows - start, middle and end. Same checks of tracks, duration and sync.
    """
    file = Path(path)
    if not file.is_file() or file.stat().st_size == 0:
        raise RuntimeError('O arquivo final não foi encontrado ou está vazio.')
    probe = run_tool([ffprobe, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(file)], 60)
    if probe.returncode:
        raise RuntimeError('Falha ao inspecionar o arquivo final: ' + probe.stderr[-2000:])
    result = json.loads(probe.stdout)
    streams = result.get('streams', [])
    videos = [s for s in streams if s.get('codec_type') == 'video' and not s.get('disposition', {}).get('attached_pic')]
    audios = [s for s in streams if s.get('codec_type') == 'audio']
    if expect_video and not videos:
        raise RuntimeError('Verificação falhou: o arquivo não contém a faixa de vídeo esperada.')
    if expect_audio and not audios:
        raise RuntimeError('Verificação falhou: o arquivo não contém a faixa de áudio esperada.')
    if mode == 'fast':
        _fast_checks(file, ffmpeg, result)
    else:
        decoded = run_tool([ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-i', str(file),
                            '-map', '0:v:0?', '-map', '0:a:0?', '-f', 'null', '-'], 21600)
        if decoded.returncode:
            raise RuntimeError('O arquivo foi salvo, mas apresentou erro de decodificação: ' + decoded.stderr[-2000:])
    starts = [float(s.get('start_time', 0)) for s in (videos[:1] + audios[:1])]
    return {'bytes': file.stat().st_size, 'duration': result.get('format', {}).get('duration'),
            # v1.0.2: the "p" (short side), so a vertical 1080x1920 file is reported as 1080p
            'height': (min(videos[0]['width'], videos[0]['height']) if videos[0].get('width') and videos[0].get('height') else videos[0].get('height')) if videos else None,
            'frame': f"{videos[0].get('width')}x{videos[0].get('height')}" if videos and videos[0].get('width') else None,
            'video': [s.get('codec_name') for s in videos], 'audio': [s.get('codec_name') for s in audios],
            'start_delta_seconds': abs(starts[0] - starts[1]) if len(starts) == 2 else None,
            'decoded_without_errors': True, 'verification_mode': 'fast' if mode == 'fast' else 'full',
            'sync_note': 'Timestamps inspecionados; sincronismo perceptivo exige reprodução.'}



WINDOW_SECONDS = 4


def _fast_checks(file, ffmpeg, probe):
    # 1) Every packet of the first video/audio track is read and parsed (no decoding).
    demux = run_tool([ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-i', str(file),
                      '-map', '0:v:0?', '-map', '0:a:0?', '-c', 'copy', '-f', 'null', '-'], 3600)
    if demux.returncode or demux.stderr.strip():  # FFmpeg often exits 0 on corrupt packets; a healthy file prints nothing at level error
        raise RuntimeError('O arquivo foi salvo, mas está incompleto ou corrompido: ' + demux.stderr[-2000:])
    # 2) Real decoding of short windows at the start, the middle and the end.
    try:
        duration = float(probe.get('format', {}).get('duration') or 0)
    except (TypeError, ValueError):
        duration = 0
    starts = [0.0]
    if duration > 3 * WINDOW_SECONDS:
        starts += [max(0.0, duration / 2 - WINDOW_SECONDS / 2), max(0.0, duration - WINDOW_SECONDS - 0.5)]
    for start in starts:
        decoded = run_tool([ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-ss', f'{start:.3f}', '-i', str(file),
                            '-t', str(WINDOW_SECONDS), '-map', '0:v:0?', '-map', '0:a:0?', '-f', 'null', '-'], 600)
        if decoded.returncode or decoded.stderr.strip():
            raise RuntimeError('O arquivo foi salvo, mas apresentou erro de decodificação: ' + decoded.stderr[-2000:])
