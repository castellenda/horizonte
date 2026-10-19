"""URL extraction in the original runtime, without adding yt-dlp to the ML env."""
import json,os,queue,subprocess,sys,threading
from pathlib import Path


def dependencies():
    from yt_dlp import YoutubeDL
    from yt_dlp.version import __version__
    from yt_dlp_ejs.yt import solver
    from curl_cffi import Curl
    import yt_dlp
    from .runtime import extraction_options
    return dict(python=sys.executable,pid=os.getpid(),yt_dlp_version=__version__,
                yt_dlp_module=yt_dlp.__file__,js_runtime=extraction_options().get('js_runtimes'))


def extract_in_runtime(job,settings,task,emit,check):
    target=task/'source-result.json';target.unlink(missing_ok=True)
    process=subprocess.Popen([settings['asr_python'],'-u','-m','app.transcription_source',str(task/'task.json')],
        cwd=settings['workspace'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        text=True,encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    lines=queue.Queue();failure=None
    def read():
        try:
            for line in process.stdout:lines.put(line)
        finally:lines.put(None)
    reader=threading.Thread(target=read,daemon=True);reader.start()
    try:
        ended=False
        while not ended:
            check()
            try:line=lines.get(timeout=.1)
            except queue.Empty:continue
            if line is None:ended=True;continue
            try:value=json.loads(line)
            except (ValueError,TypeError):
                if line.strip():emit('log',message=line.rstrip())
                continue
            name=value.pop('event')
            if name=='error':failure=value['message']
            else:emit(name,**value)
        code=process.wait();check()
        if code or failure or not target.is_file():raise RuntimeError(failure or 'Não foi possível extrair o áudio. Consulte os detalhes da operação.')
        result=json.loads(target.read_text(encoding='utf-8'))
        audio=Path(result['input']).resolve()
        if not audio.is_relative_to((task/'media').resolve()) or not audio.is_file():raise ValueError('Áudio temporário fora da tarefa.')
        return audio,result['metadata']
    finally:
        if process.poll() is None:
            try:process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                if os.name=='nt':subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
                else:process.kill()
                process.wait(timeout=10)
        process.stdout.close();reader.join(timeout=1)


def main(path):
    from .transcription import task_directory,extract_audio,atomic_json,Cancelled
    from .worker import emit
    job=json.loads(Path(path).read_text(encoding='utf-8'));os.environ['DOWNLOADER_DATA']=job['data_directory']
    task=task_directory(job['id'])
    def check():
        if (task/'cancel').exists():raise Cancelled()
    try:
        check();emit('runtime_dependency',role='url_extraction',**dependencies())
        media=task/'media';media.mkdir(exist_ok=True)
        audio,metadata=extract_audio(dict(job,action='transcribe'),media,emit,check)
        check();atomic_json(task/'source-result.json',dict(input=str(audio),metadata=metadata));return 0
    except Cancelled:return 2
    except Exception as exc:
        import traceback
        emit('log',message=traceback.format_exc())
        from .runtime import extraction_message
        text=('Não foi possível carregar uma dependência de extração. Consulte os detalhes da operação.'
              if isinstance(exc,ImportError) else extraction_message(exc))
        emit('error',message=text);return 1


if __name__=='__main__':sys.exit(main(sys.argv[1]))
