"""Responsive presentation only; all operations remain in TranscriptionPage."""
from PySide6.QtCore import Qt,QRectF,QTimer
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QGridLayout,
    QBoxLayout,QLineEdit,QPlainTextEdit,QProgressBar,QSizePolicy,QStyle,QStylePainter,QStyleOptionComboBox)
from .interface import label,button,compact
from .selectors import ComboBox
from .segmented import SourceSwitch
from .paths import default_download_dir
from .i18n import tr,message
from .status_palette import COLORS


class ContentCombo(ComboBox):
    def __init__(self,display):super().__init__();self.display=display
    def paintEvent(self,event):
        option=QStyleOptionComboBox();self.initStyleOption(option)
        text=tr(self.display[self.currentData()]) if self.currentData() in self.display else self.currentText()
        rect=self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox,option,QStyle.SubControl.SC_ComboBoxEditField,self)
        option.currentText=self.fontMetrics().elidedText(text,Qt.TextElideMode.ElideRight,max(20,rect.width()-4))
        painter=QStylePainter(self);painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox,option);painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel,option)


class ProgressRing(QWidget):
    """Real percent clockwise from noon; unknown progress has no numeric label."""
    def __init__(self,parent=None):
        super().__init__(parent);self.value=0;self.state='waiting';self.angle=0
        self.setFixedSize(100,100)
        self.animation=QTimer(self);self.animation.setInterval(60)
        self.animation.timeout.connect(self.rotate)
        self.setAccessibleName(tr('Transcrição: '))
    def rotate(self):self.angle=(self.angle+12)%360;self.update()
    def present(self,value,state):
        self.value=None if value is None else max(0,min(100,float(value)))
        self.state=state
        if value is None and self.isVisible() and state not in ('failed','cancelled'):self.animation.start()
        else:self.animation.stop()
        self.setAccessibleDescription(('—' if value is None else f'{self.value:.0f}%')+' · '+state)
        self.update()
    def hideEvent(self,event):self.animation.stop();super().hideEvent(event)
    def showEvent(self,event):
        if self.value is None and self.state not in ('failed','cancelled'):self.animation.start()
        super().showEvent(event)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side=min(self.width(),self.height())-18
        rect=QRectF((self.width()-side)/2,(self.height()-side)/2,side,side)
        pen=QPen(QColor('#283c49'),8);pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen);painter.drawEllipse(rect)
        pen.setColor(QColor(COLORS[self.state] if self.state in ('completed','failed','cancelled','analyzing') else COLORS['processing']))
        painter.setPen(pen)
        if self.value is None:painter.drawArc(rect,int((90-self.angle)*16),-65*16)
        elif self.value>=100:painter.drawEllipse(rect)
        elif self.value>0:painter.drawArc(rect,90*16,-round(self.value*3.6*16))
        painter.setPen(QColor('#eef5fa'));font=self.font();font.setBold(True);font.setPixelSize(20);painter.setFont(font)
        painter.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,'—' if self.value is None else f'{self.value:.0f}%')


def frame(name='panel'):
    widget=QFrame();widget.setObjectName(name);widget.setMinimumWidth(0)
    widget.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
    box=QVBoxLayout(widget);box.setContentsMargins(16,16,16,16);box.setSpacing(12)
    return widget,box


