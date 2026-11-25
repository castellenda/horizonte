"""User-only Qt named pipe forwarding commands to the EXISTING queue controller."""
import json
import struct
import time
import uuid
import os
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QTimer, QLockFile
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from companion.protocol import validate,encode,response,fingerprint,MAX_BYTES
from companion.windows import pipe_name
from .paths import data_dir,root
from .playlists import mixed_video_playlist

def focus_window(window):
    if window.isMinimized():window.showNormal()
    else:window.show()
    window.raise_();window.activateWindow()
    # Respect Windows foreground restrictions; request attention if focus is
    # denied instead of attaching input queues or stealing another app's focus.
    if not window.isActiveWindow():
        from PySide6.QtWidgets import QApplication
        QApplication.alert(window,3000)



class CompanionServer(QObject):
    def __init__(self,window,name=None):
        super().__init__(window);self.window=window;self.peers={};self.connections=0
        self.server=QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.setMaxPendingConnections(8)
        if not self.server.listen(name or pipe_name()):raise OSError('COMPANION_PIPE_UNAVAILABLE')
        self.server.newConnection.connect(self.accept)

    def accept(self):
        while self.server.hasPendingConnections():
            peer=self.server.nextPendingConnection()
            if len(self.peers)>=8:peer.abort();peer.deleteLater();continue
            self.peers[peer]=bytearray()
            peer.readyRead.connect(lambda peer=peer:self.read(peer))
            peer.disconnected.connect(lambda peer=peer:self.forget(peer))
            QTimer.singleShot(6000,lambda peer=peer:peer.abort() if peer in self.peers else None)

    def forget(self,peer):
        self.peers.pop(peer,None);peer.deleteLater()

    def read(self,peer):
        buffer=self.peers.get(peer)
        if buffer is None:return
        buffer.extend(bytes(peer.readAll()))
        if len(buffer)>MAX_BYTES+4:peer.abort();return
        if len(buffer)<4:return
        length=struct.unpack('<I',buffer[:4])[0]
        if not 0<length<=MAX_BYTES:peer.abort();return
        if len(buffer)<length+4:return
        request=None
        try:
            if len(buffer)!=length+4:raise ValueError('INVALID_MESSAGE')
            request=validate(json.loads(bytes(buffer[4:]).decode('utf-8')))
            result=self.handle(request)
        except Exception as exc:
            known={'INVALID_MESSAGE','INVALID_URL','INVALID_ID','PROTOCOL_VERSION','EXPIRED_REQUEST','INVALID_COMMAND','REQUEST_CONFLICT','EXTERNAL_REQUEST_LIMIT'}
            result=response(request,False,str(exc) if str(exc) in known else 'REQUEST_REJECTED')
        peer.write(encode(result));peer.flush();peer.disconnectFromServer()

    def handle(self,request):
        window=self.window;q=window.download_queue
        if q.model is None:return response(request,False,'QUEUE_UNAVAILABLE')
        pending=sum(item['status']=='pending' for item in q.model.items)
        command=request['command']
        common=dict(connected=True,pending=pending,app_version=__import__('app.version',fromlist=['APP_ID_VERSION']).APP_ID_VERSION,protocol=1,capabilities=['task_status','task_actions','auto_start','background','transcription','parallel_activities','transcript_chunks','theme','clip','images'],
                    application=str(Path(sys.executable).resolve()),pid=os.getpid(),
                    main_application=bool(getattr(sys,'frozen',False)),visible=window.isVisible(),theme=__import__('app.theme',fromlist=['mode']).mode())
        if sys.platform == 'darwin' and not getattr(sys, 'frozen', False):
            entry = Path(sys.argv[0]).resolve()
            if entry == (root()/'main.py').resolve():
                common['source_entry'] = str(entry)
        if command=='ping':
            self.connections+=1
            if hasattr(window,'companion_assistant'):window.companion_assistant.confirm_connection()
            return response(request,True,'CONNECTED',**common)
        if getattr(getattr(window,'lifecycle',None),'exiting',False):return response(request,False,'APP_EXITING',**common)
        if command=='set_theme':
            # v1.0.4: the Companion's logo changes the app too (same reveal; pink = the hidden mode)
            from . import theme
            if theme.mode()!=request['theme']:
                if request['theme']=='pink' and hasattr(window,'hold_theme'):window.hold_theme()
                elif hasattr(window,'toggle_theme'):window.toggle_theme(request['theme'])
            common['theme']=theme.mode()
            return response(request,True,'THEME_SET',**common)
        if command=='transcribe' or command.startswith('transcript_'):
            if not getattr(window,'companion_transcriptions',None):
                from .companion_transcription import CompanionTranscriptions
                window.companion_transcriptions=CompanionTranscriptions(window)
            return window.companion_transcriptions.handle(request,common)
        if command=='enqueue':
            digest=fingerprint(request);previous=q.model.external_receipts.get(request['id'])
            if previous:
                if previous['fingerprint']!=digest:raise ValueError('REQUEST_CONFLICT')
                return response(request,True,'ACCEPTED',duplicate=True,task_ids=previous['ids'],**common)
            if mixed_video_playlist(request['url']) and request.get('download_type')!='mix':return response(request,False,'CHOICE_REQUIRED',**common)
            # Same policy snapshot, persistence, planner and serial scheduler as
            # an internal addition. No extractor runs in the IPC handler.
            # False preserves scheduler state, including an intentional pause;
            # it must not stop an active queue when auto-start is disabled.
            auto=not q.user_paused  # r6: always automatic
            job=q.policy()
            if request.get('format'):
                job.update(kind='audio' if request['format'] in ('mp3','m4a') else 'video',container=request['format'])
            if 'height' in request:job['height']=request['height'] if job['kind']=='video' else None
            if request.get('download_type')=='mix':
                from urllib.parse import urlsplit,parse_qs
                parsed=urlsplit(request['url']);query=parse_qs(parsed.query);mix_id=query.get('list',[''])[0]
                import re
                if parsed.hostname not in ('www.youtube.com','youtube.com','music.youtube.com','m.youtube.com') or parsed.path!='/watch' or not re.fullmatch(r'[A-Za-z0-9_-]{11}',query.get('v',[''])[0]) or not (mix_id=='RDMM' or re.fullmatch(r'RD[A-Za-z0-9_-]{11,200}',mix_id)):
                    return response(request,False,'INVALID_MESSAGE',**common)
                job.update(scope='mix',mix_limit=request['mix_limit'])
            elif request.get('download_type')=='playlist':job['scope']='playlist'
            elif request.get('download_type')=='video':job['scope']='video'
            if 'clip_start' in request:
                # v1.0.4: interval marked in the Companion ("Agora" on the playing video); same clip
                # record as a clip chosen in the app, so the worker cuts exactly the same way
                from .transcript_clip_ui import youtube_id
                from .partial_download import create,timestamp
                video=youtube_id(request['url'])
                if not video:return response(request,False,'CLIP_YOUTUBE_ONLY',**common)
                try:job['clip']=create(request['url'],video,request['clip_duration'],timestamp(request['clip_start']),timestamp(request['clip_end']))
                except ValueError:return response(request,False,'INVALID_MESSAGE',**common)
                job['scope']='video'
            ids=q.add([request['url']],job,external_request=(request['id'],digest),start=None,hold=False)  # r6: the queue always starts by itself
            if auto:q.auto_run=True;q.refresh();q.schedule()
            common['pending']=sum(item['status']=='pending' for item in q.model.items)
            return response(request,True,'ACCEPTED',duplicate=False,task_ids=ids,persisted=True,queue_state='paused' if q.user_paused else 'waiting',**common)
        if command in ('save_images','images_status','images_reveal'):
            return companion_images(window,request,common)
        if command in ('status','cancel','retry','reveal','play','task_open'):
            from .companion_tasks import handle_task
            return handle_task(window,request,common)
        focus_window(window)
        if command=='assistant':window.open_companion_assistant()
        if command=='open':
            if window.busy() and not q.active_id:return response(request,False,'APP_BUSY',**common)
            window.navigate('download');window.url.setText(request['url']);window.auto_timer.stop()
            window.download_scroll.ensureWidgetVisible(window.url,0,20)
            window.url.setFocus()
            if hasattr(window,'chat_download'):window.chat_download.offer(request['url'])  # v1.0.6: the link waits in the box
        return response(request,True,'OPENED',**common)


