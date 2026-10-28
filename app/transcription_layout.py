"""Responsive presentation only; all operations remain in TranscriptionPage."""
from PySide6.QtCore import Qt,QRectF,QTimer
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QGridLayout,
    QBoxLayout,QLineEdit,QPlainTextEdit,QProgressBar,QScrollArea,QLabel,QTabWidget,QSizePolicy,QStyle,QStylePainter,QStyleOptionComboBox,QSplitter,QLayout)
from .interface import label,button,compact
from .selectors import ComboBox
from .segmented import SourceSwitch
from .paths import default_download_dir
from .i18n import tr,message
from .status_palette import COLORS
import sys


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
        painter.setPen(QColor('#eef5fa'));font=self.font();font.setBold(True);font.setPixelSize(20 if self.width()>=76 else 14);painter.setFont(font)
        text='—' if self.value is None else f'{self.value:.0f}%'
        bounds=painter.fontMetrics().tightBoundingRect(text)
        from PySide6.QtCore import QPointF
        painter.drawText(QRectF(self.rect()).center()-QPointF(bounds.center()),text)


def frame(name='panel'):
    widget=QFrame();widget.setObjectName(name);widget.setMinimumWidth(0)
    widget.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
    box=QVBoxLayout(widget);box.setContentsMargins(16,16,16,16);box.setSpacing(12)
    return widget,box


def scroller(widget):
    area=QScrollArea();area.setWidgetResizable(True);area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setMinimumSize(0,0);area.setWidget(widget);area.setStyleSheet('QScrollArea{background:transparent;border:0;}')
    return area


