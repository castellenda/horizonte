"""Compatible RC6 ASR adapters; exports/checkpoints remain in transcription.py."""
from pathlib import Path
from types import SimpleNamespace
import json,os,queue,subprocess,threading,time,uuid,gc
from .paths import root

def candidates(requested):
    if requested not in ('auto','mlx','cpu'):raise ValueError('Modo de processamento inválido no macOS.')
    if requested in ('auto','mlx'):yield 'mlx','float16'
    if requested in ('auto','cpu'):yield 'cpu','int8'

class MLXBackend:
    def __init__(self,check,work,python=None,model=None):
        self.check=check;self.work=Path(work);self.work.mkdir(parents=True,exist_ok=True)
        self.python=Path(python or os.environ.get('HORIZONTE_MLX_PYTHON', str(root()/'data/mlx-whisper/env/bin/python')))
        self.model=Path(model or os.environ.get('HORIZONTE_MLX_MODEL', str(root()/'models/whisper-turbo-mlx')))
        self.process=None;self.metrics=[]
        if not self.python.is_file() or not (self.model/'weights.safetensors').is_file():
            raise RuntimeError('GPU Apple (MLX) indisponível. Selecione CPU (compatibilidade) ou instale o runtime MLX.')
        env=dict(os.environ,HF_HUB_OFFLINE='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',HF_HUB_DISABLE_TELEMETRY='1',
                 HF_TOKEN='',HUGGING_FACE_HUB_TOKEN='',PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1')
        self.errors=(self.work/('mlx-'+uuid.uuid4().hex+'.log')).open('w')
        self.process=subprocess.Popen([str(self.python),'-m','app.mlx_worker'],cwd=root(),env=env,stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE,stderr=self.errors,text=True,bufsize=1)
        self.responses=queue.Queue()
        def read():
            try:
                for line in self.process.stdout:self.responses.put(line)
            finally:self.responses.put(None)
        self.reader=threading.Thread(target=read,daemon=True);self.reader.start()
        try:self.load_metrics=self.rpc('load',model=str(self.model))
        except BaseException:self.close();raise
    def rpc(self,operation,**arguments):
        self.check()
        try:self.process.stdin.write(json.dumps(dict(operation=operation,**arguments))+'\n');self.process.stdin.flush()
        except (BrokenPipeError,OSError) as exc:raise RuntimeError('O backend MLX foi interrompido.') from exc
        deadline=time.monotonic()+600
        while time.monotonic()<deadline:
            self.check()
            try:line=self.responses.get(timeout=.05)
            except queue.Empty:continue
            if line is None:raise RuntimeError('O backend MLX foi interrompido.')
            try:value=json.loads(line)
            except ValueError:continue
            if not value.get('ok'):raise RuntimeError('GPU Apple (MLX): '+value.get('error','Falha no processamento.'))
            self.metrics.append(dict(operation=operation,**value.get('metrics',{})))
            return value['result']
        raise RuntimeError('O backend MLX excedeu o tempo de resposta.')
    def invoke_audio(self,operation,audio,**arguments):
        import numpy as np
        from faster_whisper.audio import decode_audio
        samples=decode_audio(str(audio)) if isinstance(audio,(str,Path)) else np.asarray(audio,dtype=np.float32)
        path=self.work/('mlx-input-'+uuid.uuid4().hex+'.npy')
        try:
            with path.open('xb') as f:np.save(f,samples,allow_pickle=False)
            return self.rpc(operation,audio=str(path),**arguments)
        finally:path.unlink(missing_ok=True)
    def detect_language(self,audio):
        value=self.invoke_audio('detect',audio)
        return value['language'],value['probability'],value['probabilities']
    def transcribe(self,audio,language=None,beam_size=5,vad_filter=False,**options):
        from faster_whisper.audio import decode_audio
        samples=decode_audio(str(audio)) if isinstance(audio,(str,Path)) else audio
        mapping=None
        if vad_filter:
            from faster_whisper.vad import get_speech_timestamps,VadOptions,collect_chunks,SpeechTimestampsMap
            spans=get_speech_timestamps(samples,VadOptions())
            if not spans:return iter([]),SimpleNamespace(language=language)
            samples=collect_chunks(samples,spans)[0][0];mapping=SpeechTimestampsMap(spans,16000)
        value=self.invoke_audio('transcribe',samples,language=language,initial_prompt=options.get('initial_prompt'))
        segments=[]
        for row in value['segments']:
            self.check();row=dict(row)
            if mapping:
                row['start']=mapping.get_original_time(row['start']);row['end']=mapping.get_original_time(row['end'],is_end=True)
            if 'avg_logprob' not in row or 'no_speech_prob' not in row:
                raise RuntimeError('O backend MLX não retornou os diagnósticos reais do segmento.')
            segments.append(SimpleNamespace(**row))
        return iter(segments),SimpleNamespace(language=value.get('language'))
    def close(self):
        process=self.process
        if process:
            if process.poll() is None:
                try:process.stdin.write('{"operation":"close"}\n');process.stdin.flush();process.wait(timeout=.2)
                except (OSError,subprocess.TimeoutExpired):
                    process.terminate()
                    try:process.wait(timeout=2)
                    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=2)
            for stream in (process.stdin,process.stdout):
                if stream:stream.close()
            self.reader.join(timeout=1);self.process=None
        if hasattr(self,'errors'):self.errors.close()
