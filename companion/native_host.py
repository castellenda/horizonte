"""Chromium stdio host. The only executable it can launch is its installed app."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import re
from .identity import EXTENSION_ID
from .protocol import read_frame,encode,validate,response
from .windows import exchange
import uuid

def verified_exchange(request,application,probe_timeout=1500):
    probe=dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command='ping')
    identity=exchange(probe,probe_timeout)
    if (not identity.get('ok') or not identity.get('connected')
        or identity.get('main_application') is not True
        or (not identity.get('visible') and 'background' not in identity.get('capabilities',[]))
        or Path(identity.get('application','')).resolve()!=application):
        raise ValueError('APP_MISMATCH')
    if request['command'] in ('open','task_open','transcript_open','activate','assistant') and os.name=='nt':
        # Delegate the browser-started host's foreground permission to the GUI.
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(identity['pid'])
    result=identity if request['command']=='ping' else exchange(request,5000)
    if request['command']=='ping':result={**result,'id':request['id']}
    # Process identity is verified here; never expose local paths to a page.
    return {key:value for key,value in result.items() if key not in ('application','main_application','visible')}

def dispatch(request):
    if sys.platform == 'darwin':
        from .macos import dispatch as macos_dispatch
        return macos_dispatch(request)
    base=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
    config=json.loads((base/'host_config.json').read_text(encoding='utf-8'))
    if set(config)-{'application','qa','qa_host'} or 'application' not in config or ('qa' in config and type(config['qa']) is not bool):raise ValueError('HOST_CONFIG')
    from .packaging import host_for_config
    host_for_config(config)
    # Shipping hosts always use the main per-user application namespace.
    # Test state overrides must never make a headless fixture look connected.
    os.environ.pop('DOWNLOADER_DATA',None)
    if config.get('qa'):os.environ['DOWNLOADER_DATA']=str((base.parent/'qa-state').resolve())
    else:
        from app.installation import configure_environment
        configure_environment(base.parent)
    application=(base/config['application']).resolve()
    if not re.fullmatch(r'HorizonteDownloader-(?:0\.9\.\d+(?:\.\d+)?|1\.0\.0\.\d+)\.exe',application.name) or not application.is_file():raise ValueError('APP_NOT_INSTALLED')
    try:return verified_exchange(request,application)
    except (OSError,TimeoutError):
        if request['command'] not in ('enqueue','open','retry','task_open','transcribe','transcript_text','transcript_open','transcript_reveal','save_images'):return response(request,True,'APP_CLOSED',connected=False,host_version='1.0.0-rc6')
    subprocess.Popen([str(application)]+(['--background'] if request['command'] in ('enqueue','retry','transcribe','transcript_text','transcript_reveal','save_images') else [])+(['--qa-observe'] if config.get('qa') else []),cwd=application.parent,
                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),close_fds=True)
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        try:return verified_exchange(request,application,probe_timeout=300)
        except (OSError,TimeoutError):time.sleep(.1)
    return response(request,False,'APP_START_TIMEOUT',connected=False)

def main():
    if len(sys.argv)==2 and sys.argv[1] in ('--register','--repair','--unregister','--check-registration'):
        try:
            if sys.platform == 'darwin':
                from .macos import install
                if sys.argv[1] not in ('--register', '--repair'):
                    raise ValueError('Use the macOS registration plan for inspection/removal')
                print(json.dumps(install(), ensure_ascii=True))
                return 0
            from .install import register,inspect
            result=inspect() if sys.argv[1]=='--check-registration' else register(remove=sys.argv[1]=='--unregister',repair_stale=sys.argv[1]=='--repair')
            print(json.dumps(result,ensure_ascii=True));return 0
        except Exception as exc:
            sys.stderr.write('Companion registration: '+str(exc)+'\n');return 1
    if len(sys.argv)<2 or sys.argv[1]!='chrome-extension://'+EXTENSION_ID+'/':return 2
    if os.name=='nt':
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(),os.O_BINARY);msvcrt.setmode(sys.stdout.fileno(),os.O_BINARY)
    while True:
        request=None
        try:
            request=read_frame(sys.stdin.buffer)
            if request is None:return 0
            request=validate(request)
            result=dispatch(request)
        except (ValueError,UnicodeError,json.JSONDecodeError) as exc:
            result=response(request,False,str(exc) if str(exc).isupper() else 'INVALID_MESSAGE')
        except Exception:
            result=response(request,False,'HOST_ERROR')
        sys.stdout.buffer.write(encode(result));sys.stdout.buffer.flush()

if __name__=='__main__':raise SystemExit(main())