def build(page,window):
    p=page
    body=QWidget();body.setObjectName('mainPage');p.setWidget(body)
    p.page_box=box=QVBoxLayout(body);box.setContentsMargins(14,12,14,12);box.setSpacing(10)
    p.columns=QSplitter(Qt.Orientation.Horizontal);p.columns.setHandleWidth(10);p.columns.setChildrenCollapsible(False);box.addWidget(p.columns,1)
    p.input_panel,form=frame('inputStack');p.input_scroller=scroller(p.input_panel);p.columns.addWidget(p.input_scroller)
    form.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
    p.input_panel.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
    form.setSpacing(10);form.setContentsMargins(0,0,0,0);form.setAlignment(Qt.AlignmentFlag.AlignTop)
    p.heading=QWidget();heading_box=QVBoxLayout(p.heading);heading_box.setContentsMargins(0,0,0,0);heading_box.setSpacing(10);box.insertWidget(0,p.heading,0,Qt.AlignmentFlag.AlignLeft)
    p.page_title=label(tr('Transcrever'),'pageTitle');p.page_title.setStyleSheet('font-size:27px;font-weight:650;');heading_box.addWidget(p.page_title)
    p.subtitle=label(tr('Converta vídeos em texto com IA de forma rápida e precisa.'),'pageSubtitle');p.subtitle.setWordWrap(True);p.subtitle.setStyleSheet('font-size:12px;');heading_box.addWidget(p.subtitle)
    p.source_card,source_form=frame();form.addWidget(p.source_card)
    source_form.setContentsMargins(12,10,12,10);source_form.setSpacing(8)
    p.input_stack=form;form=source_form
    form.addWidget(label(tr('1. Selecione a fonte'),'title'))
    p.source=SourceSwitch();form.addWidget(p.source,0,Qt.AlignmentFlag.AlignLeft)
    for control in p.source.buttons:control.setStyleSheet('QPushButton#sourceSegment{font-size:12px;padding:3px 4px;}')
    p.input_label=label('','fieldLabel');p.input_label.hide()
    p.url=QLineEdit();p.url.setPlaceholderText(tr('Cole o link de um vídeo individual'))
    p.local_file=QLineEdit();p.local_file.setReadOnly(True);p.local_file.setPlaceholderText(tr('Nenhum arquivo selecionado'))
    p.analyze_button=button(tr('Analisar link'),'search',lambda:p.start('analyze'))
    p.choose_file_button=button(tr('Escolher arquivo'),'file',p.choose_file)
    p.url_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.url_row.setSpacing(8)
    for field in (p.url,p.local_file):
        field.setMinimumWidth(0);field.setProperty('compact',True);field.setFixedHeight(34);p.url_row.addWidget(field,1)
    for control in (p.analyze_button,p.choose_file_button):p.url_row.addWidget(compact(control,34))
    form.addLayout(p.url_row)
    p.metadata=label(tr('Título, duração e plataforma aparecerão após a análise.'),'muted')
    p.metadata.setProperty('i18n_verbatim',True);p.metadata.setWordWrap(True);p.metadata.setMinimumWidth(0);form.addWidget(p.metadata)
    p.metadata.setStyleSheet('font-size:12px;padding:6px;border:1px solid #304b5b;border-radius:6px;background:#10202b;')
    p.settings_card,form=frame();p.input_stack.addWidget(p.settings_card)
    form.setContentsMargins(12,10,12,10);form.setSpacing(8)
    form.addWidget(label(tr('2. Configurações da transcrição'),'title'))
    p.language=ContentCombo({None:'Automático','pt':'Português (Brasil)'});p.language.addItem(tr('Detectar idioma automaticamente'),None);p.language.addItem(tr('Português brasileiro'),'pt')
    if sys.platform=='darwin':
        labels={'auto':'Automático (Apple Silicon)','mlx':'GPU Apple (MLX)','cpu':'CPU (compatibilidade)'}
        p.device=ContentCombo(labels)
        for value,title in labels.items():p.device.addItem(tr(title),value)
    else:
        p.device=ContentCombo({'auto':'Auto (GPU/CPU)','cuda':'GPU NVIDIA','cpu':'CPU'})
        for title,value in ((tr('Automático (GPU/CPU)'),'auto'),(tr('GPU NVIDIA (CPU alternativa)'),'cuda'),(tr('CPU'),'cpu')):p.device.addItem(title,value)
    p.output=ComboBox()
    for title,value in ((tr('TXT e SRT'),'both'),(tr('Somente TXT'),'txt'),(tr('Somente SRT'),'srt')):p.output.addItem(title,value)
    p.controls_grid=QGridLayout();p.controls_grid.setHorizontalSpacing(8);p.controls_grid.setVerticalSpacing(8)
    p.controls_grid.setColumnStretch(0,1);p.controls_grid.setColumnStretch(1,1)
    p.fields=[]
    for title,control in ((tr('Idioma'),p.language),(tr('Processamento'),p.device),(tr('Exportar como'),p.output)):
        widget=QWidget();column=QVBoxLayout(widget);column.setContentsMargins(0,0,0,0);column.setSpacing(3)
        heading=label(title,'fieldLabel');heading.setWordWrap(True);column.addWidget(heading);column.addWidget(control)
        control.setProperty('compact',True);control.setFixedHeight(34);control.setMinimumWidth(0)
        control.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);p.fields.append(widget)
    destination_block=QWidget();dest=QVBoxLayout(destination_block);dest.setContentsMargins(0,0,0,0);dest.setSpacing(6)
    heading=label(tr('Pasta de destino'),'fieldLabel');heading.setWordWrap(True);dest.addWidget(heading)
    p.destination=QLineEdit(window.store.get('transcription_destination',str(default_download_dir()/'Transcrições')))
    p.destination.setMinimumWidth(0);p.destination.setProperty('compact',True);p.destination.setFixedHeight(34)
    p.choose_button=compact(button(tr('Escolher pasta'),'folder',p.choose),34)
    p.choose_button.setAccessibleName(tr('Escolher pasta'));p.choose_button.setToolTip(tr('Escolher pasta'))
    p.destination_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.destination_row.setSpacing(6);p.destination_row.addWidget(p.destination,1);p.destination_row.addWidget(p.choose_button);dest.addLayout(p.destination_row)
    p.destination.textChanged.connect(p.destination.setToolTip)
    p.destination.setToolTip(p.destination.text());p.fields.append(destination_block)
    if sys.platform=='darwin':
        p.destination_path=label(p.destination.text(),'muted')
        p.destination_path.setProperty('i18n_verbatim',True)
        p.destination_path.setTextFormat(Qt.TextFormat.PlainText)
        p.destination_path.setWordWrap(True);p.destination_path.setMinimumWidth(0)
        p.destination_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        dest.addWidget(p.destination_path)
        p.destination.textChanged.connect(p.destination_path.setText)
        p.destination.textChanged.connect(lambda text:p.destination.setCursorPosition(len(text)))
    for i,widget in enumerate(p.fields):p.controls_grid.addWidget(widget,i//2,i%2)
    form.addLayout(p.controls_grid)
    from .advanced_controls import build_options
    build_options(p,form)
    p.action_card,form=frame();p.input_stack.addWidget(p.action_card)
    form.setContentsMargins(12,10,12,10);form.setSpacing(6)
    p.start_button=compact(button(tr('Transcrever'),'waveform',lambda:p.start('transcribe'),True),40);form.addWidget(p.start_button)
    p.start_button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    p.cancel_button=compact(button(tr('Cancelar'),'close',p.cancel),34);p.cancel_button.setEnabled(False)
    p.cancel_button.setObjectName('transcriptionCancel')
    p.cancel_button.setStyleSheet('QPushButton#transcriptionCancel{color:#ED707A;border:1px solid #ED707A;background:#30242c;} QPushButton#transcriptionCancel:hover{background:#482a34;} QPushButton#transcriptionCancel:pressed{background:#59303b;} QPushButton#transcriptionCancel:disabled{color:#667382;border-color:#364451;background:#16232e;}')
    from .visuals import icon
    p.cancel_button.setIcon(icon('close','#ED707A'))
    p.folder_button=compact(button(tr('Abrir pasta'),'folder',p.open_folder),34);p.folder_button.setEnabled(False)
    for control in (p.cancel_button,p.folder_button):control.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    p.actions_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.actions_row.setSpacing(10)
    p.actions_row.addWidget(p.cancel_button,1);p.actions_row.addWidget(p.folder_button,1);form.addLayout(p.actions_row)
    p.resume_button=compact(button(tr('Retomar tarefa'),'undo',p.resume),34);form.addWidget(p.resume_button)
    p.resume_button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    p.result_panel=QWidget();p.result_panel.setMinimumWidth(0);p.columns.addWidget(p.result_panel)
    p.result_layout=result=QVBoxLayout(p.result_panel);result.setContentsMargins(0,0,0,0);result.setSpacing(8)
    p.operation,progress=frame('progressCard');result.addWidget(p.operation)
    p.operation.setStyleSheet('QProgressBar{min-height:6px;max-height:6px;border-radius:3px;} QProgressBar::chunk{border-radius:3px;}')
    progress.setContentsMargins(10,8,10,8);progress.setSpacing(4)
    p.progress_row=QHBoxLayout();p.progress_row.setSpacing(12);progress.addLayout(p.progress_row)
    p.ring=ProgressRing();p.ring_value=0;p.progress_row.addWidget(p.ring,0,Qt.AlignmentFlag.AlignVCenter)
    p.progress_contents=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.progress_contents.setSpacing(14);p.progress_row.addLayout(p.progress_contents,1)
    status_box=QVBoxLayout();status_box.setSpacing(4);status_box.setAlignment(Qt.AlignmentFlag.AlignVCenter);p.progress_contents.addLayout(status_box,4)
    p.status=label(tr('Pronto para transcrever'),'operationTitle');p.status.setWordWrap(True);p.status.setMinimumWidth(0);p.status.setStyleSheet('font-size:14px;font-weight:600;');status_box.addWidget(p.status)
    content=QVBoxLayout();content.setSpacing(2);p.progress_contents.addLayout(content,6)
    p.audio_label=label('Extração de áudio: 0%','fieldLabel');p.audio_label.hide()
    p.transcription_label=label('Transcrição: 0%','fieldLabel');p.transcription_label.hide()
    p.audio=QProgressBar();p.transcription=QProgressBar();p.audio_percent=label('0%','muted');p.transcription_percent=label('0%','muted')
    p.stage_labels=[];p.stage_states=[]
    for title,bar,percent in ((tr('Extração de áudio: '),p.audio,p.audio_percent),(tr('Transcrição: '),p.transcription,p.transcription_percent)):
        row=QHBoxLayout();heading=label(title.rstrip(': '),'fieldLabel');heading.setStyleSheet('font-size:12px;');heading.setWordWrap(True);row.addWidget(heading,1);row.addWidget(percent);content.addLayout(row)
        bar.setRange(0,100);bar.setValue(0);bar.setTextVisible(False);bar.setFixedHeight(10);content.addWidget(bar)
        state=label(tr('Aguardando'),'muted');state.setStyleSheet('font-size:11px;');content.addWidget(state);p.stage_labels.append(heading);p.stage_states.append(state)
    p.timing=label('','muted');p.timing.setStyleSheet('font-size:12px;');p.timing.setWordWrap(True);p.timing.hide();status_box.addWidget(p.timing)
    p.processor_label=label('','muted');p.processor_label.setWordWrap(True);p.processor_label.hide()
    p.results_row=QSplitter(Qt.Orientation.Horizontal);p.results_row.setHandleWidth(10);result.addWidget(p.results_row,1)
    p.text_card,text=frame();p.results_row.addWidget(p.text_card);p.results_row.setCollapsible(0,False)
    text.setContentsMargins(10,10,10,10);text.setSpacing(6)
    head=QHBoxLayout();p.text_title=label(tr('Texto transcrito'),'title');head.addWidget(p.text_title,1)
    p.reopen_button=compact(button('','folder',p.open_project),32);p.reopen_button.setToolTip(tr('Abrir resultado'));p.reopen_button.setAccessibleName(tr('Abrir resultado'));head.addWidget(p.reopen_button)
    p.copy_button=compact(button(tr('Copiar texto'),'file',p.copy_text),32);p.copy_button.setEnabled(False);head.addWidget(p.copy_button);text.addLayout(head)
    from .transcript_search import build as build_search
    build_search(p,text)
    p.preview=QPlainTextEdit();p.preview.setReadOnly(True);p.preview.setPlaceholderText(tr('O texto transcrito aparecerá aqui.'));p.preview.setMinimumHeight(220)
    p.preview.setStyleSheet('QPlainTextEdit{padding:12px;font-size:14px;selection-background-color:#28434E;selection-color:#EEF5FA;}');text.addWidget(p.preview,1)
    p.preview.textChanged.connect(lambda:p.copy_button.setEnabled(bool(p.preview.toPlainText())))
    from .advanced_controls import build_result
    build_result(p,text)
    p.review_panel,review=frame();p.review_panel.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Maximum)
    p.review_holder=QWidget();holder=QVBoxLayout(p.review_holder);holder.setContentsMargins(0,0,0,0)
    holder.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize);holder.setAlignment(Qt.AlignmentFlag.AlignTop)
    holder.addWidget(p.review_panel)
    p.review_scroller=scroller(p.review_holder);p.results_row.addWidget(p.review_scroller)
    review.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
    review.setContentsMargins(10,10,10,10);review.setSpacing(6);review.setAlignment(Qt.AlignmentFlag.AlignTop)
    from .transcription_review import build_review
    build_review(p,review)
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
    p.compact_tabs=QTabWidget();p.compact_tabs.setMinimumWidth(0);p.compact_tabs.hide();p.page_box.addWidget(p.compact_tabs,1)
    p.compact_tabs.setStyleSheet('QTabWidget::pane{border:0;} QTabBar::tab{background:#152330;color:#A8BDD0;padding:8px 16px;font-size:13px;} QTabBar::tab:selected{color:#55E2AB;border-bottom:2px solid #55E2AB;}')
    p.tabbed=False
    p.compact_tabs.currentChanged.connect(lambda *_:QTimer.singleShot(0,p.update_layout_size))


