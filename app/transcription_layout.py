"""Responsive presentation only; all operations remain in TranscriptionPage."""
from .theme import C, qss
from PySide6.QtCore import Qt,QRectF,QTimer
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QGridLayout,
    QBoxLayout,QLineEdit,QPlainTextEdit,QProgressBar,QScrollArea,QLabel,QTabWidget,QSizePolicy,QStyle,QStylePainter,QStyleOptionComboBox,QSplitter,QLayout)
from .interface import label,button,compact,page_header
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
        from .theme import style_of
        rect=style_of(self).subControlRect(QStyle.ComplexControl.CC_ComboBox,option,QStyle.SubControl.SC_ComboBoxEditField,self)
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
        pen=QPen(QColor(C('#283c49')),8);pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen);painter.drawEllipse(rect)
        pen.setColor(QColor(COLORS[self.state] if self.state in ('completed','failed','cancelled') else COLORS['downloading']))  # v1.0.3: activity green
        painter.setPen(pen)
        if self.value is None:painter.drawArc(rect,int((90-self.angle)*16),-65*16)
        elif self.value>=100:painter.drawEllipse(rect)
        elif self.value>0:painter.drawArc(rect,90*16,-round(self.value*3.6*16))
        painter.setPen(QColor(C('#eef5fa')));font=self.font();font.setBold(True);font.setPixelSize(20 if self.width()>=76 else 14);painter.setFont(font)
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
    area.setMinimumSize(0,0);area.setWidget(widget);area.setStyleSheet(qss('QScrollArea{background:transparent;border:0;}'))
    return area


class InspectorPages(QWidget):
    """Show one page at a time without a stacked widget's fixed height."""
    def __init__(self):
        super().__init__();self.box=QVBoxLayout(self);self.box.setContentsMargins(0,0,0,0);self.box.setSpacing(0)
        self.pages=[];self.index=0
    def addWidget(self,widget):
        self.pages.append(widget);self.box.addWidget(widget);widget.setVisible(len(self.pages)-1==self.index)
    def setCurrentIndex(self,index):
        self.index=index
        for n,page in enumerate(self.pages):page.setVisible(n==index)
    def currentIndex(self):return self.index
    def currentWidget(self):return self.pages[self.index] if self.pages else None


def section(title,name='panel'):
    """r3 module card: small heading + content inside its own card."""
    widget=QFrame();widget.setObjectName(name);widget.setMinimumWidth(0)
    widget.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
    box=QVBoxLayout(widget);margin=0 if name=='plain' else 14
    box.setContentsMargins(margin,12 if margin else 0,margin,margin);box.setSpacing(8)
    if title:
        # v1.0.4: small uppercase heading (redesign); the translated text is upper-cased once.
        heading=label(tr(title).upper(),'capsLabel');heading.setProperty('i18n_verbatim',True);box.addWidget(heading)
        widget.heading=heading
    return widget,box


