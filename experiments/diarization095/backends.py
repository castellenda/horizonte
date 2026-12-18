"""Real local backends, executed in separate processes to isolate CUDA DLLs."""
import gc
import math
import numbers
import os
import time
import uuid
import wave
from pathlib import Path

from .storage import atomic, read, sha
from .document import aligned_segment


def check(config):
    if (Path(config['run'])/'cancel').exists():
        raise InterruptedError('Cancelled; committed stages were preserved.')


def emit(stage, completed=None, total=None, **extra):
    import json
    # pyannote hooks may pass NumPy counters; keep wire events numeric JSON
    # without importing NumPy or changing the production transcription engine.
    def scalar(value):
        if isinstance(value,numbers.Integral):return int(value)
        if isinstance(value,numbers.Real):return float(value)
        return value
    completed,total=scalar(completed),scalar(total)
    print(json.dumps(dict(event='progress',stage=stage,completed=completed,total=total,**extra),
                     ensure_ascii=True),flush=True)


def prepare(config):
    from app.transcription import run_process
    from app.paths import media_tools
    ffmpeg,_=media_tools()
    path=Path(config['run'])/'audio.wav'
    temporary=path.with_name('audio.pending.wav')
    check(config)
    arguments=[ffmpeg,'-nostdin','-v','error','-y']
    if config.get('clip_start'):arguments+=['-ss',str(config['clip_start'])]
    arguments+=['-i',config['input']]
    if config.get('clip_end') is not None:arguments+=['-t',str(config['clip_end']-config.get('clip_start',0))]
    run_process(arguments+['-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(temporary)],lambda:check(config))
    with wave.open(str(temporary),'rb') as source:
        duration=source.getnframes()/source.getframerate()
        if duration<=0:raise ValueError('No audio samples')
    check(config);temporary.replace(path)
    emit('extraction',1,1)
    return dict(duration=duration,sample_rate=16000,channels=1,audio_sha256=sha(path))


def recognize(config):
    # Use the existing engine unchanged, in the original .venv process, with
    # entirely separate task state and exactly the same ASR model/settings.
    from app.transcription import execute, task_directory
    identifier=uuid.uuid5(uuid.NAMESPACE_URL,config['run']).hex
    os.environ['DOWNLOADER_DATA']=str(Path(config['run'])/'simple-worker')
    job=dict(id=identifier,source='local',file=str(Path(config['run'])/'audio.wav'),
             destination=str(Path(config['run'])/'simple'),language=config['language'],
             device=config.get('asr_device') or config['device'],output='both',action='transcribe')
    if config.get('capture_language'):job['advanced_metadata']=True
    if config.get('terms'):job['terms']=config['terms']   # v1.0.6.1: Nomes e termos
    device={}
    def forward(event,**value):
        if (Path(config['run'])/'cancel').exists():
            task_directory(identifier).mkdir(parents=True,exist_ok=True)
            (task_directory(identifier)/'cancel').touch()
        if event=='device':device.update(value)
        if event=='transcription_progress':
            emit('transcription',value.get('percent'),100)
        elif event=='stage':emit('transcription',message=value['message'])
    # Only this prototype's own cancellation marker is reset on an explicit resume.
    (task_directory(identifier)/'cancel').unlink(missing_ok=True)
    execute(job,forward)
    state=read(task_directory(identifier)/'checkpoint.json')
    return dict(segments=state['segments'],language=state.get('language') or config['language'],language_detection=state.get('language_detection'),duration=state['duration'],
                engine='existing app.transcription.execute / faster-whisper Turbo',**device)


def load_wave(config):
    import numpy as np
    import torch
    with wave.open(str(Path(config['run'])/'audio.wav'),'rb') as source:
        audio=np.frombuffer(source.readframes(source.getnframes()),dtype='<i2').astype('float32')/32768.
    return torch.from_numpy(audio).unsqueeze(0)


def align(config):
    import torch
    import nltk
    from whisperx.alignment import load_align_model, align as forced_align
    nltk.data.find('tokenizers/punkt_tab') # No implicit online resource lookup.
    model_dir=Path(config['alignment_model']).resolve(strict=True)
    model,metadata=load_align_model(config['language'],config['device'],model_name=str(model_dir),
                                    model_cache_only=True)
    audio=load_wave(config).squeeze(0).numpy()
    raw=read(Path(config['run'])/'asr.json')['result']['segments']
    partial=Path(config['run'])/'alignment.partial.json'
    state=read(partial) if partial.exists() else dict(completed=0,segments=[])
    dictionary=metadata['dictionary']
    for i in range(state['completed'],len(raw)):
        check(config)
        result=forced_align([raw[i]],model,metadata,audio,config['device'],
                            interpolate_method='ignore',return_char_alignments=False)
        # Preserve exactly the ASR segment text, even when WhisperX splits
        # sentences or cannot align a word. A score is a model score, not a
        # calibrated probability; no invented confidence percentages.
        segment=aligned_segment(raw[i],result,dictionary)
        state['segments'].append(segment);state['completed']=i+1
        atomic(partial,state);emit('alignment',i+1,len(raw))
    peak=torch.cuda.max_memory_allocated() if config['device']=='cuda' else None
    return dict(segments=state['segments'],language=config['language'],
                backend='whisperx',peak_torch_allocated_bytes=peak)


def diarize(config):
    import torch
    from pyannote.audio import Pipeline
    local=config.get('diarization_model')
    if not local or not Path(local).is_dir():
        raise ValueError('Community-1 requires an authorized local model copy. No credentials are read.')
    pipeline=Pipeline.from_pretrained(str(Path(local).resolve()),token=False)
    if pipeline is None:raise RuntimeError('Unable to load the authorized local Community-1 model')
    pipeline.to(torch.device(config['device']))
    def hook(step_name,step_artifact=None,file=None,total=None,completed=None,**kwargs):
        check(config);emit('diarization',completed,total,substage=step_name)
    audio=dict(waveform=load_wave(config),sample_rate=16000)
    check(config)
    options={'num_speakers':int(config['num_speakers'])} if config.get('num_speakers') else {}
    output=pipeline(audio,hook=hook,**options)
    def rows(annotation):
        return [dict(start=float(span.start),end=float(span.end),speaker_id=str(label))
                for span,_,label in annotation.itertracks(yield_label=True)]
    return dict(backend='pyannote/community-1',turns=rows(output.speaker_diarization),
                exclusive_turns=rows(output.exclusive_speaker_diarization),
                peak_torch_allocated_bytes=torch.cuda.max_memory_allocated() if config['device']=='cuda' else None,
                limitations=['Locutor IDs are recording-local clusters, not verified identities.'])


def diarize_embeddings(config):
    """Optional, explicitly limited evaluation backend, not Community-1.

    Ungated pyannote WeSpeaker embeddings + VAD + agglomerative clustering.
    No claimed overlap detection, speaker count ground truth or identity matching.
    No fixed speaker count is supplied to the clustering algorithm.
    """
    import numpy as np
    import torch
    from faster_whisper.vad import VadOptions,get_speech_timestamps
    from pyannote.audio import Model,Inference
    from sklearn.cluster import AgglomerativeClustering
    waveform=load_wave(config)
    audio=waveform.squeeze(0).numpy()
    model=Model.from_pretrained(str(Path(config['embedding_model']).resolve()/'pytorch_model.bin'),token=False)
    inference=Inference(model,window='whole',device=torch.device(config['device']))
    speech=get_speech_timestamps(audio,VadOptions(min_silence_duration_ms=250,max_speech_duration_s=3))
    windows=[];vectors=[]
    for index,span in enumerate(speech):
        check(config)
        a,b=span['start']/16000,span['end']/16000
        if b-a<.5:continue
        crop=waveform[:,span['start']:span['end']]
        vector=np.asarray(inference(dict(waveform=crop,sample_rate=16000))).reshape(-1)
        if not np.all(np.isfinite(vector)) or np.linalg.norm(vector)==0:continue
        vectors.append(vector);windows.append((a,b))
        emit('diarization',index+1,len(speech),substage='speaker_embeddings')
    if not vectors:raise ValueError('No usable speech for speaker embeddings')
    labels=([0] if len(vectors)==1 else AgglomerativeClustering(n_clusters=None,
            distance_threshold=config.get('cluster_threshold',.35),metric='cosine',linkage='average').fit_predict(vectors))
    return dict(backend='experimental-wespeaker-vad-clustering',
                turns=[dict(start=a,end=b,speaker_id=f'SPEAKER_{int(label):02}') for (a,b),label in zip(windows,labels)],
                exclusive_turns=[],cluster_threshold=config.get('cluster_threshold',.35),
                overlap_detection='unsupported',
                peak_torch_allocated_bytes=torch.cuda.max_memory_allocated() if config['device']=='cuda' else None,
                limitations=['Experimental alternative, NOT Community-1.',
                             'Cannot detect overlapping speakers; overlap status is unknown.',
                             'Short speech or speaker changes inside a VAD window can be misclustered.',
                             'Threshold is an uncalibrated hyperparameter, not a confidence percentage.',
                             'No cross-recording identity verification.'])


STAGES=dict(extraction=prepare,asr=recognize,alignment=align,
            diarization=diarize,embedding_diarization=diarize_embeddings)


def run_stage(stage,config):
    started=time.perf_counter();check(config)
    result=STAGES[stage](config);check(config)
    return dict(result=result,seconds=time.perf_counter()-started)