def build(page,window):
    p=page
    body=QWidget();body.setObjectName('mainPage');p.setWidget(body)
    p.page_box=box=QVBoxLayout(body);box.setContentsMargins(24,22,24,20);box.setSpacing(14)
    p.columns=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.columns.setSpacing(16);box.addLayout(p.columns,1)
    p.input_panel,form=frame();p.columns.addWidget(p.input_panel,5)
    form.setSpacing(8);form.setContentsMargins(14,12,14,12)
    form.addWidget(label(tr('Transcrever'),'pageTitle'))
    subtitle=label(tr('Converta vídeos em texto com IA de forma rápida e precisa.'),'pageSubtitle');subtitle.setWordWrap(True);form.addWidget(subtitle)
    form.addWidget(label(tr('1. Selecione a fonte'),'title'))
    p.source=SourceSwitch();form.addWidget(p.source,0,Qt.AlignmentFlag.AlignLeft)
    p.input_label=label('','fieldLabel');p.input_label.hide()
    p.url=QLineEdit();p.url.setPlaceholderText(tr('Cole o link de um vídeo individual'))
    p.local_file=QLineEdit();p.local_file.setReadOnly(True);p.local_file.setPlaceholderText(tr('Nenhum arquivo selecionado'))
    p.analyze_button=button(tr('Analisar link'),'search',lambda:p.start('analyze'))
    p.choose_file_button=button(tr('Escolher arquivo'),'file',p.choose_file)
    p.url_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.url_row.setSpacing(8)
    for field in (p.url,p.local_file):
        field.setMinimumWidth(0);field.setProperty('compact',True);field.setFixedHeight(42);p.url_row.addWidget(field,1)
    for control in (p.analyze_button,p.choose_file_button):p.url_row.addWidget(compact(control,42))
    form.addLayout(p.url_row)
    p.metadata=label(tr('Título, duração e plataforma aparecerão após a análise.'),'muted')
    p.metadata.setProperty('i18n_verbatim',True);p.metadata.setWordWrap(True);p.metadata.setMinimumWidth(0);form.addWidget(p.metadata)
    p.metadata.setStyleSheet('padding:10px;border:1px solid #304b5b;border-radius:8px;background:#10202b;')
    form.addSpacing(6);form.addWidget(label(tr('2. Configurações da transcrição'),'title'))
    p.language=ContentCombo({None:'Automático','pt':'Português (Brasil)'});p.language.addItem(tr('Detectar idioma automaticamente'),None);p.language.addItem(tr('Português brasileiro'),'pt')
    p.device=ContentCombo({'auto':'Auto (GPU/CPU)','cuda':'GPU NVIDIA','cpu':'CPU'})
    for title,value in ((tr('Automático (GPU/CPU)'),'auto'),(tr('GPU NVIDIA (CPU alternativa)'),'cuda'),(tr('CPU'),'cpu')):p.device.addItem(title,value)
    p.output=ComboBox()
    for title,value in ((tr('TXT e SRT'),'both'),(tr('Somente TXT'),'txt'),(tr('Somente SRT'),'srt')):p.output.addItem(title,value)
    p.controls_grid=QGridLayout();p.controls_grid.setHorizontalSpacing(14);p.controls_grid.setVerticalSpacing(14)
    p.controls_grid.setColumnStretch(0,1);p.controls_grid.setColumnStretch(1,1)
    p.fields=[]
    for title,control in ((tr('Idioma'),p.language),(tr('Processamento'),p.device),(tr('Exportar como'),p.output)):
        widget=QWidget();column=QVBoxLayout(widget);column.setContentsMargins(0,0,0,0);column.setSpacing(6)
        heading=label(title,'fieldLabel');heading.setWordWrap(True);column.addWidget(heading);column.addWidget(control)
        control.setProperty('compact',True);control.setFixedHeight(40);control.setMinimumWidth(0)
        control.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);p.fields.append(widget)
    destination_block=QWidget();dest=QVBoxLayout(destination_block);dest.setContentsMargins(0,0,0,0);dest.setSpacing(6)
    heading=label(tr('Pasta de destino'),'fieldLabel');heading.setWordWrap(True);dest.addWidget(heading)
    p.destination=QLineEdit(window.store.get('transcription_destination',str(default_download_dir()/'Transcrições')))
    p.destination.setMinimumWidth(0);p.destination.setProperty('compact',True);p.destination.setFixedHeight(40)
    p.choose_button=compact(button(tr('Escolher pasta'),'folder',p.choose),40)
    p.choose_button.setAccessibleName(tr('Escolher pasta'));p.choose_button.setToolTip(tr('Escolher pasta'))
    p.destination_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.destination_row.setSpacing(6);p.destination_row.addWidget(p.destination,1);p.destination_row.addWidget(p.choose_button);dest.addLayout(p.destination_row)
    p.destination.textChanged.connect(p.destination.setToolTip)
    p.destination.setToolTip(p.destination.text());p.fields.append(destination_block)
    for i,widget in enumerate(p.fields):p.controls_grid.addWidget(widget,i//2,i%2)
    form.addLayout(p.controls_grid)
    from .advanced_controls import build_options
    build_options(p,form)
    form.addStretch(1)
    p.start_button=compact(button(tr('Transcrever'),'waveform',lambda:p.start('transcribe'),True),48);form.addWidget(p.start_button)
    p.start_button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    p.cancel_button=compact(button(tr('Cancelar'),'close',p.cancel),40);p.cancel_button.setEnabled(False)
    p.cancel_button.setObjectName('transcriptionCancel')
    p.cancel_button.setStyleSheet('QPushButton#transcriptionCancel{color:#ED707A;border:1px solid #ED707A;background:#30242c;} QPushButton#transcriptionCancel:hover{background:#482a34;} QPushButton#transcriptionCancel:pressed{background:#59303b;} QPushButton#transcriptionCancel:disabled{color:#667382;border-color:#364451;background:#16232e;}')
    from .visuals import icon
    p.cancel_button.setIcon(icon('close','#ED707A'))
    p.folder_button=compact(button(tr('Abrir pasta'),'folder',p.open_folder),40);p.folder_button.setEnabled(False)
    for control in (p.cancel_button,p.folder_button):control.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    p.actions_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.actions_row.setSpacing(10)
    p.actions_row.addWidget(p.cancel_button,1);p.actions_row.addWidget(p.folder_button,1);form.addLayout(p.actions_row)
    p.resume_button=compact(button(tr('Retomar tarefa'),'repeat',p.resume),36);form.addWidget(p.resume_button)
    p.result_panel=QWidget();p.result_panel.setMinimumWidth(0);p.columns.addWidget(p.result_panel,7)
    result=QVBoxLayout(p.result_panel);result.setContentsMargins(0,0,0,0);result.setSpacing(14)
    p.operation,progress=frame('progressCard');result.addWidget(p.operation)
    p.progress_row=QHBoxLayout();p.progress_row.setSpacing(12);progress.addLayout(p.progress_row)
    p.ring=ProgressRing();p.ring_value=0;p.progress_row.addWidget(p.ring,0,Qt.AlignmentFlag.AlignVCenter)
    p.progress_contents=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.progress_contents.setSpacing(14);p.progress_row.addLayout(p.progress_contents,1)
    status_box=QVBoxLayout();p.progress_contents.addLayout(status_box,4)
    p.status=label(tr('Pronto para transcrever'),'operationTitle');p.status.setWordWrap(True);p.status.setMinimumWidth(0);p.status.setStyleSheet('font-size:17px;font-weight:600;');status_box.addWidget(p.status)
    content=QVBoxLayout();content.setSpacing(5);p.progress_contents.addLayout(content,6)
    p.audio_label=label('Extração de áudio: 0%','fieldLabel');p.audio_label.hide()
    p.transcription_label=label('Transcrição: 0%','fieldLabel');p.transcription_label.hide()
    p.audio=QProgressBar();p.transcription=QProgressBar();p.audio_percent=label('0%','muted');p.transcription_percent=label('0%','muted')
    p.stage_labels=[];p.stage_states=[]
    for title,bar,percent in ((tr('Extração de áudio: '),p.audio,p.audio_percent),(tr('Transcrição: '),p.transcription,p.transcription_percent)):
        row=QHBoxLayout();heading=label(title.rstrip(': '),'fieldLabel');heading.setWordWrap(True);row.addWidget(heading,1);row.addWidget(percent);content.addLayout(row)
        bar.setRange(0,100);bar.setValue(0);bar.setTextVisible(False);bar.setFixedHeight(10);content.addWidget(bar)
        state=label(tr('Aguardando'),'muted');content.addWidget(state);p.stage_labels.append(heading);p.stage_states.append(state)
    p.timing=label('','muted');p.timing.setWordWrap(True);p.timing.hide();status_box.addWidget(p.timing)
    p.processor_label=label('','muted');p.processor_label.setWordWrap(True);p.processor_label.hide()
    p.results_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.results_row.setSpacing(14);result.addLayout(p.results_row,1)
    p.text_card,text=frame();p.results_row.addWidget(p.text_card,7)
    head=QHBoxLayout();p.text_title=label(tr('Texto transcrito'),'title');head.addWidget(p.text_title,1)
    p.copy_button=compact(button(tr('Copiar texto'),'file',p.copy_text),32);p.copy_button.setEnabled(False);head.addWidget(p.copy_button);text.addLayout(head)
    p.search_text=QLineEdit();p.search_text.setMinimumWidth(0);p.search_text.setPlaceholderText(tr('Buscar no texto…'));p.search_text.setFixedHeight(34);p.search_text.returnPressed.connect(p.find_in_text);text.addWidget(p.search_text)
    p.search_text.setStyleSheet('QLineEdit{padding:5px 8px;font-size:13px;}')
    p.preview=QPlainTextEdit();p.preview.setReadOnly(True);p.preview.setPlaceholderText(tr('O texto transcrito aparecerá aqui.'));p.preview.setMinimumHeight(220)
    p.preview.setStyleSheet('QPlainTextEdit{padding:12px;font-size:14px;}');text.addWidget(p.preview,1)
    p.preview.textChanged.connect(lambda:p.copy_button.setEnabled(bool(p.preview.toPlainText())))
    from .advanced_controls import build_result
    build_result(p,text)
    p.review_panel,review=frame();p.results_row.addWidget(p.review_panel,4)
    from .transcription_review import build_review
    build_review(p,review);review.addStretch(1)
    from .copy_feedback import CopyFeedback
    p.copy_feedback=CopyFeedback(p.viewport())
    from .ui import Collapsible
    p.operation_details=Collapsible(tr('Detalhes da operação'));p.details_button=p.operation_details.toggle
    p.details_button.setParent(p.review_panel);p.secondary_row=QHBoxLayout();p.secondary_row.addStretch(1);p.secondary_row.addWidget(p.details_button);review.addLayout(p.secondary_row)
    p.operation_details.body.addWidget(p.processor_label)
    info=label(tr('Whisper Turbo local. A mídia de revisão fica neste computador para reabrir e ouvir trechos.'),'muted');info.setWordWrap(True);p.operation_details.body.addWidget(info)
    p.log=QPlainTextEdit();p.log.setReadOnly(True);p.log.setMinimumHeight(90);p.log.setMaximumHeight(150);p.operation_details.body.addWidget(p.log)
    p.details_button.toggled.connect(p.operation_details.setVisible);p.operation_details.hide();review.addWidget(p.operation_details)
    p.reset_stage_colors();p.audio.valueChanged.connect(p.update_progress_values);p.transcription.valueChanged.connect(p.update_progress_values)


def resize(page):
    p=page
    if not hasattr(p,'columns'):return
    if hasattr(p,'expected_speakers'):p.expected_speakers.setSpecialValueText(tr('Automático'))
    if hasattr(p,'participant_name'):
        name=p.speaker_select.currentText();p.participant_name.setVisible(bool(name) and p.speaker_select.fontMetrics().horizontalAdvance(name)>max(20,p.speaker_select.width()-38))
    available=p.viewport().width();wide=available>=820;three=available>=1080
    p.layout_mode='three' if three else 'two' if wide else 'stack'
    p.columns.setDirection(QBoxLayout.Direction.LeftToRight if wide else QBoxLayout.Direction.TopToBottom)
    p.columns.setStretch(0,3 if three else 4 if wide else 0);p.columns.setStretch(1,9 if three else 7 if wide else 1)
    p.results_row.setDirection(QBoxLayout.Direction.LeftToRight if three else QBoxLayout.Direction.TopToBottom)
    p.results_row.setStretch(0,7 if three else 1);p.results_row.setStretch(1,4 if three else 0)
    p.progress_contents.setDirection(QBoxLayout.Direction.LeftToRight if p.result_panel.width()>=700 else QBoxLayout.Direction.TopToBottom)
    width=p.input_panel.width();single=width<285
    if getattr(p,'single_fields',None)!=single:
        p.single_fields=single
        for widget in p.fields:p.controls_grid.removeWidget(widget)
        for i,widget in enumerate(p.fields):p.controls_grid.addWidget(widget,i if single else i//2,0 if single else i%2)
    p.source.update_size()
    p.url_row.setDirection(QBoxLayout.Direction.TopToBottom if width<285 else QBoxLayout.Direction.LeftToRight)
    p.analyze_button.setText(tr('Analisar') if width<350 else tr('Analisar link'))
    p.choose_file_button.setText('' if width<350 else tr('Escolher arquivo'));p.choose_file_button.setToolTip(tr('Escolher arquivo'));p.choose_file_button.setAccessibleName(tr('Escolher arquivo'))
    p.actions_row.setDirection(QBoxLayout.Direction.TopToBottom if width<285 else QBoxLayout.Direction.LeftToRight)
    p.choose_button.setText(tr('Escolher pasta') if not wide and width>=500 else '')
    p.ring.setFixedSize(76,76)
    p.preview.setMinimumHeight(500 if three else 350)
    p.result_panel.setMinimumHeight(0 if wide else 600)
    for combo in (p.language,p.device,p.output):
        combo.setStyleSheet('QComboBox{padding:4px 22px 4px 7px;font-size:12px;}')
        combo.setToolTip(message(combo.currentText()))
        combo.view().setMinimumWidth(max(combo.fontMetrics().horizontalAdvance(combo.itemText(i))+60 for i in range(combo.count())))