def companion_images(window,request,common):
    """v1.0.5: 'Baixar imagens' in the Companion. The app fetches only allow-listed CDN addresses
    in the background and answers at once; the popup follows the batch with images_status."""
    page=getattr(window,'images_page',None)
    if page is None:return response(request,False,'IMAGES_UNAVAILABLE',**common)
    command=request['command']
    if command=='save_images':
        from .images import instagram_code
        code=instagram_code(request['url'])
        if not code:return response(request,False,'INSTAGRAM_POST_REQUIRED',**common)
        receipts=page.__dict__.setdefault('companion_receipts',{})
        batch=receipts.get(request['id'])
        if batch is None:
            batch=receipts[request['id']]=page.companion_save(request['images'],request.get('author') or '','https://www.instagram.com/p/%s/'%code,code,request.get('video_indexes') or [])
        return response(request,True,'ACCEPTED',task_id=batch,total=len(request['images']),persisted=True,**common)
    state=page.batches.get(request['task_id'])
    if not state:return response(request,False,'TASK_NOT_FOUND',**common)
    if command=='images_status':
        return response(request,True,'IMAGES_STATUS',done=state['done'],saved=state['saved'],failed=state['failed'],total=state['total'],**common)
    paths=[p for p in state.get('paths',[]) if Path(p).is_file()]
    try:
        if paths:
            from .desktop import reveal_file
            result=reveal_file(paths[0])
        else:
            from .explorer import reveal
            Path(state['folder']).mkdir(parents=True,exist_ok=True);result=reveal(Path(state['folder']))
    except OSError:return response(request,False,'FILE_UNAVAILABLE',**common)
    return response(request,True,'FILE_OPENED',focused=isinstance(result,dict) and result.get('focused',False),**common)


def launch_single(app,window_factory):
    """All normal 0.9 launches share one user/data-directory lock and server."""
    lock=QLockFile(str(data_dir()/'application.lock'));lock.setStaleLockTime(0)
    background='--background' in sys.argv
    if not lock.tryLock(0):
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            peer=QLocalSocket();peer.connectToServer(pipe_name())
            if peer.waitForConnected(300):
                command='ping' if background else 'assistant' if '--companion-assistant' in sys.argv else 'activate'
                peer.write(encode(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command)))
                peer.waitForBytesWritten(1000);ok=peer.waitForReadyRead(3000);peer.disconnectFromServer()
                return 0 if ok else 1
            time.sleep(.05)
        return 1
    window=window_factory()
    try:
        bridge=CompanionServer(window);window.companion_server=bridge
        from .background import BackgroundController
        from PySide6.QtWidgets import QSystemTrayIcon
        window.lifecycle=BackgroundController(window)
        if not background or not QSystemTrayIcon.isSystemTrayAvailable():window.show()
        if '--companion-assistant' in sys.argv:QTimer.singleShot(0,window.open_companion_assistant)
        if not (root()/'installation.json').is_file():
            from .background_check import attach
            attach(window)
        result=app.exec();window.lifecycle.dispose();return result
    finally:lock.unlock()