def resize(page):
    p=page
    if not hasattr(p,'columns'):return
    if hasattr(p,'expected_speakers'):p.expected_speakers.retranslate()
    if hasattr(p,'participant_fields'):p.layout_participants()
    if hasattr(p,'search_hits'):
        from .transcript_search import present
        present(p)
    available=p.viewport().width();wide=available>=760;three=available>=1120
    compact_mode=not wide
    if compact_mode!=p.tabbed:
        if compact_mode:
            p.result_layout.removeWidget(p.operation);p.page_box.insertWidget(1,p.operation)
            for control,title in ((p.text_card,'Texto'),(p.review_scroller,'Revisão'),(p.input_scroller,'Configurações')):p.compact_tabs.addTab(control,tr(title))
            p.compact_tabs.setCurrentIndex(0 if getattr(p,'project',None) else 2)
            p.result_panel.hide();p.compact_tabs.show()
            p.page_box.setStretch(p.page_box.indexOf(p.columns),0);p.page_box.setStretch(p.page_box.indexOf(p.compact_tabs),1)
        else:
            while p.compact_tabs.count():p.compact_tabs.removeTab(0)
            p.columns.insertWidget(0,p.input_scroller);p.results_row.addWidget(p.text_card);p.results_row.addWidget(p.review_scroller)
            p.page_box.removeWidget(p.operation);p.result_layout.insertWidget(0,p.operation)
            for control in (p.input_scroller,p.text_card,p.review_scroller,p.result_panel,p.operation):control.show()
            p.compact_tabs.hide()
            p.page_box.setStretch(p.page_box.indexOf(p.columns),1);p.page_box.setStretch(p.page_box.indexOf(p.compact_tabs),0)
        p.tabbed=compact_mode
    if compact_mode:
        for index,title in enumerate(('Texto','Revisão','Configurações')):p.compact_tabs.setTabText(index,tr(title))
    p.operation.setVisible(not compact_mode or p.busy() or not getattr(p,'project',None))
    p.subtitle.setVisible(three);p.page_title.setToolTip(tr('Converta vídeos em texto com IA de forma rápida e precisa.'))
    p.layout_mode='three' if three else 'two' if wide else 'stack'
    p.columns.setStretchFactor(0,0);p.columns.setStretchFactor(1,1)
    p.input_scroller.setMinimumWidth(290 if wide else 0);p.input_scroller.setMaximumWidth(390 if wide else 16777215)
    p.input_scroller.setMinimumHeight(0);p.input_scroller.setMaximumHeight(16777215)
    mode='three' if three else 'two' if wide else 'stack'
    p.results_row.setOrientation(Qt.Orientation.Horizontal if three else Qt.Orientation.Vertical)
    p.results_row.setStretchFactor(0,1);p.results_row.setStretchFactor(1,0)
    p.review_scroller.setMinimumWidth(285 if three else 0);p.review_scroller.setMaximumWidth(440 if three else 16777215)
    p.review_scroller.setMinimumHeight(0);p.review_scroller.setMaximumHeight(16777215)
    if getattr(p,'splitter_mode',None)!=mode:
        p.splitter_mode=mode
        if wide:p.columns.setSizes([320,max(400,available-330)])
        p.results_row.setSizes([max(400,available-650),360] if three else [500,190])
    p.progress_contents.setDirection(QBoxLayout.Direction.LeftToRight)
    width=p.input_scroller.viewport().width();single=width<285
    if getattr(p,'single_fields',None)!=single:
        p.single_fields=single
        for widget in p.fields:p.controls_grid.removeWidget(widget)
        if sys.platform=='darwin' and not single:
            p.controls_grid.addWidget(p.fields[0],0,0)
            p.controls_grid.addWidget(p.fields[2],0,1)
            p.controls_grid.addWidget(p.fields[1],1,0,1,2)
            p.controls_grid.addWidget(p.fields[3],2,0,1,2)
        else:
            for i,widget in enumerate(p.fields):p.controls_grid.addWidget(widget,i if single else i//2,0 if single else i%2)
    p.source.update_size(compact=True,max_width=max(120,width-28))
    p.url_row.setDirection(QBoxLayout.Direction.TopToBottom if width<285 else QBoxLayout.Direction.LeftToRight)
    p.analyze_button.setText(tr('Analisar') if width<350 else tr('Analisar link'))
    p.choose_file_button.setText('' if width<350 else tr('Escolher arquivo'));p.choose_file_button.setToolTip(tr('Escolher arquivo'));p.choose_file_button.setAccessibleName(tr('Escolher arquivo'))
    p.actions_row.setDirection(QBoxLayout.Direction.TopToBottom if width<285 else QBoxLayout.Direction.LeftToRight)
    p.choose_button.setText(tr('Escolher pasta') if not wide and width>=500 else '')
    p.heading.setMaximumWidth(max(280,p.input_scroller.width()))
    p.ring.setFixedSize(72,72)
    from .speaker_assignment import reflow
    reflow(p)
    stacked=p.text_card.width()<430
    if getattr(p,'stacked_result_actions',None)!=stacked:
        p.stacked_result_actions=stacked
        for column in range(3):p.result_actions_grid.setColumnStretch(column,1 if not stacked or column==0 else 0)
        for index,control in enumerate((p.open_result_button,p.save_result_button,p.export_result_button)):
            p.result_actions_grid.removeWidget(control);p.result_actions_grid.addWidget(control,index if stacked else 0,0 if stacked else index)
    p.review_player.waveform.setFixedHeight(72 if three or compact_mode else 44)
    p.preview.setMinimumHeight(240 if three else 190)
    p.result_panel.setMinimumHeight(0)
    # Let Qt negotiate height-for-width and scroll the actual content. Cached
    # maximum heights calculated during resize used stale folded geometries.
    for panel in (p.input_panel,p.review_panel):
        for heading in panel.findChildren(QLabel):
            policy=heading.sizePolicy();policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
            policy.setHeightForWidth(heading.wordWrap());heading.setSizePolicy(policy)
    for combo in (p.language,p.device,p.output):
        combo.setStyleSheet('QComboBox{padding:4px 22px 4px 7px;font-size:12px;}')
        combo.setToolTip(message(combo.currentText()))
        combo.view().setMinimumWidth(max(combo.fontMetrics().horizontalAdvance(combo.itemText(i))+60 for i in range(combo.count())))
