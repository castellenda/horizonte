import json
import subprocess
from pathlib import Path


def run_tool(args, timeout):
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    return subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace',
                          timeout=timeout, creationflags=flags)


def verify(path, ffmpeg, ffprobe, expect_video, expect_audio):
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
    decoded = run_tool([ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-i', str(file),
                        '-map', '0:v:0?', '-map', '0:a:0?', '-f', 'null', '-'], 21600)
    if decoded.returncode:
        raise RuntimeError('O arquivo foi salvo, mas apresentou erro de decodificação: ' + decoded.stderr[-2000:])
    starts = [float(s.get('start_time', 0)) for s in (videos[:1] + audios[:1])]
    return {'bytes': file.stat().st_size, 'duration': result.get('format', {}).get('duration'),
            'height': videos[0].get('height') if videos else None,
            'video': [s.get('codec_name') for s in videos], 'audio': [s.get('codec_name') for s in audios],
            'start_delta_seconds': abs(starts[0] - starts[1]) if len(starts) == 2 else None,
            'decoded_without_errors': True,
            'sync_note': 'Timestamps inspecionados; sincronismo perceptivo exige reprodução.'}

