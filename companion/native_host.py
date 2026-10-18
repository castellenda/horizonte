"""Chromium stdio host. The only executable it can launch is its installed app."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from .identity import EXTENSION_ID
from .protocol import read_frame,encode,validate,response
from .windows import exchange
import uuid

def verified_exchange(request,application):
    probe=dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command='ping')
    identity=exchange(probe,1500)
    if (not identity.get('ok') or not identity.get('connected')
        or identity.get('main_application') is not True
        or not identity.get('visible')
        or Path(identity.get('application','')).resolve()!=application):
        raise ValueError('APP_MISMATCH')
    if request['command']!='ping' and os.name=='nt':
        # Delegate the browser-started host's foreground permission to the GUI.
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(identity['pid'])
    result=identity if request['command']=='ping' else exchange(request,5000)
    if request['command']=='ping':result={**result,'id':request['id']}
    # Process identity is verified here; never expose local paths to a page.
    return {key:value for key,value in result.items() if key not in ('application','main_application','visible')}

def dispatch(request):
    base=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
    config=json.loads((base/'host_config.json').read_text(encoding='utf-8'))
    if set(config)!={'application'}:raise ValueError('HOST_CONFIG')
    # Shipping hosts always use the main per-user application namespace.
    # Test state overrides must never make a headless fixture look connected.
    os.environ.pop('DOWNLOADER_DATA',None)
    application=(base/config['application']).resolve()
    if application.name!='HorizonteDownloader-0.9.3.exe' or not application.is_file():raise ValueError('APP_NOT_INSTALLED')
    try:return verified_exchange(request,application)
    except (OSError,TimeoutError):
        if request['command'] in ('ping','status'):return response(request,True,'APP_CLOSED',connected=False,host_version='0.9.3')
    subprocess.Popen([str(application),'--companion-start'],cwd=application.parent,
                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),close_fds=True)
    for _ in range(60):
        try:return verified_exchange(request,application)
        except (OSError,TimeoutError):time.sleep(.1)
    return response(request,False,'APP_START_TIMEOUT',connected=False)

def main():
    if len(sys.argv)==2 and sys.argv[1] in ('--register','--unregister'):
        try:
            from .install import register
            register(remove=sys.argv[1]=='--unregister');return 0
        except Exception:
            sys.stderr.write('Companion host registration failed.\n');return 1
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
