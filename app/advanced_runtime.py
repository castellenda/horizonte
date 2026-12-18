"""Local test-runtime discovery; never reads credentials or downloads models."""
import json
import sys
from pathlib import Path
from .paths import root


def configuration(require_diarization=True):
    install=root().resolve()
    configured={}
    if getattr(sys,'frozen',False):
        marker=install/'advanced-runtime.json'
        if not marker.is_file():raise ValueError('Recursos avançados indisponíveis. A transcrição simples continua disponível.')
        configured=json.loads(marker.read_text(encoding='utf-8'))
        location=configured.get('runtime_root',configured.get('workspace'))
        if not isinstance(location,str) or not location:raise ValueError('Runtime avançado sem caminho configurado.')
        workspace=(install/location).resolve()
    else:workspace=install
    base=workspace/'data/diarization-095'
    def path(key,default):
        candidate = workspace/configured.get(key,default)
        # Resolving a venv's Python symlink would silently bypass that venv.
        return str(candidate.absolute() if key in ('python','asr_python') else candidate.resolve())
    standalone='runtime_root' in configured
    settings=dict(workspace=str(workspace),
        python=path('python','advanced-python/python.exe' if standalone else 'data/diarization-095/env/Scripts/python.exe'),
        asr_python=path('asr_python','asr-python/python.exe' if standalone else '.venv/Scripts/python.exe'),
        alignment_model=path('alignment_model','data/diarization-095/models/alignment'),
        diarization_model=path('diarization_model','data/diarization-095/models/community-1'))
    if sys.platform == 'darwin':
        settings['python'] = path('python', 'data/diarization-095/env/bin/python')
        settings['asr_python'] = path('asr_python', '.venv/bin/python')
        settings['ffmpeg_lib'] = str(install/'lib/ffmpeg7') if getattr(sys,'frozen',False) else '/opt/homebrew/opt/ffmpeg@7/lib'
    required=[Path(settings['python']),Path(settings['asr_python']),(workspace/'app/advanced_engine.py' if (workspace/'app/advanced_engine.py').is_file() else workspace/'app/advanced_engine.pyc'),
        workspace/'models/whisper-turbo/model.bin',Path(settings['alignment_model'])/'pytorch_model.bin',
        Path(settings['alignment_model'])/'config.json']
    if require_diarization:
        required += [Path(settings['diarization_model'])/'config.yaml',
        Path(settings['diarization_model'])/'segmentation/pytorch_model.bin',
        Path(settings['diarization_model'])/'embedding/pytorch_model.bin',Path(settings['diarization_model'])/'plda/plda.npz']
    missing=[str(p) for p in required if not p.is_file()]
    if missing:raise ValueError('Recursos avançados indisponíveis. Arquivo ausente: '+missing[0])
    return settings



def parse_time(text):
    """HH:MM:SS, MM:SS or SS (r3: same input style as the download clip)."""
    if not text.strip():return None
    parts=text.strip().split(':')
    if not 1<=len(parts)<=3:raise ValueError('Use MM:SS ou HH:MM:SS no trecho.')
    try:values=[int(part) for part in parts]
    except ValueError:raise ValueError('Use MM:SS ou HH:MM:SS no trecho.')
    hours,minutes,seconds=([0,0]+values)[-3:]
    if hours<0 or (len(parts)>1 and not 0<=seconds<60) or (len(parts)==3 and not 0<=minutes<60) or minutes<0 or seconds<0:
        raise ValueError('Intervalo do trecho inválido.')
    return hours*3600+minutes*60+seconds
