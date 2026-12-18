"""Durable Companion receipts around the existing single transcription worker.

No extraction/ML runs here. The download queue and its QProcess are untouched.
Browser requests contain IDs/options, never filesystem paths.
"""
import hashlib
import json
import math
import sys
import time
import uuid
from pathlib import Path
from PySide6.QtCore import QObject, QTimer
from companion.protocol import fingerprint, response
from .paths import data_dir
from . import transcription_project as projects

ACTIVE={'starting','processing'}


class CompanionTranscriptions(QObject):
    def __init__(self,window):
        super().__init__(window);self.window=window;self.page=window.transcription_page
        self.path=data_dir()/'companion-transcriptions.json';self.tasks={};self.receipts={};self.copies={}
        from .thumbnails import ThumbnailLoader
        self.thumbnails=ThumbnailLoader(self)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(350);self.timer.timeout.connect(self.flush_progress)
        if self.path.is_file():
            value=json.loads(self.path.read_text(encoding='utf-8'));self.tasks=value['tasks'];self.receipts=value['receipts']
            for task in self.tasks.values():
                if task['state'] in ACTIVE:task.update(state='interrupted',percent=None,error='TRANSCRIPTION_INTERRUPTED')
        self.page.companionEvent.connect(self.worker_event);self.page.companionFinished.connect(self.finished)
        self.save()

    def save(self):
        self.timer.stop();projects.atomic(self.path,dict(schema=1,tasks=self.tasks,receipts=self.receipts))

    def flush_progress(self):
        try:self.save()
        except OSError:
            # A disk error must never unwind through Qt or affect downloads.
            # Keep the live worker and retry the durable snapshot on next event.
            self.timer.start()

    def snapshot(self,task):
        complete=task['state']=='completed';available=False
        if complete:
            try:self.project(task);available=True
            except (OSError,ValueError,KeyError):pass
        return dict(id=task['id'],kind='transcription',title=task.get('title','')[:300],state=task['state'],
            stage=task.get('stage','preparing'),percent=task.get('percent'),error=task.get('error'),
            available=available,format='TXT · SRT' if task['job']['output']=='both' else task['job']['output'].upper(),thumbnail=task.get('thumbnail',''),
            speakers=task['speakers'],timecodes=task['timecodes'],
            actions=['transcript_text','transcript_open','transcript_reveal'] if available else [])

    def project(self,task):
        parent=(data_dir()/'transcription/projects').resolve()
        path=(parent/task['id']/'project.json').resolve()
        if not path.is_relative_to(parent) or path.parent.name!=task['id']:raise ValueError('RESULT_NOT_FOUND')
        project=projects.load(path)
        if project['id']!=task['id']:raise ValueError('RESULT_NOT_FOUND')
        return path,project

    def start(self,request,common):
        previous=self.receipts.get(request['id']);digest=fingerprint(request)
        if previous:
            if previous['fingerprint']!=digest:raise ValueError('REQUEST_CONFLICT')
            return response(request,True,'ACCEPTED',task_id=previous['task_id'],kind='transcription',persisted=True,duplicate=True,**common)
        if self.page.busy():return response(request,False,'TRANSCRIPTION_BUSY',**common)
        if len(self.tasks)>=2000:return response(request,False,'TRANSCRIPTION_LIMIT',**common)
        from .playlists import mixed_video_playlist
        from urllib.parse import urlsplit,parse_qs
        url=request['url'];parsed=urlsplit(url)
        if mixed_video_playlist(url) or (parsed.hostname or '').lower() in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com') and (parsed.path=='/playlist' or parse_qs(parsed.query).get('list')):
            return response(request,False,'INDIVIDUAL_VIDEO_REQUIRED',**common)
        advanced=request['speakers'] or request['timecodes'];language=self.page.language.currentData()
        if advanced and language not in (None,'pt'):return response(request,False,'ADVANCED_LANGUAGE_UNSUPPORTED',**common)
        identifier=uuid.uuid4().hex;destination=self.page.destination.text().strip()
        if not destination:return response(request,False,'TRANSCRIPTION_DESTINATION',**common)
        job=dict(id=identifier,action='transcribe',source='url',url=url,destination=str(Path(destination).expanduser().resolve()),
            language=language,device=('auto' if sys.platform=='darwin' else self.page.device.currentData()),output=self.page.output.currentData())
        if self.window.store.get('audio_language'):job['audio_language']=self.window.store.get('audio_language')
        if advanced:
            try:
                from .advanced_runtime import configuration
                job.update(advanced=True,advanced_runtime=configuration(require_diarization=request['speakers']),data_directory=str(data_dir()),
                    advanced_options=dict(speakers=request['speakers'],timecodes=True,  # r6: timestamps always kept
                        speakers_expected=(request['speakers_expected'] if 'speakers_expected' in request else self.page.expected_speakers.value()) if request['speakers'] else 0,
                        start=0,end=None))
            except (OSError,ValueError):return response(request,False,'ADVANCED_UNAVAILABLE',**common)
        task=dict(id=identifier,kind='transcription',job=job,speakers=request['speakers'],timecodes=request['timecodes'],
            state='starting',stage='preparing',percent=None,created=time.time(),title='',error=None,paths=[],complete_received=False)
        self.tasks[identifier]=task;self.receipts[request['id']]=dict(fingerprint=digest,task_id=identifier)
        try:self.save() # Receipt reaches disk before launching or acknowledging work.
        except OSError:
            del self.tasks[identifier];del self.receipts[request['id']]
            return response(request,False,'TRANSCRIPTION_STORAGE',**common)
        try:
            self.page.start(job=job,external=True)
            if self.page.process is None:
                task.update(state='failed',error='TRANSCRIPTION_START_FAILED',percent=None);self.save()
        except Exception as exc:
            task.update(state='failed',error='TRANSCRIPTION_START_FAILED',details=str(exc),percent=None);self.save()
        return response(request,True,'ACCEPTED',task_id=identifier,kind='transcription',persisted=True,duplicate=False,**common)

    def worker_event(self,identifier,event):
        task=self.tasks.get(identifier)
        if not task:return
        name=event['event'];task['state']='processing'
        if name=='metadata':
            task['title']=str(event.get('title') or '')
            if event.get('thumbnail'):self.thumbnails.load(event['thumbnail'],lambda image:self.thumbnail(identifier,image))
        elif name=='stage':
            text=event.get('message','')
            stage=('extraction' if text.startswith(('Analisando','Preparando','Extraindo')) else
                'export' if text.startswith('Exportando') else 'transcription')
            task.update(stage=stage,percent=None)
        elif name in ('audio_progress','transcription_progress','advanced_progress'):
            value=event.get('percent')
            if value is not None and (not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=100):value=None
            task.update(stage=event.get('stage') or ('extraction' if name=='audio_progress' else 'transcription'),percent=value)
        elif name=='complete':
            # Completion is acknowledged only after the worker exits successfully
            # and both durable project and exports have been verified below.
            task.update(complete_received=True,paths=event['paths'],stage='export',percent=None)
            if event.get('title'):task['title']=event['title']
        elif name in ('error','cancelled'):
            text=event.get('message','');task.update(details=text,percent=None)
            task['error']='ADVANCED_LANGUAGE_UNSUPPORTED' if 'português' in text and task['job'].get('advanced') else 'TRANSCRIPTION_FAILED'
            if 'identificar o idioma' in text:task['error']='LANGUAGE_UNCERTAIN'
            if name=='cancelled':task['error']='TRANSCRIPTION_INTERRUPTED'
        self.timer.start()

    def thumbnail(self,identifier,image):
        if image.isNull() or identifier not in self.tasks:return
        import base64
        from PySide6.QtCore import QByteArray,QBuffer,QIODevice
        data=QByteArray();buffer=QBuffer(data);buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.scaledToWidth(100).save(buffer,'PNG')
        if len(data)<=15000:
            self.tasks[identifier]['thumbnail']='data:image/png;base64,'+base64.b64encode(bytes(data)).decode('ascii');self.timer.start()

    def finished(self,identifier,code,cancelled):
        task=self.tasks.get(identifier)
        if not task:return
        try:
            if cancelled or code or not task['complete_received'] or task.get('error'):raise ValueError('Worker did not complete')
            self.project(task)
            destination=Path(task['job']['destination']).resolve()
            if not task['paths'] or not all(Path(p).resolve().parent==destination and Path(p).is_file() and Path(p).stat().st_size for p in task['paths']):
                raise ValueError('Exports unavailable')
            task.update(state='completed',stage='completed',percent=100,error=None,completed_at=time.time())
        except (OSError,ValueError,KeyError) as exc:
            task.update(state='cancelled' if cancelled else 'failed',percent=None,error=task.get('error') or 'TRANSCRIPTION_FAILED')
            task.setdefault('details',str(exc))
        self.save()

    def text_chunk(self,task,request):
        token=request.get('copy_token');cursor=request.get('cursor',0);now=time.monotonic()
        self.copies={key:value for key,value in self.copies.items() if now-value['created']<600}
        if token is None:
            if cursor:raise ValueError('COPY_EXPIRED')
            _,project=self.project(task)
            text=projects.render(project,task['speakers'],task['timecodes'])[0]
            if not text.strip():raise ValueError('RESULT_NOT_FOUND')
            token=uuid.uuid4().hex
            if len(self.copies)>=2:self.copies.pop(next(iter(self.copies)))
            self.copies[token]=dict(id=task['id'],text=text,sha256=hashlib.sha256(text.encode('utf-8')).hexdigest(),created=now)
        cached=self.copies.get(token)
        if not cached or cached['id']!=task['id'] or cursor>len(cached['text']):raise ValueError('COPY_EXPIRED')
        text=cached['text'];chunk=text[cursor:cursor+6000];end=cursor+len(chunk)
        return dict(copy_token=token,text=chunk,total=len(text),sha256=cached['sha256'],next_cursor=end if end<len(text) else None)

    def handle(self,request,common):
        if request['command']=='transcribe':return self.start(request,common)
        task=self.tasks.get(request['task_id'])
        if not task:return response(request,False,'RESULT_NOT_FOUND',**common)
        if request['command']=='transcript_status':return response(request,True,'TASK_STATUS',task=self.snapshot(task),**common)
        if task['state']!='completed':return response(request,False,'RESULT_NOT_READY',**common)
        try:
            command=request['command']
            path,project=self.project(task)
            if command=='transcript_text':return response(request,True,'TRANSCRIPT_TEXT',**self.text_chunk(task,request),**common)
            if command=='transcript_open':
                if self.page.busy():return response(request,False,'TRANSCRIPTION_BUSY',**common)
                from .companion_bridge import focus_window
                focus_window(self.window);self.window.navigate('transcribe');self.page.load_project(path)
                from .i18n import tr
                self.page.status.setText(tr('Resultado aberto sem reprocessamento.'))
            elif command=='transcript_reveal':
                destination=Path(task['job']['destination']).resolve()
                exported=next((Path(p) for p in task['paths'] if Path(p).resolve().parent==destination and Path(p).is_file()),None)
                if not exported:raise ValueError('RESULT_NOT_FOUND')
                from .explorer import reveal
                result=reveal(exported)
                return response(request,True,'RESULT_OPENED',focused=result.get('focused',False),**common)
            return response(request,True,'RESULT_OPENED',**common)
        except (OSError,ValueError,KeyError) as exc:
            return response(request,False,'COPY_EXPIRED' if str(exc)=='COPY_EXPIRED' else 'RESULT_NOT_FOUND',**common)