def build(page,window):
    """r3 layout: header · [center: progress, waveform, text] · [inspector: source, settings, review]."""
    p=page
    body=QWidget();body.setObjectName('mainPage');p.setWidget(body)
    p.page_box=box=QVBoxLayout(body);box.setContentsMargins(0,0,0,0);box.setSpacing(0)
    p.page_title=label(tr('Transcrever'),'headerTitle')
    p.subtitle=label(tr('Converta vídeos em texto com IA de forma rápida e precisa.'),'pageSubtitle');p.subtitle.hide()
    p.heading=page_header(tr('Transcrever'));p.page_title=p.heading.title;box.addWidget(p.heading)
    p.header_meta=label('','muted');p.header_meta.setWordWrap(False);p.header_meta.setProperty('i18n_verbatim',True)
    p.header_meta.setMinimumWidth(0);p.header_meta.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
    p.heading.extra.addWidget(p.header_meta,1)
    p.header_meta.hide()  # r6 revisão: the header shows only "Transcrever" (the media stays in the Fonte card)
    # v1.0.5: columns and compact tabs live in one work area (hidden while the start screen is up)
    p.work_area=QWidget();p.work_box=QVBoxLayout(p.work_area);p.work_box.setContentsMargins(0,0,0,0);p.work_box.setSpacing(0);box.addWidget(p.work_area,1)
    p.columns=QSplitter(Qt.Orientation.Horizontal);p.columns.setHandleWidth(1);p.columns.setChildrenCollapsible(False);p.work_box.addWidget(p.columns,1)

    # ---- center: progress strip, waveform/player, transcript
    p.result_panel=QWidget();p.result_panel.setMinimumWidth(0);p.columns.addWidget(p.result_panel)
    p.result_layout=result=QVBoxLayout(p.result_panel);result.setContentsMargins(16,16,20,16);result.setSpacing(12)
    p.operation,progress=frame('progressCard');result.addWidget(p.operation)
    p.operation.setStyleSheet(qss('QProgressBar{min-height:4px;max-height:4px;border-radius:2px;} QProgressBar::chunk{border-radius:2px;}'))
    # r6: shared animation layer of the processing card (yellow beams while active; green pass at the end)
    from .completion_glow import ActivityOverlay
    p.activity=ActivityOverlay(p.operation,lambda:p.operation.rect() if p.operation.isVisible() else None,radius=9)  # card radius 10 px
    progress.setContentsMargins(14,10,14,10);progress.setSpacing(6)
    p.progress_row=QHBoxLayout();p.progress_row.setSpacing(12);progress.addLayout(p.progress_row)
    p.ring=ProgressRing();p.ring_value=0;p.ring.setFixedSize(40,40);p.progress_row.addWidget(p.ring,0,Qt.AlignmentFlag.AlignVCenter)
    p.progress_contents=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.progress_contents.setSpacing(16);p.progress_row.addLayout(p.progress_contents,1)
    status_box=QVBoxLayout();status_box.setSpacing(2);status_box.setAlignment(Qt.AlignmentFlag.AlignVCenter);p.progress_contents.addLayout(status_box,4)
    p.status=label(tr('Pronto para transcrever'),'operationTitle');p.status.setWordWrap(True);p.status.setMinimumWidth(0);status_box.addWidget(p.status)
    content=QHBoxLayout();content.setSpacing(16);p.progress_contents.addLayout(content,6)
    p.audio_label=label('Extração de áudio: 0%','fieldLabel');p.audio_label.hide()
    p.transcription_label=label('Transcrição: 0%','fieldLabel');p.transcription_label.hide()
    p.audio=QProgressBar();p.transcription=QProgressBar();p.audio_percent=label('0%','muted');p.transcription_percent=label('0%','muted')
    p.stage_labels=[];p.stage_states=[]
    for title,bar,percent in ((tr('Extração de áudio: '),p.audio,p.audio_percent),(tr('Transcrição: '),p.transcription,p.transcription_percent)):
        column=QVBoxLayout();column.setSpacing(4)
        row=QHBoxLayout();heading=label(title.rstrip(': '),'fieldLabel');heading.setWordWrap(False);row.addWidget(heading,1)
        percent.setWordWrap(False);row.addWidget(percent);column.addLayout(row)
        bar.setRange(0,100);bar.setValue(0);bar.setTextVisible(False);bar.setFixedHeight(4);column.addWidget(bar)
        state=label(tr('Aguardando'),'muted');state.setStyleSheet(qss('font-size:11px;'));state.setWordWrap(False);column.addWidget(state)
        content.addLayout(column,1);p.stage_labels.append(heading);p.stage_states.append(state)
    p.timing=label('','muted');p.timing.setWordWrap(True);p.timing.hide();status_box.addWidget(p.timing)
    p.processor_label=label('','muted');p.processor_label.setWordWrap(True);p.processor_label.hide()

    p.wave_card,wave=frame('reviewStrip');wave.setContentsMargins(12,10,14,10);wave.setSpacing(6);result.addWidget(p.wave_card)  # v1.0.4: compact review strip
    p.wave_layout=wave

    p.results_row=QSplitter(Qt.Orientation.Vertical);p.results_row.setHandleWidth(1);result.addWidget(p.results_row,1)
    p.text_card,text=frame('plain');p.results_row.addWidget(p.text_card);p.results_row.setCollapsible(0,False)
    text.setContentsMargins(0,0,0,0);text.setSpacing(8)
    # v1.0.4 (redesign): one toolbar over the text - search, Locutores/Timecodes chips, Copiar texto.
    head=QHBoxLayout();head.setSpacing(6);p.text_head=head
    p.text_title=label(tr('Texto transcrito'),'sectionLabel');p.text_title.hide()  # kept for compatibility; the toolbar replaces it
    p.reopen_button=compact(button('','folder',p.open_project),30);p.reopen_button.setFixedWidth(32);p.reopen_button.setToolTip(tr('Abrir resultado'));p.reopen_button.setAccessibleName(tr('Abrir resultado'))
    p.copy_button=compact(button(tr('Copiar texto'),'file',p.copy_text),30);p.copy_button.setEnabled(False)
    from .transcript_search import build as build_search
    build_search(p,text)  # r3: search back inside the text card (count, highlight, previous/next)
    text.removeWidget(p.search_row);head.addWidget(p.search_row,1);text.addLayout(head)
    if hasattr(p,'replace_row'):text.addWidget(p.replace_row)   # v1.0.6.1: Corrigir · Nesta ocorrência · Em todas
    p.search_text.setFixedHeight(30)
    p.search_text.setStyleSheet(qss('QLineEdit{padding:3px 10px;font-size:12px;border-radius:8px;}'))
    for control in (p.search_previous,p.search_next):control.setFixedSize(28,28)
    from .transcript_gutter import TranscriptEdit
    p.preview=TranscriptEdit();p.preview.gutter.setToolTip(tr('Selecionar a fala inteira'))
    p.preview.select_group=lambda ids:p.focus_identifiers(ids);p.preview.copy_prefix=lambda cursor:p.copy_prefix(cursor)
    p.preview.setReadOnly(True);p.preview.setPlaceholderText(tr('O texto transcrito aparecerá aqui.'));p.preview.setMinimumHeight(160)
    p.preview.setObjectName('transcript')
    p.preview.setStyleSheet(qss('QPlainTextEdit{selection-background-color:rgba(98,197,232,0.30);selection-color:none;}'))  # c046: a light, see-through blue; 'none' keeps each letter's own colour, so the hidden time/speaker headers stay hidden
    text.addWidget(p.preview,1)
    p.preview.textChanged.connect(lambda:p.copy_button.setEnabled(bool(p.preview.toPlainText())))
    from .advanced_controls import build_result
    build_result(p,text)
    # v1.0.4: "Locutores no texto" / "Timecodes no texto" become chips in the toolbar (same checkboxes).
    text.removeWidget(p.copy_options);head.addWidget(p.copy_options);head.addWidget(p.copy_button)
    p.copy_options.layout().setSpacing(6);p.copy_options.layout().takeAt(p.copy_options.layout().count()-1)
    for control,title,tip in ((p.view_speakers,'Locutores','Locutores no texto'),(p.view_timecodes,'Timecodes','Timecodes no texto')):
        control.setObjectName('chip');control.setText(tr(title));control.setToolTip(tr(tip));control.setAccessibleName(tr(tip))
        control.setCursor(Qt.CursorShape.PointingHandCursor);control.setFixedHeight(28)
    # Bottom bar: open result · (stretch) · Abrir pasta · Exportar · Salvar alterações (primary).
    text.removeWidget(p.review_toolbar)
    p.result_bar=QWidget();bar=QHBoxLayout(p.result_bar);bar.setContentsMargins(0,2,0,0);bar.setSpacing(8)
    bar.addWidget(p.reopen_button);bar.addStretch(1)
    bar.addWidget(p.review_toolbar);text.addWidget(p.result_bar)
    p.review_toolbar.setSizePolicy(QSizePolicy.Policy.Maximum,QSizePolicy.Policy.Fixed)
    for control in (p.open_result_button,p.save_result_button,p.export_result_button):control.setSizePolicy(QSizePolicy.Policy.Maximum,QSizePolicy.Policy.Fixed)
    p.result_actions_grid.setHorizontalSpacing(8)
    p.copy_options.setSizePolicy(QSizePolicy.Policy.Maximum,QSizePolicy.Policy.Fixed)
    p.save_result_button.setObjectName('primary')
    from .interface import icon
    p.save_result_button.setIcon(icon('file',template='#10291e'))

    # ---- inspector (right): source + settings + actions, then review/correction
    p.inspector=QWidget();p.inspector.setObjectName('mainPage');p.inspector.setMinimumWidth(0)
    inspector=QVBoxLayout(p.inspector);inspector.setContentsMargins(16,16,16,16);inspector.setSpacing(16)
    inspector.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize);inspector.setAlignment(Qt.AlignmentFlag.AlignTop)
    p.input_scroller=p.review_scroller=scroller(p.inspector)
    p.input_scroller.setObjectName('inspectorScroll');p.columns.insertWidget(0,p.input_scroller)  # r3: settings on the LEFT, like r2
    from PySide6.QtWidgets import QToolButton
    p.input_fold=QToolButton();p.input_fold.setText(tr('Origem e processamento'));p.input_fold.setCheckable(True)
    p.input_fold.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon);p.input_fold.setArrowType(Qt.ArrowType.RightArrow)
    p.input_fold.toggled.connect(lambda shown:p.input_fold.setArrowType(Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow))
    p.input_fold.toggled.connect(lambda *_:QTimer.singleShot(0,p.update_layout_size))
    p.input_fold.hide()
    from PySide6.QtWidgets import QButtonGroup,QPushButton
    p.inspector_tabs=QWidget();tabs=QHBoxLayout(p.inspector_tabs);tabs.setContentsMargins(0,0,0,0);tabs.setSpacing(0)
    p.inspector_tab_group=QButtonGroup(p.inspector_tabs);p.inspector_tab_buttons=[]
    for index,title in enumerate((tr('Origem e processamento'),tr('Configurações'))):
        tab=QPushButton(title);tab.setObjectName('inspectorTab');tab.setCheckable(True);tab.setCursor(Qt.CursorShape.PointingHandCursor)
        tab.setMinimumWidth(0);tab.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        p.inspector_tab_group.addButton(tab,index);p.inspector_tab_buttons.append(tab);tabs.addWidget(tab,1)
    p.inspector_tab_buttons[0].setChecked(True)
    inspector.addWidget(p.inspector_tabs)
    p.inspector_pages=InspectorPages();p.inspector_pages.setMinimumWidth(0);inspector.addWidget(p.inspector_pages)
    def show_inspector_page(index):
        if getattr(p,'three_columns',False):index=0  # v1.0.4: the review has its own column
        p.inspector_pages.setCurrentIndex(index);p.inspector_tab_buttons[index].setChecked(True)
        QTimer.singleShot(0,p.update_layout_size)
    p.show_inspector_page=show_inspector_page
    p.inspector_tab_group.idClicked.connect(show_inspector_page)
    p.input_panel=QFrame();p.input_panel.setObjectName('inputStack');p.input_panel.setMinimumWidth(0)
    p.input_panel.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
    p.input_stack=QVBoxLayout(p.input_panel);p.input_stack.setContentsMargins(0,0,0,0);p.input_stack.setSpacing(12);p.input_stack.setAlignment(Qt.AlignmentFlag.AlignTop)
    p.inspector_pages.addWidget(p.input_panel)

    p.source_card,form=section('Origem');p.input_stack.addWidget(p.source_card)
    p.source=SourceSwitch();form.addWidget(p.source)
    for control in p.source.buttons:control.setStyleSheet(qss('QPushButton#sourceSegment{font-size:12px;padding:3px 8px;}'))
    p.input_label=label('','fieldLabel');p.input_label.hide()
    p.url=QLineEdit();p.url.setPlaceholderText(tr('Cole o link de um vídeo individual'))
    p.local_file=QLineEdit();p.local_file.setReadOnly(True);p.local_file.setPlaceholderText(tr('Nenhum arquivo selecionado'))
    p.analyze_button=button(tr('Analisar'),'search',lambda:p.start('analyze'))
    p.choose_file_button=button(tr('Escolher arquivo'),'file',p.choose_file)
    p.url_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.url_row.setSpacing(6)
    for field in (p.url,p.local_file):
        field.setMinimumWidth(0);field.setProperty('compact',True);field.setFixedHeight(28);p.url_row.addWidget(field,1)
    for control in (p.analyze_button,p.choose_file_button):p.url_row.addWidget(compact(control,28))
    form.addLayout(p.url_row)
    p.metadata=label(tr('Título, duração e plataforma aparecerão após a análise.'),'muted')
    p.metadata.setProperty('i18n_verbatim',True);p.metadata.setWordWrap(True);p.metadata.setMinimumWidth(0);form.addWidget(p.metadata)

    p.settings_card,form=section('Ajustes');p.input_stack.addWidget(p.settings_card)
    p.language=ContentCombo({None:'Automático','pt':'Português (Brasil)'});p.language.addItem(tr('Detectar idioma automaticamente'),None);p.language.addItem(tr('Português brasileiro'),'pt')
    if sys.platform=='darwin':
        labels={'auto':'Automático (Apple Silicon)','mlx':'GPU Apple (MLX)','cpu':'CPU (compatibilidade)'}
        p.device=ContentCombo({'auto':'Automático','mlx':'GPU Apple','cpu':'CPU'})  # r3: short text in the half-width field
        for value,title in labels.items():p.device.addItem(tr(title),value)
    else:
        p.device=ContentCombo({'auto':'Auto (GPU/CPU)','cuda':'GPU NVIDIA','cpu':'CPU'})
        for title,value in ((tr('Automático (GPU/CPU)'),'auto'),(tr('GPU NVIDIA (CPU alternativa)'),'cuda'),(tr('CPU'),'cpu')):p.device.addItem(title,value)
    p.output=ComboBox()
    for title,value in ((tr('TXT e SRT'),'both'),(tr('Somente TXT'),'txt'),(tr('Somente SRT'),'srt')):p.output.addItem(title,value)
    p.controls_grid=QGridLayout();p.controls_grid.setHorizontalSpacing(10);p.controls_grid.setVerticalSpacing(8)
    p.controls_grid.setColumnStretch(0,0);p.controls_grid.setColumnStretch(1,1)
    p.fields=[]
    for title,control in ((tr('Idioma'),p.language),(tr('Processamento'),p.device),(tr('Exportar como'),p.output)):
        widget=QWidget();row=QHBoxLayout(widget);row.setContentsMargins(0,0,0,0);row.setSpacing(10)  # v1.0.4: inline row
        heading=label(title,'fieldLabel');heading.setWordWrap(False);heading.setObjectName('rowLabel');row.addWidget(heading);row.addWidget(control,1)
        widget.heading=heading
        control.setProperty('compact',True);control.setFixedHeight(28);control.setMinimumWidth(0)
        control.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);p.fields.append(widget)
    destination_block=QWidget();dest=QHBoxLayout(destination_block);dest.setContentsMargins(0,0,0,0);dest.setSpacing(10)
    p.destination=QLineEdit(window.store.get('transcription_destination',str(default_download_dir()/'Transcrições')))
    p.destination.setMinimumWidth(0);p.destination.setProperty('compact',True);p.destination.setFixedHeight(28)
    p.choose_button=compact(button('','folder',p.choose),28);p.choose_button.setFixedWidth(30)
    p.choose_button.setAccessibleName(tr('Escolher pasta'));p.choose_button.setToolTip(tr('Escolher pasta'))
    heading=label(tr('Pasta de destino'),'fieldLabel');heading.setWordWrap(False);heading.setObjectName('rowLabel');dest.addWidget(heading);destination_block.heading=heading
    p.destination_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.destination_row.setSpacing(6);p.destination_row.addWidget(p.destination,1);p.destination_row.addWidget(p.choose_button)
    dest.addLayout(p.destination_row,1)
    p.destination.textChanged.connect(p.destination.setToolTip)
    p.destination.setToolTip(p.destination.text());p.fields.append(destination_block)
    p.destination.textChanged.connect(lambda text:p.destination.setCursorPosition(len(text)))
    p.destination_path=label(p.destination.text(),'muted');p.destination_path.hide()  # r3: full path is in the tooltip
    # r3: Idioma | Processamento  /  Exportar como | Pasta de destino
    # v1.0.4: one row per setting (label left, control right), as in the approved mockup.
    for i,widget in enumerate(p.fields):p.controls_grid.addWidget(widget,i,0)
    p.controls_grid.setColumnStretch(0,1);p.controls_grid.setColumnStretch(1,0)
    from PySide6.QtGui import QFont,QFontMetrics
    metrics=QFont(p.fields[0].heading.font());metrics.setPixelSize(12);metrics=QFontMetrics(metrics)
    width=max(metrics.horizontalAdvance(field.heading.text()) for field in p.fields)+8
    for field in p.fields:field.heading.setFixedWidth(width)
    form.addLayout(p.controls_grid)
    from .advanced_controls import build_options
    build_options(p,form)

    p.action_card,form=section('','plain');p.input_stack.addWidget(p.action_card)
    form.setSpacing(6)
    p.start_button=compact(button(tr('Transcrever'),'waveform',lambda:p.start('transcribe'),True),32);form.addWidget(p.start_button)
    p.start_button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    p.cancel_button=compact(button(tr('Cancelar'),'close',p.cancel),28);p.cancel_button.setEnabled(False)
    p.cancel_button.setObjectName('danger')
    p.folder_button=compact(button(tr('Abrir pasta'),'folder',p.open_folder),28);p.folder_button.setEnabled(False)
    for control in (p.cancel_button,p.folder_button):control.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    p.actions_row=QBoxLayout(QBoxLayout.Direction.LeftToRight);p.actions_row.setSpacing(6)
    p.actions_row.addWidget(p.cancel_button,1);p.actions_row.addWidget(p.folder_button,1);form.addLayout(p.actions_row)
    p.resume_button=compact(button(tr('Retomar tarefa'),'undo',p.resume),28);form.addWidget(p.resume_button)
    p.resume_button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)

    p.review_panel,review=section('');p.review_panel.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Maximum)
    p.review_holder=QWidget();holder=QVBoxLayout(p.review_holder);holder.setContentsMargins(0,0,0,0);holder.addWidget(p.review_panel);holder.addStretch(1)
    p.inspector_pages.addWidget(p.review_holder)
    # v1.0.4: on a wide window the review (fala selecionada, trecho, locutores) gets its own column on
    # the right, always visible next to the text; narrower windows keep the two tabs on the left.
    p.side_panel=QWidget();p.side_panel.setObjectName('mainPage');p.side_panel.setMinimumWidth(0)
    p.side_layout=QVBoxLayout(p.side_panel);p.side_layout.setContentsMargins(16,16,16,16);p.side_layout.setSpacing(12)
    p.side_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
    p.side_scroller=scroller(p.side_panel);p.side_scroller.setObjectName('inspectorScroll');p.columns.addWidget(p.side_scroller);p.side_scroller.hide()
    p.three_columns=False
    review.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
    review.setSpacing(8);review.setAlignment(Qt.AlignmentFlag.AlignTop)
    from .transcription_review import build_review
    build_review(p,review)
    # The player/waveform belongs on top of the text, like a timeline.
    review.removeWidget(p.review_player);p.wave_layout.addWidget(p.review_player)
    # r3: speaker names live with the review (rename = applies to the whole text).
    owner=p.speaker_box.parentWidget()
    if owner is not None and owner.layout() is not None:owner.layout().removeWidget(p.speaker_box)
    p.speaker_box.setObjectName('speakerCard');p.speaker_box.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
    p.speaker_box.layout().setContentsMargins(14,12,14,14)
    holder.setSpacing(12);holder.insertWidget(1,p.speaker_box)
    # v1.0.4 (redesign): "Definir locutor" sits inside the Fala selecionada card, right under the
    # speaker line; the Locutores card keeps the names (rename) for the whole text.
    review.removeWidget(p.assignment_box);review.insertWidget(review.indexOf(p.selection_speaker)+1,p.assignment_box)
    speaker_layout=p.speaker_box.layout()
    rename_heading=speaker_layout.itemAt(0).widget()
    # r3: renaming is collapsible (hidden by default) to avoid two near-identical rows.
    from PySide6.QtWidgets import QToolButton
    if isinstance(rename_heading,QLabel):rename_heading.hide()
    p.rename_fold=QToolButton();p.rename_fold.setText(tr('Renomear locutores'));p.rename_fold.setCheckable(True)
    p.rename_fold.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon);p.rename_fold.setArrowType(Qt.ArrowType.RightArrow)
    p.rename_fold.setCursor(Qt.CursorShape.PointingHandCursor)
    p.speaker_box.layout().insertWidget(p.speaker_box.layout().indexOf(p.participant_scroll),p.rename_fold)
    p.participant_scroll.hide()
    def toggle_rename(shown):
        p.participant_scroll.setVisible(shown)
        p.rename_fold.setArrowType(Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow)
        if shown:p.participant_columns=None;p.layout_participants()
    p.rename_fold.toggled.connect(toggle_rename)
    p.speakers_heading=label(tr('Locutores').upper(),'capsLabel');p.speakers_heading.setProperty('i18n_verbatim',True)
    speaker_layout.insertWidget(0,p.speakers_heading)
    speaker_layout.setSpacing(8)
    p.rename_fold.setChecked(True);p.rename_fold.hide()  # v1.0.4: the names list is the card's content (click a name to rename)
    p.assignment_hint.hide()  # v1.0.4: the buttons speak for themselves (tooltip keeps the hint)
    p.assignment_box.setToolTip(p.assignment_hint.text())
    # v1.0.4: "Trecho do vídeo" becomes its own card between the speech and the speakers.
    review.removeWidget(p.clip_box);holder.insertWidget(holder.indexOf(p.speaker_box),p.clip_box)
    p.clip_box.setObjectName('speakerCard');p.clip_box.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
    p.clip_box.layout().setContentsMargins(14,12,14,14)
    separator=p.clip_box.layout().itemAt(0).widget()
    if isinstance(separator,QFrame):separator.hide()
    p.clip_title.setObjectName('capsLabel');p.clip_title.setText(tr('Trecho do vídeo').upper());p.clip_title.setProperty('i18n_verbatim',True)
    # Before any transcription, the Configurações tab explains what will appear there.
    p.review_empty=label(tr('Depois de transcrever, clique em uma fala no texto para revisar, corrigir e definir os locutores.'),'muted')
    holder.insertWidget(0,p.review_empty)
    from .copy_feedback import CopyFeedback
    p.copy_feedback=CopyFeedback(p.viewport())
    from .ui import Collapsible
    p.operation_details=Collapsible(tr('Detalhes da operação'));p.details_button=p.operation_details.toggle
    p.details_button.setParent(p.inspector);p.secondary_row=QHBoxLayout();p.secondary_row.addWidget(p.details_button);p.secondary_row.addStretch(1);inspector.addLayout(p.secondary_row)
    p.operation_details.body.addWidget(p.processor_label)
    info=label(tr('Whisper Turbo local. A mídia de revisão fica neste computador para reabrir e ouvir trechos.'),'muted');info.setWordWrap(True);p.operation_details.body.addWidget(info)
    p.log=QPlainTextEdit();p.log.setReadOnly(True);p.log.setMinimumHeight(90);p.log.setMaximumHeight(150);p.operation_details.body.addWidget(p.log)
    p.details_button.toggled.connect(p.operation_details.setVisible);p.operation_details.hide();inspector.addWidget(p.operation_details)
    p.reset_stage_colors();p.audio.valueChanged.connect(p.update_progress_values);p.transcription.valueChanged.connect(p.update_progress_values)
    p.compact_tabs=QTabWidget();p.compact_tabs.setMinimumWidth(0);p.compact_tabs.hide();p.work_box.addWidget(p.compact_tabs,1)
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
    available=p.viewport().width();wide=available>=820
    compact_mode=not wide
    # v1.0.4 teste 3: back to the 1.0.3 distribution - the review (fala, trecho, locutores) is the
    # second tab of the left column, so the player and the text keep the whole center.
    place_review(p,False)
    if compact_mode!=p.tabbed:
        if compact_mode:
            for control,title in ((p.input_scroller,'Configurações'),(p.result_panel,'Texto')):p.compact_tabs.addTab(control,tr(title))
            p.compact_tabs.setCurrentIndex(1 if getattr(p,'project',None) else 0)
            p.columns.hide();p.compact_tabs.show()
            p.work_box.setStretch(p.work_box.indexOf(p.columns),0);p.work_box.setStretch(p.work_box.indexOf(p.compact_tabs),1)
        else:
            while p.compact_tabs.count():p.compact_tabs.removeTab(0)
            p.columns.insertWidget(0,p.input_scroller);p.columns.insertWidget(1,p.result_panel)
            for control in (p.input_scroller,p.result_panel,p.columns):control.show()
            p.side_scroller.setVisible(p.three_columns)
            p.compact_tabs.hide()
            p.work_box.setStretch(p.work_box.indexOf(p.columns),1);p.work_box.setStretch(p.work_box.indexOf(p.compact_tabs),0)
        p.tabbed=compact_mode
    if compact_mode:
        for index,title in enumerate(('Configurações','Texto')):p.compact_tabs.setTabText(index,tr(title))
    has_project=bool(getattr(p,'project',None))
    pristine=not p.busy() and not has_project and p.status.text()==tr('Pronto para transcrever')
    p.operation.setVisible(p.busy() or (not has_project and not pristine))
    p.ring.hide()  # r3: one progress expression (status + stage bars).
    p.wave_card.setVisible(has_project)
    p.review_panel.setVisible(has_project);p.review_empty.setVisible(not has_project)
    p.speaker_box.setVisible(has_project and bool(p.project['document'].get('speakers')))  # Locutores card follows the result
    p.inspector_tabs.setVisible(not p.three_columns)  # r3: tabs always visible (v1.0.4: not with the right column)
    if p.three_columns:
        if p.inspector_pages.currentIndex()!=0:p.inspector_pages.setCurrentIndex(0);p.inspector_tab_buttons[0].setChecked(True)
    elif p.busy():
        if p.inspector_pages.currentIndex()!=0:p.inspector_pages.setCurrentIndex(0);p.inspector_tab_buttons[0].setChecked(True)
    elif has_project and not getattr(p,'_had_project',False):
        # just finished: same path as clicking the tab (switch + deferred relayout)
        p.inspector_pages.setCurrentIndex(1);p.inspector_tab_buttons[1].setChecked(True)
        QTimer.singleShot(0,p.update_layout_size);QTimer.singleShot(150,p.update_layout_size)
    # Only a finished (not busy) result counts, so the switch happens when the job ends.
    p._had_project=has_project and not p.busy()

    p.layout_mode='two' if wide else 'stack'
    p.columns.setStretchFactor(0,0);p.columns.setStretchFactor(1,1)
    p.input_scroller.setMinimumWidth(300 if wide else 0);p.input_scroller.setMaximumWidth(380 if wide else 16777215)
    mode='two' if wide else 'stack'
    if p.three_columns:mode='three'
    if getattr(p,'splitter_mode',None)!=mode:
        p.splitter_mode=mode
        if mode=='three':p.columns.setSizes([310,max(420,available-310-330),330])
        elif wide:p.columns.setSizes([330,max(420,available-330),0])
    if p.three_columns:p.columns.setStretchFactor(2,0);p.side_scroller.setMinimumWidth(300);p.side_scroller.setMaximumWidth(380)
    p.progress_contents.setDirection(QBoxLayout.Direction.LeftToRight if p.result_panel.width()>=640 else QBoxLayout.Direction.TopToBottom)
    width=p.input_scroller.viewport().width()
    p.single_fields=True
    p.source.update_size(compact=True,max_width=max(120,width-32))
    p.url_row.setDirection(QBoxLayout.Direction.LeftToRight)
    p.analyze_button.setText(tr('Analisar'))
    p.choose_file_button.setText(tr('Escolher') if width<300 else tr('Escolher arquivo'));p.choose_file_button.setToolTip(tr('Escolher arquivo'));p.choose_file_button.setAccessibleName(tr('Escolher arquivo'))
    p.actions_row.setDirection(QBoxLayout.Direction.LeftToRight)
    p.choose_button.setText('')
    from .speaker_assignment import reflow
    reflow(p)
    stacked=p.text_card.width()<430
    if getattr(p,'stacked_result_actions',None)!=stacked:
        p.stacked_result_actions=stacked
        for column in range(3):p.result_actions_grid.setColumnStretch(column,1 if not stacked or column==0 else 0)
        for index,control in enumerate((p.open_result_button,p.export_result_button,p.save_result_button)):  # v1.0.4: primary last
            p.result_actions_grid.removeWidget(control);p.result_actions_grid.addWidget(control,index if stacked else 0,0 if stacked else index)
    if not stacked:  # v1.0.4: content-sized bottom bar, the three actions share one width
        width=max(control.sizeHint().width() for control in (p.open_result_button,p.export_result_button,p.save_result_button))
        for control in (p.open_result_button,p.export_result_button,p.save_result_button):control.setMinimumWidth(width)
    p.review_player.waveform.setFixedHeight(40)  # v1.0.4: compact strip
    narrow=p.result_panel.width()<500  # v1.0.4: the toolbar keeps one line - Copiar texto becomes an icon
    p.copy_button.setText('' if narrow else tr('Copiar texto'));p.copy_button.setToolTip(tr('Copiar texto'));p.copy_button.setAccessibleName(tr('Copiar texto'))
    p.preview.setMinimumHeight(200)
    p.result_panel.setMinimumHeight(0)
    for panel in (p.input_panel,p.review_panel):
        for heading in panel.findChildren(QLabel):
            if not heading.wordWrap():continue  # single-line labels keep their natural width
            policy=heading.sizePolicy();policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
            policy.setHeightForWidth(heading.wordWrap());heading.setSizePolicy(policy)
    if getattr(p,'chat_mode',False):
        # v1.0.6.1 conversation: the options and the progress are in the reply; the left column shows
        # only the review (fala selecionada, trecho, locutores)
        p.inspector_tabs.hide();p.operation.hide()
        holder=p.copy_button.parentWidget();narrow=holder is not None and holder.width()<460
        p.copy_button.setText('' if narrow else tr('Copiar texto'))
        if p.inspector_pages.currentIndex()!=1:p.inspector_pages.setCurrentIndex(1);p.inspector_tab_buttons[1].setChecked(True)
    for combo in (p.language,p.device,p.output):
        combo.setToolTip(message(combo.currentText()))
        combo.view().setMinimumWidth(max(combo.fontMetrics().horizontalAdvance(combo.itemText(i))+60 for i in range(combo.count())))


def place_review(page,three):
    """v1.0.4: move the review card between the right column (wide) and the second tab (narrow)."""
    p=page
    if three==p.three_columns:return
    holder=p.review_holder;pages=p.inspector_pages
    if three:
        if holder in pages.pages:pages.pages.remove(holder);pages.box.removeWidget(holder)
        p.side_layout.addWidget(holder);holder.show()
        pages.setCurrentIndex(0);p.inspector_tab_buttons[0].setChecked(True)
        p.side_scroller.show()
    else:
        p.side_layout.removeWidget(holder)
        if holder not in pages.pages:pages.addWidget(holder)
        pages.setCurrentIndex(pages.currentIndex())
        p.side_scroller.hide()
    p.three_columns=three;p.splitter_mode=None
    p.inspector_tabs.setVisible(not three)
