"""Compact advanced controls added to the existing transcription columns."""
from pathlib import Path
from PySide6.QtCore import Qt,QSize,QRect
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QCheckBox,
    QLineEdit,QFileDialog,QInputDialog,QSizePolicy,QStyledItemDelegate,QToolButton)
from .interface import button,compact,label
from .selectors import ComboBox
from .i18n import tr,message
from .paths import data_dir
from . import transcription_project as project_data
from .transcription_review import ReviewControls


class ParticipantDelegate(QStyledItemDelegate):
    def sizeHint(self,option,index):
        width=max(160,min(360,option.widget.viewport().width() if option.widget else 280))
        rect=option.fontMetrics.boundingRect(QRect(0,0,width-20,2000),Qt.TextFlag.TextWordWrap,index.data() or '')
        return QSize(width,max(32,rect.height()+12))


class SpeakerCount(ComboBox):
    """Non-editable choices, retaining the job/resume integer value contract."""
    def __init__(self):
        super().__init__();self.setEditable(False)
        self.addItem(tr('Automático'),0)
        self.setProperty('i18n_native_names',True)
        for count in range(1,100):self.addItem('',count)
        self.retranslate()
    def value(self):return self.currentData()
    def setValue(self,value):self.setCurrentIndex(self.findData(max(0,min(99,int(value)))))
    def retranslate(self):
        from .i18n import locale
        if getattr(self,'_locale',None)==locale():return
        self._locale=locale()
        self.setItemText(0,tr('Automático'))
        for count in range(1,100):self.setItemText(count,tr('1 locutor') if count==1 else tr('{count} locutores').format(count=count))


def build_options(p,form):
    outer=form
    p.advanced_fold=QToolButton();p.advanced_fold.setText(tr('Locutores e timecodes'));p.advanced_fold.setCheckable(True)
    p.advanced_fold.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon);p.advanced_fold.setArrowType(Qt.ArrowType.RightArrow);outer.addWidget(p.advanced_fold)
    p.advanced_group=QWidget();p.advanced_group.setMinimumWidth(0);form=QVBoxLayout(p.advanced_group);form.setContentsMargins(0,0,0,0);form.setSpacing(5)
    outer.addWidget(p.advanced_group);p.advanced_group.hide()
    p.advanced_fold.toggled.connect(p.advanced_group.setVisible)
    p.advanced_fold.toggled.connect(lambda shown:p.advanced_fold.setArrowType(Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow))
    p.advanced_fold.toggled.connect(p.update_layout_size)
    box=QWidget();box.setMinimumWidth(0);layout=QVBoxLayout(box);layout.setContentsMargins(0,0,0,0);layout.setSpacing(4)
    p.identify_speakers=QCheckBox(tr('Identificar locutores'));p.include_timecodes=QCheckBox(tr('Incluir timecodes'))
    layout.addWidget(p.identify_speakers);layout.addWidget(p.include_timecodes)
    for control in (p.identify_speakers,p.include_timecodes):control.setStyleSheet('QCheckBox{font-size:13px;padding:2px;}')
    row=QHBoxLayout();heading=label(tr('Locutores esperados'),'muted');heading.setWordWrap(True)
    row.addWidget(heading,1)
    p.expected_speakers=SpeakerCount();p.expected_speakers.setMinimumWidth(110);p.expected_speakers.setMaximumWidth(150)
    p.expected_speakers.setFixedHeight(32)
    p.expected_speakers.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
    p.expected_speakers.setStyleSheet('QComboBox{padding:4px 24px 4px 8px;font-size:12px;}')
    row.addWidget(p.expected_speakers,1);layout.addLayout(row)
    p.range_enabled=QCheckBox(tr('Processar trecho'));layout.addWidget(p.range_enabled)
    p.range_row=QWidget();times=QHBoxLayout(p.range_row);times.setContentsMargins(0,0,0,0)
    p.range_start=QLineEdit();p.range_start.setPlaceholderText(tr('Início HH:MM:SS'));p.range_start.setMinimumWidth(0)
    p.range_end=QLineEdit();p.range_end.setPlaceholderText(tr('Fim HH:MM:SS'));p.range_end.setMinimumWidth(0)
    for widget in (p.range_start,p.range_end):widget.setProperty('compact',True);widget.setFixedHeight(32);times.addWidget(widget,1)
    layout.addWidget(p.range_row);p.range_row.hide()
    p.range_enabled.toggled.connect(p.range_row.setVisible)
    p.advanced_available=label('','muted');layout.addWidget(p.advanced_available)
    form.addWidget(box)
    p.speaker_box=QWidget();p.speaker_box.setMinimumWidth(0);speakers=QVBoxLayout(p.speaker_box);speakers.setContentsMargins(0,0,0,0);speakers.setSpacing(6)
    speakers.addWidget(label(tr('Participantes detectados'),'fieldLabel'))
    p.speaker_select=ComboBox();p.speaker_select.setMinimumWidth(0);p.speaker_select.setProperty('i18n_native_names',True)
    p.speaker_select.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);p.speaker_select.setFixedHeight(34);speakers.addWidget(p.speaker_select)
    p.speaker_select.setStyleSheet('QComboBox{padding:4px 26px 4px 8px;font-size:13px;}')
    view=p.speaker_select.view();view.setWordWrap(True);view.setTextElideMode(Qt.TextElideMode.ElideNone);view.setUniformItemSizes(False);view.setItemDelegate(ParticipantDelegate(view))
    p.participant_name=label('','muted');p.participant_name.setWordWrap(True);p.participant_name.setProperty('i18n_verbatim',True);speakers.addWidget(p.participant_name)
    p.participant_name.setTextFormat(Qt.TextFormat.PlainText)
    p.participant_name.setStyleSheet('font-size:13px;');p.participant_name.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
    p.participant_name.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    p.speaker_select.currentTextChanged.connect(p.speaker_select.setToolTip)
    p.speaker_select.currentTextChanged.connect(p.participant_name.setText)
    p.speaker_select.currentTextChanged.connect(lambda text:p.participant_name.setVisible(p.speaker_select.fontMetrics().horizontalAdvance(text)>max(20,p.speaker_select.width()-38)))
    p.participant_actions=actions=QGridLayout();actions.setSpacing(4);speakers.addLayout(actions)
    p.rename_button=compact(button(tr('Renomear'),'file',p.rename_speaker),30)
    p.merge_button=compact(button(tr('Unir locutores'),'repeat',p.merge_speakers),30)
    p.undo_button=compact(button(tr('Desfazer revisão'),'repeat',p.undo_review),30)
    actions.addWidget(p.rename_button,0,0);actions.addWidget(p.merge_button,0,1)
    form.addWidget(p.speaker_box);p.speaker_box.hide()
    outer.addWidget(p.undo_button);p.undo_button.hide()
    for control in (p.identify_speakers,p.include_timecodes):control.toggled.connect(p.advanced_options_changed)


