from .i18n import tr, message
"""Transcription page and its independent, cancellable QProcess controller."""
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path
from PySide6.QtCore import QProcess,QTimer,QUrl,Qt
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


class TranscriptionPage(QScrollArea):
    def __init__(self,window):
        super().__init__();self.window=window;self.process=None;self.paths=[];self.task_id=None
        self.buffer='';self.result=False;self.cancelled=False;self.started=0;self.elapsed_stage='';self.eta=None;self.local_path=None;self.metadata_event=None
        self.setWidgetResizable(True);self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body=QWidget();body.setObjectName('mainPage');self.setWidget(body)
        box=QVBoxLayout(body);box.setContentsMargins(30,22,30,20);box.setSpacing(12)
        box.addWidget(label(tr('Transcrever'),'pageTitle'))
        subtitle=label(tr('Whisper Turbo local · áudio temporário · TXT e SRT'),'pageSubtitle');subtitle.setWordWrap(True);box.addWidget(subtitle)
        panel=QFrame();panel.setObjectName('panel');form=QVBoxLayout(panel);form.setContentsMargins(18,14,18,14);form.setSpacing(8)
        self.source=SourceSwitch();form.addWidget(self.source,0,Qt.AlignmentFlag.AlignLeft)
        self.input_label=label('','fieldLabel');self.input_label.hide()
        self.url=QLineEdit();self.url.setPlaceholderText(tr('Cole o link de um vídeo individual'));self.url.setMinimumHeight(50);self.url_row=QHBoxLayout();self.url_row.addWidget(self.url,1)
        self.analyze_button=button(tr('Analisar link'),'search',lambda:self.start('analyze'))
        self.local_file=QLineEdit();self.local_file.setReadOnly(True);self.local_file.setPlaceholderText(tr('Nenhum arquivo selecionado'));self.local_file.setMinimumHeight(50);self.url_row.addWidget(self.local_file,1)
        self.choose_file_button=button(tr('Escolher arquivo'),'file',self.choose_file)
        self.url_row.addWidget(self.analyze_button);self.url_row.addWidget(self.choose_file_button);form.addLayout(self.url_row)
        for widget in (self.url,self.local_file):widget.setProperty('compact',True);widget.setFixedHeight(44)
        compact(self.analyze_button,44);compact(self.choose_file_button,44)
        self.metadata=label(tr('Título, duração e plataforma aparecerão após a análise.'),'muted');self.metadata.setProperty('i18n_verbatim',True);self.metadata.setWordWrap(True);form.addWidget(self.metadata)
        self.language=QComboBox();self.language.addItem(tr('Detectar idioma automaticamente'),None);self.language.addItem(tr('Português brasileiro'),'pt')
        self.device=QComboBox()
        for title,value in [(tr('Automático (GPU/CPU)'),'auto'),(tr('GPU NVIDIA (CPU alternativa)'),'cuda'),(tr('CPU'),'cpu')]:self.device.addItem(title,value)
        self.output=QComboBox()
        for title,value in [(tr('TXT e SRT'),'both'),(tr('Somente TXT'),'txt'),(tr('Somente SRT'),'srt')]:self.output.addItem(title,value)
        self.controls_row=QHBoxLayout();self.controls_row.setSpacing(12)
        for title,widget in [(tr('Idioma'),self.language),(tr('Processamento'),self.device),(tr('Exportar como'),self.output)]:
            widget.setProperty('compact',True);widget.setFixedHeight(36);widget.setMinimumWidth(0);widget.setMinimumContentsLength(0)
            widget.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            column=QVBoxLayout();column.setSpacing(5);column.addWidget(label(title,'fieldLabel'));column.addWidget(widget);self.controls_row.addLayout(column)
        self.controls_row.addStretch()
        form.addLayout(self.controls_row)
        form.addWidget(label(tr('Pasta de destino'),'fieldLabel'))
        self.destination=QLineEdit(window.store.get('transcription_destination',str(default_download_dir()/'Transcrições')));self.destination.setMinimumHeight(44);self.destination_row=QHBoxLayout();self.destination_row.addWidget(self.destination,1)
        self.choose_button=button(tr('Escolher pasta'),'folder',self.choose);self.destination_row.addWidget(self.choose_button);form.addLayout(self.destination_row)
        compact(self.choose_button);self.destination.setProperty('compact',True);self.destination.setFixedHeight(36)
        info=label(tr('Modelo Turbo incluído (aproximadamente 1,6 GB). O reconhecimento roda neste computador.\n'
                   'Em falhas de GPU, tentaremos quantização e CPU. O áudio temporário é apagado ao terminar ou cancelar.'),'muted')
        info.setWordWrap(True);form.addWidget(info);box.addWidget(panel)
        self.operation=operation=QFrame();operation.setObjectName('progressCard');progress=QVBoxLayout(operation);progress.setContentsMargins(18,14,18,14);progress.setSpacing(8)
        self.status=label(tr('Pronto para transcrever'),'operationTitle');self.status.setWordWrap(True);progress.addWidget(self.status)
        self.audio_label=label('Extração de áudio: 0%','fieldLabel')
        self.audio_percent=label('0%','fieldLabel');self.audio_percent.setAlignment(Qt.AlignmentFlag.AlignRight)
        audio_heading=QHBoxLayout();audio_heading.addWidget(self.audio_label,1);audio_heading.addWidget(self.audio_percent);progress.addLayout(audio_heading)
        self.transcription_label=label('Transcrição: 0%','fieldLabel')
        self.audio=QProgressBar();self.audio.setFormat('Extração de áudio: %p%');self.audio.setRange(0,100);self.audio.setTextVisible(False);progress.addWidget(self.audio)
        self.transcription_percent=label('0%','fieldLabel');self.transcription_percent.setAlignment(Qt.AlignmentFlag.AlignRight)
        transcript_heading=QHBoxLayout();transcript_heading.addWidget(self.transcription_label,1);transcript_heading.addWidget(self.transcription_percent);progress.addLayout(transcript_heading)
        self.transcription=QProgressBar();self.transcription.setFormat('Transcrição: %p%');self.transcription.setTextVisible(False);progress.addWidget(self.transcription)
        self.reset_stage_colors()
        self.audio.valueChanged.connect(self.update_progress_values);self.transcription.valueChanged.connect(self.update_progress_values)
        self.timing=label('','muted');self.timing.setWordWrap(True)
        self.processor_label=label('','muted');self.processor_label.setWordWrap(True)
        self.timing.hide();self.processor_label.hide()
        timing_row=QHBoxLayout();timing_row.addWidget(self.timing,1);timing_row.addWidget(self.processor_label);progress.addLayout(timing_row)
        self.start_button=button(tr('Transcrever'),'waveform',lambda:self.start('transcribe'),True)
        self.cancel_button=button(tr('Cancelar'),'close',self.cancel);self.cancel_button.setEnabled(False)
        self.resume_button=button(tr('Retomar tarefa'),'repeat',self.resume)
        self.actions_row=QHBoxLayout();self.actions_row.setSpacing(12)
        from PySide6.QtWidgets import QSizePolicy
        for widget in (self.start_button,self.cancel_button,self.resume_button):
            compact(widget,40);widget.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);self.actions_row.addWidget(widget,1)
        progress.addLayout(self.actions_row)
        divider=QFrame();divider.setObjectName('separator');divider.setFixedHeight(1);progress.addWidget(divider)
        self.secondary_row=QHBoxLayout();self.secondary_row.setSpacing(16)
        self.folder_button=compact(button(tr('Abrir pasta'),'folder',self.open_folder),32);self.folder_button.setEnabled(False);self.secondary_row.addWidget(self.folder_button)
        divider=QFrame();divider.setObjectName('separator');divider.setFixedWidth(1);divider.setFixedHeight(32);self.secondary_row.addWidget(divider)
        progress.addLayout(self.secondary_row)
        self.preview=QPlainTextEdit();self.preview.setReadOnly(True);self.preview.setPlaceholderText(tr('O texto transcrito aparecerá aqui.'));self.preview.setMinimumHeight(160);self.preview.hide();progress.addWidget(self.preview)
        self.copy_button=button(tr('Copiar texto'),'file',self.copy_text);self.copy_button.hide();progress.addWidget(self.copy_button)
        from .copy_feedback import CopyFeedback
        self.copy_feedback=CopyFeedback(self.viewport())
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumHeight(140);self.log.hide()
        from .ui import Collapsible
        self.operation_details=Collapsible(tr('Detalhes da operação'))
        self.details_button=self.operation_details.toggle;self.secondary_row.addWidget(self.details_button);self.secondary_row.addStretch()
        self.operation_details.body.addWidget(self.log);self.log.show()
        # Only the content is placed below the actions; its toggle stays alongside Abrir pasta.
        self.details_button.toggled.connect(self.operation_details.setVisible);self.operation_details.hide()
        progress.addWidget(self.operation_details)
        box.addWidget(operation);box.addStretch()
        self.timer=QTimer(self);self.timer.setInterval(500);self.timer.timeout.connect(self.tick)
        self.pending=None;self.refresh_resume()
        self.source.currentIndexChanged.connect(self.change_source)
        for combo in (self.language,self.device,self.output):combo.currentIndexChanged.connect(self.update_layout_size)
        self.change_source()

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

    def reset_stage_colors(self):
        colorize(self.audio,'waiting');colorize(self.transcription,'waiting')
        self.progress_stage=self.audio

    def show_stage_color(self,text):
        # Interpret original worker stage messages before presentation translation.
        # This is UI state only; the worker and its workflow are unchanged.
        if text.startswith('Analisando'):
            self.progress_stage=self.audio;colorize(self.audio,'analyzing')
        elif text.startswith(('Preparando o áudio','Extraindo o áudio')):
            self.progress_stage=self.audio;colorize(self.audio,'processing')
        elif text.startswith(('Carregando Whisper','CPU:','Transcrevendo bloco','Exportando e verificando')):
            colorize(self.audio,'completed')
            self.progress_stage=self.transcription;colorize(self.transcription,'downloading')

    def color_stage_failure(self,state):
        if self.progress_stage.property('taskState')!='completed':colorize(self.progress_stage,state)

    def update_layout_size(self,*args):
        if not hasattr(self,'controls_row'):return
        self.source.update_size()
        widgets=(self.language,self.device,self.output)
        widths=[max(widget.fontMetrics().horizontalAdvance(widget.itemText(i)) for i in range(widget.count()))+88 for widget in widgets]
        available=max(0,self.viewport().width()-104)
        vertical=sum(widths)+24>available
        self.controls_row.setDirection(QBoxLayout.Direction.TopToBottom if vertical else QBoxLayout.Direction.LeftToRight)
        for index,(widget,width) in enumerate(zip(widgets,widths)):
            self.controls_row.setStretch(index,0)
            widget.setFixedWidth(min(width,available) if vertical else width)
        self.controls_row.setStretch(3,0 if vertical else 1)
        for widget in (self.language,self.device,self.output):
            widget.setToolTip(message(widget.currentText()))
            widget.view().setMinimumWidth(max(widget.fontMetrics().horizontalAdvance(widget.itemText(i))+60 for i in range(widget.count())))
        needed=sum(widget.sizeHint().width() for widget in (self.start_button,self.cancel_button,self.resume_button))+24
        self.actions_row.setDirection(QBoxLayout.Direction.TopToBottom if available<needed else QBoxLayout.Direction.LeftToRight)
        # URL/analysis and destination remain full-width rows at notebook sizes.
        narrow=self.viewport().width()<560
        for row in (self.url_row,self.destination_row):row.setDirection(QBoxLayout.Direction.TopToBottom if narrow else QBoxLayout.Direction.LeftToRight)

    def change_source(self):
        local=self.source.currentData()=='local'
        self.url.setVisible(not local);self.analyze_button.setVisible(not local)
        self.local_file.setVisible(local);self.choose_file_button.setVisible(local)
        self.input_label.setText(message(tr('Arquivo local') if local else tr('Link do vídeo')))
        self.metadata_event=None;self.render_metadata();self.update_layout_size()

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

    def audio_prefix(self):
        return tr('Preparação de áudio: ') if self.source.currentData()=='local' else tr('Extração de áudio: ')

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
        self.resume_button.setEnabled(bool(self.pending) and not self.busy())

    def resume(self):
        if not self.pending:return
        job=dict(self.pending);job['device']=self.device.currentData()
        source=job.get('source','url');self.source.setCurrentIndex(self.source.findData(source))
        if source=='local':
            self.local_path=job['file'];self.local_file.setText(Path(job['file']).name);self.local_file.setToolTip(job['file'])
        else:self.url.setText(job['url'])
        self.language.setCurrentIndex(max(0,self.language.findData(job.get('language'))));self.output.setCurrentIndex(self.output.findData(job['output']))
        self.destination.setText(job['destination']);self.start(job=job)

    def start(self,action='transcribe',job=None):
        if self.busy():return
        try:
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
                if source=='local':job['file']=self.local_path
            self.task_id=job['id'];task=task_directory(self.task_id);task.mkdir(exist_ok=True)
            (task/'cancel').unlink(missing_ok=True)
            jobs=data_dir()/'jobs';jobs.mkdir(exist_ok=True);self.job_path=jobs/('transcription-'+uuid.uuid4().hex+'.json');atomic_json(self.job_path,job)
            self.window.store.set('transcription_destination',job['destination'])
        except (OSError,ValueError) as exc:self.status.setText(message(str(exc)));return
        self.buffer='';self.result=False;self.cancelled=False;self.paths=[];self.started=time.monotonic();self.eta=None
        self.reset_stage_colors();self.audio.setRange(0,100);self.transcription.setRange(0,100)
        self.preview.clear();self.preview.hide();self.copy_button.hide();self.log.clear();self.audio.setValue(0);self.transcription.setValue(0);self.audio_label.setText(message(self.audio_prefix()+'0%'));self.transcription_label.setText(message('Transcrição: 0%'));self.folder_button.setEnabled(False)
        self.process=QProcess(self);self.process.readyReadStandardOutput.connect(self.read)
        self.process.readyReadStandardError.connect(self.read_error);self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.lock(True);self.status.setText(message('Iniciando…'));self.timer.start()
        args=['--transcribe-worker',str(self.job_path)]
        if not getattr(sys,'frozen',False):args.insert(0,str(root()/'main.py'))
        self.process.start(sys.executable,args)

    def process_error(self,error):
        if error==QProcess.ProcessError.FailedToStart:
            self.status.setText(message(tr('Não foi possível iniciar o motor: ')+self.process.errorString()));self.finished(-1)

    def lock(self,busy):
        for widget in (self.url,self.language,self.device,self.output,self.destination,self.choose_button,self.analyze_button,self.start_button,self.source,self.local_file,self.choose_file_button):widget.setEnabled(not busy)
        self.cancel_button.setEnabled(busy);self.resume_button.setEnabled(not busy and bool(self.pending))

    def tick(self):
        self.timing.setVisible(bool(self.started))
        if self.started:self.timing.setText(message(f"{tr('Tempo decorrido: ')}{duration_label(time.monotonic() - self.started)}"+(f"{tr(' · Restante estimado: ')}{duration_label(self.eta)}" if self.eta else '')))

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

    def handle_event(self,event):
        name=event['event']
        if name=='metadata':self.metadata_event=event;self.render_metadata()
        elif name=='stage':self.status.setText(message(event['message']));self.show_stage_color(event['message'])
        elif name=='device':
            colorize(self.audio,'completed');self.progress_stage=self.transcription;colorize(self.transcription,'downloading')
            self.processor_label.show()
            self.processor_label.setText(message(('CPU — o processamento poderá ser mais demorado' if event['device']=='cpu' else 'GPU NVIDIA')+' · '+event['compute_type']))
            self.log.appendPlainText(message(f"Processamento: {event['device']} / {event['compute_type']}"))
        elif name=='audio_progress':
            self.progress_stage=self.audio;colorize(self.audio,'processing')
            self.audio.setRange(0,100 if event.get('percent') is not None else 0)
            if event.get('percent') is not None:
                self.audio.setValue(round(event['percent']));self.audio_label.setText(message(self.audio_prefix()+f"{event['percent']:.0f}%"))
            else:self.audio_label.setText(message(self.audio_prefix()+human_bytes(event.get('downloaded',0))))
        elif name=='transcription_progress':
            colorize(self.audio,'completed');self.progress_stage=self.transcription;colorize(self.transcription,'downloading')
            self.audio.setRange(0,100);self.audio.setValue(100);self.eta=event.get('eta');self.audio_label.setText(message(self.audio_prefix()+'100%'))
            percent=event.get('percent');self.transcription.setRange(0,100 if percent is not None else 0)
            if percent is not None:self.transcription.setValue(round(percent))
            self.transcription_label.setText(message(f"{tr('Transcrição: ')}{percent:.0f}%") if percent is not None else tr('Transcrição: ')+'—')
        elif name=='analyzed':
            colorize(self.audio,'completed' if self.source.currentData()=='local' and self.audio.value()==100 else 'waiting')
            self.result=True;self.status.setText(message(tr('Arquivo analisado. Escolha as opções e clique em Transcrever.') if self.source.currentData()=='local' else tr('Link analisado. Escolha as opções e clique em Transcrever.')))
        elif name=='complete':
            colorize(self.audio,'completed');colorize(self.transcription,'completed')
            self.result=True;self.paths=event['paths'];self.status.setText(tr('Transcrição concluída com sucesso.'))
            self.transcription_label.setText(message('Transcrição: 100%'));self.preview.show();self.copy_button.show();self.preview.setPlainText(event['preview']);self.transcription.setValue(100);self.folder_button.setEnabled(True)
            self.log.appendPlainText(message('\n'.join(self.paths)))
        elif name in ('error','cancelled'):
            self.color_stage_failure('failed' if name=='error' else 'cancelled')
            self.result=True;self.status.setText(message(event['message']))
        elif name=='log':self.log.appendPlainText(message(event['message']))
        self.update_progress_values()

    def cancel(self):
        if not self.process:return
        self.cancelled=True;self.cancel_button.setEnabled(False);self.status.setText(message('Cancelando e limpando temporários…'))
        (task_directory(self.task_id)/'cancel').touch()
        process=self.process
        QTimer.singleShot(6000,lambda:self.force_stop(process))

    def force_stop(self,process):
        if self.process is not process or process.state()==QProcess.ProcessState.NotRunning:return
        pid=process.processId()
        if sys.platform=='win32' and pid:
            subprocess.Popen(['taskkill','/PID',str(pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        else:process.kill()

    def finished(self,code,status=None):
        if not self.process:return
        self.read();self.read_error();process=self.process;self.process=None;self.timer.stop();self.tick();self.audio.setRange(0,100)
        try:cleanup_media(self.task_id)
        except (OSError,ValueError) as exc:self.log.appendPlainText(message(tr('Limpeza pendente: ')+str(exc)))
        if self.cancelled:self.status.setText(tr('Transcrição cancelada. Use Retomar para continuar os blocos salvos.'));self.color_stage_failure('cancelled')
        elif not self.result:self.status.setText(tr('O motor foi interrompido. Consulte os detalhes ou retome usando CPU.'));self.color_stage_failure('failed')
        self.job_path.unlink(missing_ok=True);process.deleteLater();self.lock(False);self.refresh_resume()

    def open_folder(self):
        existing=next((Path(p) for p in self.paths if Path(p).is_file()),None)
        if existing:QDesktopServices.openUrl(QUrl.fromLocalFile(str(existing.parent)))
        else:self.status.setText(tr('Os arquivos exportados foram movidos ou excluídos.'));self.folder_button.setEnabled(False)
