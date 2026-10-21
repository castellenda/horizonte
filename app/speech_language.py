"""Bounded speech-based language preflight using the already loaded Whisper/VAD."""
from pathlib import Path

def consensus(samples):
    valid=[s for s in samples if s['speech_seconds']>=1.5 and s['probability']>=.75]
    if not valid:raise ValueError('Não foi possível identificar o idioma: fala insuficiente ou inconclusiva. Selecione o idioma no aplicativo e tente novamente.')
    votes={}
    for s in valid:votes[s['language']]=votes.get(s['language'],0)+s['probability']
    winner=max(votes,key=votes.get)
    if len(votes)>1 and votes[winner]/sum(votes.values())<.75:
        raise ValueError('Não foi possível identificar o idioma: amostras de fala inconsistentes. Selecione o idioma no aplicativo e tente novamente.')
    return winner

def detect(model,path,duration,media,check):
    import numpy as np
    from faster_whisper.audio import decode_audio
    from faster_whisper.vad import get_speech_timestamps,VadOptions
    from .transcription import run_process
    from .paths import media_tools
    ffmpeg,_=media_tools();samples=[]
    starts=sorted({round(max(0,duration-45)*fraction,2) for fraction in (0,.25,.5,.75,1)})
    for start in starts:
        check();target=Path(media)/'language-sample.wav'
        run_process([ffmpeg,'-nostdin','-v','error','-y','-ss',str(start),'-i',str(path),'-t','45','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(target)],check)
        audio=decode_audio(str(target),sampling_rate=16000)
        spans=get_speech_timestamps(audio,VadOptions(min_speech_duration_ms=300,min_silence_duration_ms=250))
        voiced=np.concatenate([audio[s['start']:s['end']] for s in spans]) if spans else np.array([],dtype=np.float32)
        seconds=len(voiced)/16000
        if seconds<1.5:continue
        voiced=voiced[:30*16000];lang,prob,_=model.detect_language(audio=voiced)
        # Confirm speech with real recognized tokens; never accept an
        # instrumental VAD false positive solely as evidence of a language.
        segments,_=model.transcribe(voiced[:12*16000],language=lang,beam_size=1,condition_on_previous_text=False)
        words=[s.text for s in segments if getattr(s,'no_speech_prob',0)<.5 and getattr(s,'avg_logprob',0)>-1]
        text=' '.join(words).strip()
        if sum(c.isalpha() for c in text)<4 or text.startswith(('♪','[','(')):continue
        samples.append(dict(offset=start,speech_seconds=round(seconds,2),language=lang,probability=round(float(prob),4)))
    target=Path(media)/'language-sample.wav';target.unlink(missing_ok=True)
    diagnostic=dict(requested_language=None,detected_language=None,samples=samples,method='bounded-multi-region-vad-whisper')
    try:winner=consensus(samples)
    except ValueError as exc:
        exc.diagnostic=diagnostic;raise
    return winner,dict(diagnostic,detected_language=winner)