def build_result(p,text):
    p.copy_options=QWidget();options=QHBoxLayout(p.copy_options);options.setContentsMargins(0,0,0,0)
    p.view_speakers=QCheckBox(tr('Locutores no texto'));p.view_timecodes=QCheckBox(tr('Timecodes no texto'))
    options.addWidget(p.view_speakers);options.addWidget(p.view_timecodes);options.addStretch(1)
    text.addWidget(p.copy_options);p.copy_options.hide()
    for control in (p.view_speakers,p.view_timecodes):control.toggled.connect(p.render_project)
    p.review_toolbar=QWidget();grid=QGridLayout(p.review_toolbar);grid.setContentsMargins(0,0,0,0);grid.setSpacing(4)
    p.open_result_button=compact(button(tr('Abrir resultado'),'folder',p.open_project),30)
    p.save_result_button=compact(button(tr('Salvar alterações'),'file',p.save_project),30)
    p.correct_button=compact(button(tr('Corrigir fala'),'file',p.correct_speaker),30)
    p.export_result_button=compact(button(tr('Exportar resultado'),'file',p.export_project),30)
    grid.setColumnStretch(0,1);grid.setColumnStretch(1,1)
    for index,control in enumerate((p.open_result_button,p.correct_button,p.save_result_button,p.export_result_button)):
        control.setFixedHeight(34);control.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        grid.addWidget(control,index//2,index%2)
    text.addWidget(p.review_toolbar)


class AdvancedControls(ReviewControls):
    def init_advanced(self):
        self.project=None;self.project_path=None;self.block_segments=[];self.sample_process=None
        self.init_review()
        self.advanced_options_changed();self.lock_advanced(False)

    def advanced_options_changed(self,*args):
        enabled=self.identify_speakers.isChecked() or self.include_timecodes.isChecked()
        self.expected_speakers.setEnabled(self.identify_speakers.isChecked() and not self.busy())
        self.range_enabled.setEnabled(enabled and not self.busy())
        if enabled:
            try:
                from .advanced_runtime import configuration
                configuration();self.advanced_available.setText(tr('Recursos avançados disponíveis localmente.'))
            except (OSError,ValueError,KeyError):self.advanced_available.setText(tr('Recursos avançados indisponíveis. A transcrição simples continua disponível.'))
        else:self.advanced_available.setText(tr('Transcrição simples. Recursos avançados são opcionais.'))
        self.advanced_available.setVisible(enabled and self.advanced_available.text()==tr('Recursos avançados indisponíveis. A transcrição simples continua disponível.'))
        self.update_layout_size()

    def advanced_settings(self):
        from .advanced_runtime import parse_time
        start=parse_time(self.range_start.text()) or 0 if self.range_enabled.isChecked() else 0
        end=parse_time(self.range_end.text()) if self.range_enabled.isChecked() else None
        if end is not None and end<=start:raise ValueError(tr('Intervalo do trecho inválido.'))
        return dict(speakers=self.identify_speakers.isChecked(),timecodes=self.include_timecodes.isChecked(),
            speakers_expected=self.expected_speakers.value(),start=start,end=end)

    def lock_advanced(self,busy):
        for control in (self.identify_speakers,self.include_timecodes,self.expected_speakers,self.range_enabled,self.range_start,self.range_end,self.open_result_button):control.setEnabled(not busy)
        for control in (self.speaker_select,self.rename_button,self.listen_button,self.merge_button,self.undo_button,
                        self.correct_button,self.save_result_button,self.export_result_button):control.setEnabled(bool(self.project) and not busy)
        self.expected_speakers.setEnabled(self.identify_speakers.isChecked() and not busy)
        self.range_enabled.setEnabled((self.identify_speakers.isChecked() or self.include_timecodes.isChecked()) and not busy)
        editable=bool(self.active_range or len(self.review_ids)==1)
        self.revision_text.setReadOnly(busy or not editable)
        self.apply_text_button.setEnabled(bool(self.project) and editable and not busy)
        self.utterance_select.setEnabled(bool(self.project) and not busy)
        context=self.review_player.context
        self.listen_button.setEnabled(bool(self.project) and not busy and self.review_player.selection_playable and bool(context and context['audio'].is_file()) and self.review_player.process is None)

    def reset_project(self):
        self.reset_review()
        self.project=None;self.project_path=None;self.block_segments=[];self.speaker_box.hide();self.copy_options.hide()
        self.undo_button.hide()
        self.lock_advanced(self.busy())

    def load_project(self,path):
        value=project_data.load(path)
        if not self.project or self.project['id']!=value['id']:self.reset_review()
        self.project=value;self.project_path=Path(path)
        self.view_speakers.setChecked(bool(value['options'].get('speakers')))
        self.view_speakers.setEnabled(bool(value['document']['speakers']))
        self.view_timecodes.setChecked(bool(value['options'].get('timecodes')))
        self.copy_options.show();self.render_project();self.lock_advanced(self.busy())
        self.folder_button.setEnabled(True);self.paths=[str(path)];self.preview.show()
        self.view_timecodes.setToolTip(tr('No modo simples, os tempos vêm do reconhecimento; não há alinhamento adicional.') if not value['options'].get('speakers') and value['document']['metadata'].get('timing_method') else '')
        if not self.busy():
            from .status_palette import colorize
            self.started=0;self.eta=None;self.timing.hide()
            for bar in (self.audio,self.transcription):bar.setRange(0,100);bar.setValue(100);colorize(bar,'completed')
            self.ring_value=100;self.progress_stage=self.transcription;self.update_progress_values()

    def render_project(self,*args):
        if not getattr(self,'project',None):return
        self.render_review()
        previous=self.speaker_select.currentData();self.speaker_select.clear()
        for identifier in project_data.active_speakers(self.project):self.speaker_select.addItem(project_data.name(self.project,identifier,tr),identifier)
        self.speaker_select.setCurrentIndex(max(0,self.speaker_select.findData(previous)))
        self.speaker_box.setVisible(bool(self.project['document']['speakers']))
        self.advanced_fold.setText(tr('Locutores e timecodes')+' ('+str(len(project_data.active_speakers(self.project)))+')')
        self.undo_button.setEnabled(bool(self.project['history']) and not self.busy())
        self.undo_button.setVisible(bool(self.project['history']))
        self.update_layout_size()

    def review_change(self):
        self.render_project();self.status.setText(tr('Revisão aplicada. Salve as alterações.'))

    def rename_speaker(self):
        identifier=self.speaker_select.currentData()
        if not self.project or not identifier:return
        text,ok=QInputDialog.getText(self,tr('Renomear'),tr('Nome do participante'),text=project_data.name(self.project,identifier,tr))
        if ok and text.strip():project_data.rename(self.project,identifier,text);self.review_change()

    def merge_speakers(self):
        source=self.speaker_select.currentData()
        if not self.project or not source:return
        candidates=[key for key in project_data.active_speakers(self.project) if key!=source]
        if not candidates:self.status.setText(tr('Não há outro locutor para unir.'));return
        choices=[project_data.name(self.project,key,tr)+' ['+key+']' for key in candidates]
        text,ok=QInputDialog.getItem(self,tr('Unir locutores'),tr('Unir ao participante'),choices,0,False)
        if ok:project_data.merge(self.project,source,candidates[choices.index(text)]);self.review_change()

    def correct_speaker(self):
        if not self.project:return
        if self.active_range:self.revision_text.setFocus();return
        identifiers=list(self.review_ids)
        if not identifiers:return
        if not self.project['document']['speakers']:
            self.focus_identifiers(identifiers);self.revision_text.setFocus();return
        if len(identifiers)>1:
            by_id={row['id']:row for row in self.project['document']['segments']}
            descriptions=[tr('Todas as falas do parágrafo')]+[
                project_data.timestamp(by_id[key]['start'],True)+' · '+project_data.text_for(self.project,by_id[key])[:90] for key in identifiers]
            choice,ok=QInputDialog.getItem(self,tr('Corrigir fala'),tr('Fala a corrigir'),descriptions,0,False)
            if not ok:return
            index=descriptions.index(choice)
            if index:identifiers=[identifiers[index-1]]
        self.focus_identifiers(identifiers)
        candidates=[None]+project_data.active_speakers(self.project)
        choices=[tr('Locutor indefinido')]+[project_data.name(self.project,key,tr)+' ['+key+']' for key in candidates[1:]]
        text,ok=QInputDialog.getItem(self,tr('Corrigir fala'),tr('Locutor desta fala'),choices,0,False)
        if ok:project_data.assign(self.project,identifiers,candidates[choices.index(text)]);self.review_change()

    def undo_review(self):
        if self.project and project_data.undo(self.project):self.review_change()

    def save_project(self):
        if not self.project:return
        try:
            self.commit_review_drafts()
            project_data.save(self.project,self.project_path);self.status.setText(tr('Resultado salvo com as revisões.'))
        except (OSError,ValueError) as exc:self.status.setText(message(str(exc)))

    def open_project(self):
        path,_=QFileDialog.getOpenFileName(self,tr('Abrir resultado'),str(data_dir()/'transcription/projects'),'JSON (*.json)')
        if not path:return
        try:self.load_project(path);self.status.setText(tr('Resultado aberto sem reprocessamento.'))
        except (OSError,ValueError,KeyError,TypeError) as exc:self.status.setText(tr('Não foi possível abrir este resultado.'))

    def export_project(self):
        if not self.project:return
        path,selected=QFileDialog.getSaveFileName(self,tr('Exportar resultado'),str(Path(self.destination.text())/'Transcrição revisada.txt'),
            'TXT (*.txt);;SRT (*.srt);;VTT (*.vtt);;JSON (*.json)')
        if not path:return
        kind=selected.split(' ',1)[0].lower()
        target=Path(path)
        if target.suffix.lower()!='.'+kind:target=Path(str(target)+'.'+kind)
        try:
            self.commit_review_drafts()
            project_data.export(self.project,target,kind,self.view_speakers.isChecked(),self.view_timecodes.isChecked(),tr)
            self.paths.append(str(target));self.status.setText(tr('Resultado exportado.'))
        except (OSError,ValueError) as exc:self.status.setText(message(str(exc)))

    def listen_speaker(self):
        self.listen_selected()
