"""Local test-runtime discovery; never reads credentials or downloads models."""
import json
import sys
from pathlib import Path
from .paths import root


def configuration():
    if getattr(sys,'frozen',False):
        marker=root()/'advanced-runtime.json'
        if not marker.is_file():raise ValueError('Recursos avançados indisponíveis. A transcrição simples continua disponível.')
        workspace=Path(json.loads(marker.read_text(encoding='utf-8'))['workspace']).resolve()
    else:workspace=root()
    base=workspace/'data/diarization-095'
    settings=dict(workspace=str(workspace),python=str(base/'env/Scripts/python.exe'),
        asr_python=str(workspace/'.venv/Scripts/python.exe'),alignment_model=str(base/'models/alignment'),
        diarization_model=str(base/'models/community-1'))
    required=[Path(settings['python']),Path(settings['asr_python']),workspace/'app/advanced_engine.py',
        workspace/'models/whisper-turbo/model.bin',Path(settings['alignment_model'])/'pytorch_model.bin',
        Path(settings['alignment_model'])/'config.json',Path(settings['diarization_model'])/'config.yaml',
        Path(settings['diarization_model'])/'segmentation/pytorch_model.bin',
        Path(settings['diarization_model'])/'embedding/pytorch_model.bin',Path(settings['diarization_model'])/'plda/plda.npz']
    if not all(p.is_file() for p in required):
        raise ValueError('Recursos avançados indisponíveis. A transcrição simples continua disponível.')
    return settings


def parse_time(text):
    if not text.strip():return None
    parts=text.strip().split(':')
    if len(parts)!=3:raise ValueError('Use o formato HH:MM:SS no trecho.')
    try:hours,minutes,seconds=map(int,parts)
    except ValueError:raise ValueError('Use o formato HH:MM:SS no trecho.')
    if hours<0 or not 0<=minutes<60 or not 0<=seconds<60:raise ValueError('Intervalo do trecho inválido.')
    return hours*3600+minutes*60+seconds
