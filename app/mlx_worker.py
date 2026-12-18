"""Private JSON-line worker: one loaded MLX model per RC6 transcription job."""
import json,sys,time,resource,traceback,importlib
import numpy as np
import mlx.core as mx
from mlx_whisper.audio import log_mel_spectrogram,pad_or_trim,N_FRAMES
from mlx_whisper.decoding import detect_language

def main():
    if not mx.metal.is_available():raise RuntimeError('Metal is unavailable')
    mx.set_default_device(mx.gpu)
    module=importlib.import_module('mlx_whisper.transcribe')
    model=None;path=None
    for line in sys.stdin:
        try:
            request=json.loads(line);operation=request['operation']
            if operation=='close':return 0
            before=resource.getrusage(resource.RUSAGE_SELF);started=time.perf_counter()
            if operation=='load':
                path=request['model'];model=module.ModelHolder.get_model(path,mx.float16)
                result={'loaded':True,'device':str(mx.default_device()),'precision':'float16'}
            else:
                if model is None:raise RuntimeError('MLX model was not loaded')
                audio=np.load(request['audio'],allow_pickle=False)
                if operation=='detect':
                    mel=log_mel_spectrogram(audio,n_mels=model.dims.n_mels)
                    mel=pad_or_trim(mel,N_FRAMES,axis=-2).astype(mx.float16)
                    _,probabilities=detect_language(model,mel)
                    if isinstance(probabilities,list):probabilities=probabilities[0]
                    language=max(probabilities,key=probabilities.get)
                    result={'language':language,'probability':float(probabilities[language]),'probabilities':probabilities}
                elif operation=='transcribe':
                    value=module.transcribe(audio,path_or_hf_repo=path,verbose=None,language=request.get('language'),
                        temperature=0.,condition_on_previous_text=False,fp16=True,initial_prompt=request.get('initial_prompt'))
                    result={'segments':[{k:segment[k] for k in ('start','end','text','avg_logprob','no_speech_prob') if k in segment} for segment in value['segments']],
                            'language':value.get('language'),'text':value.get('text')}
                else:raise ValueError('Unknown MLX operation')
            mx.synchronize()
            elapsed=time.perf_counter()-started;after=resource.getrusage(resource.RUSAGE_SELF)
            metrics={'seconds':elapsed,'cpu_process_percent':100*((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))/max(elapsed,.000001),
                     'peak_rss_bytes':after.ru_maxrss,'mlx_peak_allocated_bytes':mx.get_peak_memory(),'device':str(mx.default_device())}
            print(json.dumps({'ok':True,'result':result,'metrics':metrics}),flush=True)
        except Exception as error:
            print(json.dumps({'ok':False,'error':type(error).__name__+': '+str(error)}),flush=True)
    return 0
if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:print(json.dumps({'ok':False,'error':str(error)}),flush=True);raise SystemExit(1)
