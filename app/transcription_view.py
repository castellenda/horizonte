from .i18n import tr, message
"""Transcription page and its independent, cancellable QProcess controller."""
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path
from PySide6.QtCore import QProcess,QTimer,QUrl,Qt,Signal,QProcessEnvironment
from PySide6.QtGui import QDesktopServices,QCursor
from PySide6.QtWidgets import (QApplication,QComboBox,QFileDialog,QFrame,QHBoxLayout,QLabel,
    QLineEdit,QPlainTextEdit,QProgressBar,QPushButton,QScrollArea,QVBoxLayout,QWidget,QBoxLayout)
from .paths import data_dir,root,default_download_dir
from .catalog import validate_url
from .presentation import duration_label,human_bytes
from .transcription import task_directory,cleanup_media,atomic_json
from .interface import button,label,compact
from .segmented import SourceSwitch
from .selectors import ComboBox as QComboBox
from .status_palette import colorize
from .theme import qss
from .advanced_controls import AdvancedControls


class TranscriptionPage(AdvancedControls,QScrollArea):
    companionEvent=Signal(str,dict)
    companionFinished=Signal(str,int,bool)
    def __init__(self,window):
        super().__init__();self.window=window;self.process=None;self.paths=[];self.task_id=None
        self.buffer='';self.result=False;self.cancelled=False;self.started=0;self.elapsed_stage='';self.eta=None;self.local_path=None;self.metadata_event=None
        self.setWidgetResizable(True);self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        from .transcription_layout import build
        build(self,window)
        self.init_advanced()
        self.timer=QTimer(self);self.timer.setInterval(500);self.timer.timeout.connect(self.tick)
        self.pending=None;self.refresh_resume()
        self.source.currentIndexChanged.connect(self.change_source)
        for combo in (self.language,self.device,self.output):combo.currentIndexChanged.connect(self.update_layout_size)
        self.url.textChanged.connect(self.clear_metadata)
        self.change_source()
        from .transcription_hero import attach
        attach(self)  # v1.0.5: AI-assistant style start screen
        import os as _os
        if _os.environ.get('HORIZON_TRANSCRIBE_CLASSIC')!='1':   # the classic screen stays available (and its tests)
            from .transcription_chat import attach as chat
            chat(self)  # v1.0.6.1: Transcrever as a conversation (mockup "Transcrever na conversa")

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.update_layout_size()

    def copy_text(self):
        point=QCursor.pos()
        try:
            clipboard=QApplication.clipboard();text=self.preview.toPlainText()
            clipboard.setText(text)
            if clipboard.text()!=text:raise RuntimeError('Clipboard did not retain text')
        except Exception:
            self.copy_feedback.present(self.copy_button,tr('Não foi possível copiar.'),False,global_pos=point)
            return False
        self.copy_feedback.present(self.copy_button,tr('Copiado!'),global_pos=point)
        return True

    def update_progress_values(self,*args):
        for bar,value in ((self.audio,self.audio_percent),(self.transcription,self.transcription_percent)):
            value.setText(f'{max(0,bar.value())}%' if bar.maximum() else '—')
        if hasattr(self,'ring'):
            state=self.progress_stage.property('taskState') or 'waiting'
            self.ring.present(self.ring_value,state)
            states={'waiting':tr('Aguardando'),'analyzing':tr('Analisando…'),'downloading':tr('Baixando'),'processing':tr('Processando…'),'completed':tr('Concluído'),'failed':tr('Falhou'),'cancelled':tr('Cancelado')}
            for bar,label in zip((self.audio,self.transcription),self.stage_states):
                cancelling=getattr(self,'terminal',None)=='cancelling' and bar is self.progress_stage and bar.property('taskState')!='completed'
                label.setText(tr('Cancelando…') if cancelling else states[bar.property('taskState') or 'waiting'])
            self.stage_labels[0].setText(self.audio_prefix().rstrip(': '))

    def reset_stage_colors(self):
        colorize(self.audio,'waiting');colorize(self.transcription,'waiting')
        self.terminal=None  # a new operation (r6)
        self.progress_stage=self.audio
        self.ring_value=0
        if hasattr(self,'stage_labels'):self.stage_labels[1].setText(tr('Transcrição: ').rstrip(': '))

    def show_stage_color(self,text):
        # Interpret original worker stage messages before presentation translation.
        # This is UI state only; the worker and its workflow are unchanged.
        if text.startswith('Analisando'):
            self.progress_stage=self.audio;colorize(self.audio,'analyzing')
        elif text.startswith(('Preparando o áudio','Extraindo o áudio')):
            self.progress_stage=self.audio;colorize(self.audio,'processing')
        elif text.startswith(('Carregando Whisper','CPU:','Transcrevendo bloco','Exportando e verificando')):
            colorize(self.audio,'completed')
            self.progress_stage=self.transcription;colorize(self.transcription,'processing')

    def color_stage_failure(self,state):
        if self.progress_stage.property('taskState')!='completed':colorize(self.progress_stage,state)
        self.stop_stage_animation()

    # ---- r6: one visual system (see completion_glow.ActivityOverlay) ----
    def set_stage_progress(self,bar,percent):
        """Real percentage: green fill of the stage bar. Unknown: indeterminate bar (no number invented)."""
        colorize(bar,'processing')
        if percent is None:bar.setRange(0,0);return
        bar.setRange(0,100);bar.setValue(round(percent))
        bar.setStyleSheet(qss('QProgressBar::chunk {background:#55E2AB;}'))

    def finish_stage(self,bar):
        colorize(bar,'completed')
        if bar.maximum()==0:bar.setRange(0,100);bar.setValue(100)

    def stop_stage_animation(self):
        """No bar may keep its indeterminate (moving) look once the work stopped."""
        for bar in (self.audio,self.transcription):
            if bar.maximum()==0:bar.setRange(0,100);bar.setValue(0)

    def stage_cancelling(self):
        bar=self.progress_stage
        if bar.property('taskState')!='completed':
            colorize(bar,'waiting')
            labels=getattr(self,'stage_states',None)
            if labels:
                index=0 if bar is self.audio else 1;labels[index].setText(tr('Cancelando…'))

    def present_activity(self,celebrate=False):
        activity=getattr(self,'activity',None)
        if activity is None:return
        active=self.busy() and not getattr(self,'terminal',None) and self.operation.isVisible()
        # v1.0.3: the panel's line fills with the real percentage; without one, the green light glides
        value=getattr(self,'ring_value',None)
        if not active:activity.set_state(None)
        elif self.progress_stage is self.transcription and isinstance(value,(int,float)) and 0<value<100 and self.transcription.maximum():activity.set_state('progress',value/100)
        else:activity.set_state('processing',1.0 if self.progress_stage is self.transcription and isinstance(value,(int,float)) and value>=100 else None)
        if celebrate and self.operation.isVisible():
            from .completion_glow import CompletionGlow
            glow=getattr(self,'operation_glow',None)
            try:
                if glow is not None:glow.finish()
            except RuntimeError:pass
            self.operation_glow=CompletionGlow(self.operation,lambda:self.operation.rect() if self.operation.isVisible() else None)

    def update_layout_size(self,*args):
        from .transcription_layout import resize
        resize(self)

    def change_source(self):
        local=self.source.currentData()=='local'
        self.url.setVisible(not local);self.analyze_button.setVisible(not local)
        self.local_file.setVisible(local);self.choose_file_button.setVisible(local)
        self.input_label.setText(message(tr('Arquivo local') if local else tr('Link do vídeo')))
        self.metadata_event=None;self.render_metadata();self.update_layout_size()

    def clear_metadata(self):
        if not self.busy():self.metadata_event=None;self.render_metadata()

    def choose_file(self):
        filters=tr('Arquivos de áudio e vídeo')+' (*.mp4 *.mkv *.mov *.webm *.avi *.mp3 *.wav *.m4a *.flac *.opus);;'+tr('Todos os arquivos')+' (*)'
        path,_=QFileDialog.getOpenFileName(self,tr('Selecionar arquivo para transcrever'),'',filters)
        if not path:return
        self.local_path=str(Path(path).resolve());self.local_file.setText(Path(path).name);self.local_file.setToolTip(self.local_path)
        self.start('analyze')

    def render_metadata(self):
        if self.metadata_event:
            event=self.metadata_event
            platform=message(event.get('platform',''))
            self.metadata.setText(f"{event['title']}\n{platform} · {message(duration_label(event.get('duration')))}")
        else:self.metadata.setText(tr('Escolha um arquivo de vídeo ou áudio.') if self.source.currentData()=='local' else tr('Título, duração e plataforma aparecerão após a análise.'))
        if hasattr(self,'header_meta'):
            event=self.metadata_event or {}
            parts=[event.get('title') or '',message(duration_label(event.get('duration'))) if event.get('duration') else '']
            self.header_meta.setText(' · '.join(part for part in parts if part))
            self.header_meta.setToolTip(self.header_meta.text())
        if hasattr(self,'refresh_clip'):
            if self.range_enabled.isChecked() and not self.range_end.text().strip() and (self.metadata_event or {}).get('duration'):
                from .advanced_controls import default_range
                default_range(self)  # r6: the duration arrived - propose the interval now
            else:self.refresh_clip()

    def audio_prefix(self):
        return tr('Preparação de áudio: ') if self.source.currentData()=='local' else tr('Extração de áudio: ')

    def showEvent(self,event):
        super().showEvent(event)
        # c049: back on screen with the box open - the conversation behind it is pictured again, laid out as it is now
        from .transcription_chat import page_shown
        QTimer.singleShot(0,lambda:page_shown(self))
    def busy(self):return self.process is not None

    def choose(self):
        path=QFileDialog.getExistingDirectory(self,tr('Destino das transcrições'),self.destination.text())
        if path:self.destination.setText(path)

    def refresh_resume(self):
        parent=data_dir()/'transcription/tasks';self.pending=None
        if parent.exists():
            for path in sorted(parent.glob('*/task.json'),key=lambda p:p.stat().st_mtime,reverse=True):
                try:
                    job=json.loads(path.read_text(encoding='utf-8'))
                    if job.get('action')=='transcribe' and not (path.parent/'done').exists() and task_directory(job['id'])==path.parent:
                        self.pending=job;break
                except (OSError,ValueError,KeyError):continue
        self.resume_button.setEnabled(bool(self.pending) and not self.busy());self.resume_button.setVisible(bool(self.pending))

    def resume(self):
        if not self.pending:return
        job=dict(self.pending);job['device']=self.device.currentData()
        source=job.get('source','url');self.source.setCurrentIndex(self.source.findData(source))
        if source=='local':
            self.local_path=job['file'];self.local_file.setText(Path(job['file']).name);self.local_file.setToolTip(job['file'])
        else:self.url.setText(job['url'])
        self.language.setCurrentIndex(max(0,self.language.findData(job.get('language'))));self.output.setCurrentIndex(self.output.findData(job['output']))
        self.destination.setText(job['destination']);self.start(job=job)

    def start(self,action='transcribe',job=None,external=False):
        if self.busy():return  # repeated clicks never start a second transcription
        from .transcription_hero import leave
        leave(self)  # v1.0.5: the start screen rises out of the way
        clicked=time.monotonic()
        try:
            if sys.platform=='darwin' and ((job and job.get('advanced') and job.get('device')=='mlx') or (job is None and self.device.currentData()=='mlx' and self.advanced_requested())):
                raise ValueError(tr('Os recursos avançados usam o backend CPU nesta versão. Selecione Automático ou CPU (compatibilidade).'))
            if job is None:
                source=self.source.currentData()
                if source=='local':
                    if not self.local_path or not Path(self.local_path).is_file():raise ValueError(tr('Arquivo local não encontrado ou inacessível.'))
                    url=''
                else:url=validate_url(self.url.text())
                destination=str(Path(self.destination.text()).expanduser().resolve())
                if not self.destination.text().strip():raise ValueError(tr('Escolha a pasta de destino.'))
                job=dict(id=uuid.uuid4().hex,action=action,url=url,destination=destination,
                         language=self.language.currentData(),device=self.device.currentData(),output=self.output.currentData(),source=source)
                if self.window.store.get('audio_language'):job['audio_language']=self.window.store.get('audio_language')
                if source=='local':job['file']=self.local_path
                if action=='transcribe' and getattr(self,'terms',None):job['terms']=list(self.terms)   # v1.0.6.1: Nomes e termos
                if action=='transcribe' and self.advanced_requested():
                    from .advanced_runtime import configuration
                    job.update(advanced=True,advanced_options=self.advanced_settings(),advanced_runtime=configuration(require_diarization=self.identify_speakers.isChecked()),data_directory=str(data_dir()))
            elif job.get('advanced') and not external:
                from .advanced_runtime import configuration
                job['advanced_runtime']=configuration(require_diarization=job['advanced_options']['speakers']);job['data_directory']=str(data_dir())
                self.identify_speakers.setChecked(job['advanced_options']['speakers']);self.include_timecodes.setChecked(job['advanced_options']['timecodes'])
                options=job['advanced_options'];self.expected_speakers.setValue(options.get('speakers_expected',0))
                # r6 fix: a resumed job without an interval used to write "0:00:00" / "" into the
                # fields, so turning the option on later showed "Intervalo inválido" at once.
                if options.get('start') or options.get('end') is not None:
                    from .partial_download import timestamp
                    self.range_start.setText(timestamp(options.get('start',0)));self.range_end.setText(timestamp(options['end']))
                    self.range_enabled.setChecked(True)
                else:self.range_enabled.setChecked(False)
            if job.get('action')=='transcribe' and not job.get('advanced'):job['review_audio']=True
            self.current_job=dict(job)  # v1.0.6: for the Histórico record
            self.task_id=job['id'];task=task_directory(self.task_id);task.mkdir(exist_ok=True)
            (task/'cancel').unlink(missing_ok=True)
            jobs=data_dir()/'jobs';jobs.mkdir(exist_ok=True);self.job_path=jobs/('transcription-'+uuid.uuid4().hex+'.json');atomic_json(self.job_path,job)
            if not external:self.window.store.set('transcription_destination',job['destination'])
        except (OSError,ValueError) as exc:self.status.setText(message(str(exc)));return
        self.buffer='';self.result=False;self.cancelled=False;self.paths=[];self.started=time.monotonic();self.eta=None;self.terminal=None
        self.reset_project();self.current_advanced=bool(job.get('advanced'));self.current_action=job.get('action','transcribe')
        self.reset_stage_colors();self.audio.setRange(0,100);self.transcription.setRange(0,100)
        self.preview.clear();self.copy_button.setEnabled(False);self.log.clear();self.audio.setValue(0);self.transcription.setValue(0);self.audio_label.setText(message(self.audio_prefix()+'0%'));self.transcription_label.setText(message('Transcrição: 0%'));self.folder_button.setEnabled(False)
        self.process=QProcess(self);self.process.readyReadStandardOutput.connect(self.read)
        self.process.readyReadStandardError.connect(self.read_error);self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.lock(True);self.status.setText(message('Iniciando…'));self.timer.start()
        if job.get('advanced'):
            runtime=job['advanced_runtime']
            self.process.setWorkingDirectory(runtime['workspace'])
            if sys.platform == 'darwin':
                environment = QProcessEnvironment.systemEnvironment()
                environment.insert('DYLD_FALLBACK_LIBRARY_PATH', runtime['ffmpeg_lib'])
                self.process.setProcessEnvironment(environment)
            self.process.start(runtime['python'],['-m','app.advanced_engine',str(self.job_path)])
        else:
            args=['--transcribe-worker',str(self.job_path)]
            if not getattr(sys,'frozen',False):args.insert(0,str(root()/'main.py'))
            self.process.start(sys.executable,args)
        # r5: local performance log for real transcriptions (not the quick analysis).
        self.perf_meter=None
        if job.get('action')=='transcribe':
            from .perf_log import Meter
            options=job.get('advanced_options') or {}
            self.perf_meter=Meter('transcription',mode='avançado' if job.get('advanced') else 'simples',
                speakers=bool(options.get('speakers')) or None,timecodes=bool(options.get('timecodes')) or None,
                source=job.get('source','url'),language=job.get('language') or 'auto',requested_device=job.get('device'),
                range=bool(options.get('start') or options.get('end') is not None) or None).attach(self.process,self)
        # r6 fix: the processing panel used to appear only on the next relayout (e.g. clicking
        # the Configurações tab): the last relayout ran inside reset_project(), before the
        # process existed, while the page still counted as "pristine". Relayout now, busy.
        self.update_layout_size();self.present_activity()
        shown=self.operation.isVisible() or not self.isVisible()
        self.log.appendPlainText(message(tr('Interface: painel de processamento exibido em {ms} ms.').format(ms=round((time.monotonic()-clicked)*1000)) if shown
                                         else tr('Interface: painel de processamento não ficou visível ao iniciar.')))

    def process_error(self,error):
        if error==QProcess.ProcessError.FailedToStart:
            self.status.setText(message(tr('Não foi possível iniciar o motor: ')+self.process.errorString()));self.finished(-1)

    def lock(self,busy):
        for widget in (self.url,self.language,self.device,self.output,self.destination,self.choose_button,self.analyze_button,self.start_button,self.source,self.local_file,self.choose_file_button):widget.setEnabled(not busy)
        self.cancel_button.setEnabled(busy);self.resume_button.setEnabled(not busy and bool(self.pending))
        self.lock_advanced(busy)

    def tick(self):
        self.timing.setVisible(bool(self.started))
        if self.started:
            title=(tr('Tempo estimado')+': ')
            self.timing.setText(tr('Tempo decorrido: ')+duration_label(time.monotonic()-self.started)+'\n'+title+(duration_label(self.eta) if self.eta is not None and not self.result else '—'))

    def read_error(self):
        if self.process:self.log.appendPlainText(message(bytes(self.process.readAllStandardError()).decode('utf-8','replace')))

    def read(self):
        if not self.process:return
        self.buffer+=bytes(self.process.readAllStandardOutput()).decode('utf-8','replace')
        while '\n' in self.buffer:
            line,self.buffer=self.buffer.split('\n',1)
            try:self.handle_event(json.loads(line))
            except (ValueError,KeyError,TypeError):
                if line.strip():self.log.appendPlainText(message(line))

    LATE=('stage','advanced_progress','audio_progress','transcription_progress','device','metadata')

    def handle_event(self,event):
        if getattr(self,'perf_meter',None):self.perf_meter.observe(event)
        name=event['event']
        # r6: after cancel/error/completion, late worker updates never reactivate the interface.
        if getattr(self,'terminal',None) and name in self.LATE:return
        if name=='metadata':self.metadata_event=event;self.render_metadata()
        elif name=='stage':self.status.setText(message(event['message']));self.show_stage_color(event['message'])
        elif name=='advanced_progress':
            titles={'extraction':'Preparando o áudio…','transcription':'Transcrevendo…','alignment':'Alinhando palavras…',
                'diarization':'Identificando locutores…','association':'Associando falas e locutores…','export':'Finalizando e exportando…'}
            stage=event['stage'];percent=event.get('percent');self.status.setText(tr(titles.get(stage,'Processando…')))
            now=time.monotonic();key=(stage,event.get('substage'));origin=getattr(self,'advanced_observation',None)
            if not origin or origin[0]!=key or percent is None or origin[1] is None or percent<origin[1]:
                origin=(key,percent,now);self.advanced_observation=origin;self.eta=None
            elif percent>=origin[1]+1 and percent<100 and now-origin[2]>=3:
                estimate=(now-origin[2])*(100-percent)/(percent-origin[1])
                self.eta=estimate if self.eta is None else .7*self.eta+.3*estimate
            if percent is not None and percent>=100:self.eta=None
            bar=self.audio if stage=='extraction' else self.transcription
            if bar is self.transcription and self.audio.property('taskState')!='completed':self.finish_stage(self.audio)
            self.progress_stage=bar;self.set_stage_progress(bar,percent)
            if event.get('completed'):colorize(bar,'completed')
            self.ring_value=percent
            if bar is self.transcription:self.stage_labels[1].setText(tr(titles.get(stage,'Processando…')))
        elif name=='device':
            self.processor_label.show()
            if sys.platform=='darwin':
                name=tr('GPU Apple (MLX)') if event['device']=='mlx' else tr('CPU (compatibilidade)')
                self.processor_label.setText(name+' · '+event['compute_type'])
            else:
                self.processor_label.setText(message(('CPU — o processamento poderá ser mais demorado' if event['device']=='cpu' else 'GPU NVIDIA')+' · '+event['compute_type']))
            self.log.appendPlainText(message(f"Processamento: {event['device']} / {event['compute_type']}"))
        elif name=='audio_progress':
            self.progress_stage=self.audio;self.set_stage_progress(self.audio,event.get('percent'))
            if event.get('percent') is not None:
                self.audio_label.setText(message(self.audio_prefix()+f"{event['percent']:.0f}%"))
            else:self.audio_label.setText(message(self.audio_prefix()+human_bytes(event.get('downloaded',0))))
        elif name=='transcription_progress':
            self.finish_stage(self.audio);self.progress_stage=self.transcription
            self.audio.setRange(0,100);self.audio.setValue(100);self.eta=event.get('eta');self.audio_label.setText(message(self.audio_prefix()+'100%'))
            percent=event.get('percent');self.set_stage_progress(self.transcription,percent)
            self.transcription_label.setText(message(f"{tr('Transcrição: ')}{percent:.0f}%") if percent is not None else tr('Transcrição: ')+'—')
        elif name=='analyzed':
            colorize(self.audio,'completed' if self.source.currentData()=='local' and self.audio.value()==100 else 'waiting')
            self.result=True;self.status.setText(message(tr('Arquivo analisado. Escolha as opções e clique em Transcrever.') if self.source.currentData()=='local' else tr('Link analisado. Escolha as opções e clique em Transcrever.')))
        elif name=='complete':
            self.terminal='completed'
            colorize(self.audio,'completed');colorize(self.transcription,'completed')
            self.transcription.setRange(0,100)
            self.stage_labels[1].setText(tr('Transcrição: ').rstrip(': '))
            self.audio.setRange(0,100);self.audio.setValue(100);self.result=True;self.paths=event['paths'];self.status.setText(tr('Transcrição concluída com sucesso.'))
            self.transcription_label.setText(message('Transcrição: 100%'));self.preview.show();self.copy_button.show();self.preview.setPlainText(event['preview']);self.transcription.setValue(100);self.folder_button.setEnabled(True)
            self.log.appendPlainText(message('\n'.join(self.paths)))
            self.record_history(event)
            if event.get('project_path'):
                self.load_project(event['project_path']);self.paths=list(event['paths'])+[event['project_path']]
                if event.get('paths'):
                    self.project['output_directory']=str(Path(event['paths'][0]).parent)
            elif event.get('review_segments'):
                self.load_simple_result(event)
        elif name in ('error','cancelled'):
            self.terminal='failed' if name=='error' else 'cancelled'
            self.color_stage_failure('failed' if name=='error' else 'cancelled')
            text=event['message']
            if name=='error' and 'No module named ' in text:
                self.log.appendPlainText(text)
                text=tr('Não foi possível carregar uma dependência de extração. Consulte os detalhes da operação.')
            self.result=True;self.status.setText(message(text))
            if name=='error' and self.process:
                running=self.process;QTimer.singleShot(8000,lambda:self.force_stop(running))
        elif name=='runtime_dependency':
            self.log.appendPlainText('URL extraction: '+json.dumps({key:event[key] for key in ('python','pid','yt_dlp_version','yt_dlp_module')},ensure_ascii=False))
        elif name=='log':self.log.appendPlainText(message(event['message']))
        if name=='stage' and event['message'].startswith(('Analisando','Carregando Whisper','CPU:')):self.ring_value=None
        elif name=='audio_progress':self.ring_value=event.get('percent')
        elif name=='transcription_progress':self.ring_value=event.get('percent')
        elif name=='complete':self.ring_value=100
        elif name=='analyzed':self.ring_value=0;self.progress_stage=self.transcription
        if name=='error':self.details_button.setChecked(True)
        self.update_progress_values();self.present_activity(celebrate=name=='complete')
        self.companionEvent.emit(self.task_id or '',event)

    def cancel(self):
        if not self.process:return
        self.cancelled=True;self.cancel_button.setEnabled(False);self.status.setText(message('Cancelando e limpando temporários…'))
        # r6: "Cancelando": the active stage stops animating at once and says so; "Cancelado" comes on confirmation.
        self.terminal='cancelling';self.stop_stage_animation();self.stage_cancelling();self.present_activity()
        try:(task_directory(self.task_id)/'cancel').touch()
        except (OSError,ValueError) as exc:self.log.appendPlainText(message(str(exc)))
        process=self.process
        # r3: stop for sure — graceful marker first, then the whole process tree.
        QTimer.singleShot(4000,lambda:self.force_stop(process))

    def force_stop(self,process):
        if self.process is not process or process.state()==QProcess.ProcessState.NotRunning:return
        pid=process.processId()
        if sys.platform=='win32' and pid:
            subprocess.Popen(['taskkill','/PID',str(pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        else:
            try:
                import psutil
                children=psutil.Process(pid).children(recursive=True) if pid else []
                for child in children:
                    try:child.kill()
                    except psutil.Error:pass
            except Exception:pass
            process.kill()
        # If the engine never reports its exit, release the page anyway.
        QTimer.singleShot(3000,lambda:self.process is process and self.finished(-1))

    def record_history(self,event):
        """v1.0.6: the transcription also goes to the Histórico (Transcrições)."""
        job=getattr(self,'current_job',None) or {}
        texts=[p for p in event.get('paths') or [] if str(p).lower().endswith(('.txt','.srt'))]
        if not texts:return
        try:
            identity=self.window.store.record_transcription('transcription:'+str(job.get('id') or self.task_id),event.get('title') or Path(texts[0]).stem,
                                                           texts[0],job.get('url','') if job.get('source')=='url' else '',project=event.get('project_path') or '')
        except Exception:return
        if identity and hasattr(self.window,'mark_history_new'):self.window.mark_history_new()

    def finished(self,code,status=None):
        if not self.process:return
        self.read();self.read_error();process=self.process;self.process=None;self.timer.stop();self.tick()
        try:cleanup_media(self.task_id)
        except (OSError,ValueError) as exc:self.log.appendPlainText(message(tr('Limpeza pendente: ')+str(exc)))
        if self.cancelled:self.status.setText(tr('Transcrição cancelada. Use Retomar para continuar os blocos salvos.'));self.color_stage_failure('cancelled');self.terminal='cancelled'
        elif not self.result:self.status.setText(tr('O motor foi interrompido. Consulte os detalhes ou retome usando CPU.'));self.color_stage_failure('failed');self.terminal='failed'
        self.terminal=self.terminal or 'finished';self.stop_stage_animation();self.present_activity()
        try:   # v1.0.4: confirmation sound (Settings › Sons)
            from . import sounds
            # only a requested transcription sounds; analysing the link (or resuming a preview) is silent
            if getattr(self,'current_action','transcribe')!='analyze':
                if self.terminal=='finished' and self.result and code==0:sounds.play('transcription',self.window.store)
                elif self.terminal=='failed':sounds.play('error',self.window.store)
        except Exception:pass
        meter=getattr(self,'perf_meter',None);self.perf_meter=None
        if meter:meter.finish(self.window.store,'cancelled' if self.cancelled else 'completed' if self.result and code==0 else 'failed')
        self.job_path.unlink(missing_ok=True);process.deleteLater();self.lock(False);self.refresh_resume();self.update_progress_values()
        self.companionFinished.emit(self.task_id or '',code,self.cancelled)
        QTimer.singleShot(0,self.update_layout_size)  # r3: open the review tab when a result is ready
        QTimer.singleShot(200,self.update_layout_size)

    def open_folder(self):
        existing=next((Path(p) for p in self.paths if Path(p).is_file()),None)
        output=self.project.get('output_directory') if self.project else None
        folder=Path(output) if output else existing.parent if existing else None
        if folder and folder.is_dir():QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        else:
            self.status.setText(tr('Os arquivos exportados foram movidos ou excluídos.'))
            self.folder_button.setEnabled(False);self.open_result_button.setEnabled(False)
