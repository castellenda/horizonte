"""Compact advanced controls added to the existing transcription columns."""
import json
import uuid
from pathlib import Path
from PySide6.QtCore import QProcess,QUrl,Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QCheckBox,QSpinBox,
    QLineEdit,QFileDialog,QInputDialog,QLabel,QSizePolicy)
from .interface import button,compact,label
from .selectors import ComboBox
from .i18n import tr,message
from .paths import data_dir,media_tools
from . import transcription_project as project_data


def build_options(p,form):
    box=QWidget();box.setMinimumWidth(0);layout=QVBoxLayout(box);layout.setContentsMargins(0,0,0,0);layout.setSpacing(7)
    layout.addWidget(label(tr('Locutores e timecodes'),'title'))
    p.identify_speakers=QCheckBox(tr('Identificar locutores'));p.include_timecodes=QCheckBox(tr('Incluir timecodes'))
    layout.addWidget(p.identify_speakers);layout.addWidget(p.include_timecodes)
    row=QHBoxLayout();row.addWidget(label(tr('Locutores esperados'),'muted'),1)
    p.expected_speakers=QSpinBox();p.expected_speakers.setRange(0,99);p.expected_speakers.setSpecialValueText(tr('Automático'));p.expected_speakers.setMaximumWidth(130)
    p.expected_speakers.setFixedHeight(32)
    p.expected_speakers.setStyleSheet('QSpinBox{background:#0D1720;color:#E8F1FA;border:1px solid #344E60;border-radius:6px;padding:4px 18px 4px 8px;}QSpinBox:disabled{color:#667382;}')
    row.addWidget(p.expected_speakers);layout.addLayout(row)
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
    actions=QGridLayout();speakers.addLayout(actions)
    p.rename_button=compact(button(tr('Renomear'),'file',p.rename_speaker),30)
    p.listen_button=compact(button(tr('Ouvir trecho'),'play',p.listen_speaker),30)
    p.merge_button=compact(button(tr('Unir locutores'),'repeat',p.merge_speakers),30)
    p.undo_button=compact(button(tr('Desfazer revisão'),'repeat',p.undo_review),30)
    for index,control in enumerate((p.rename_button,p.listen_button,p.merge_button,p.undo_button)):actions.addWidget(control,index//2,index%2)
    form.addWidget(p.speaker_box);p.speaker_box.hide()
    for control in (p.identify_speakers,p.include_timecodes):control.toggled.connect(p.advanced_options_changed)


def build_result(p,text):
    p.copy_options=QWidget();options=QHBoxLayout(p.copy_options);options.setContentsMargins(0,0,0,0)
    p.view_speakers=QCheckBox(tr('Locutores no texto'));p.view_timecodes=QCheckBox(tr('Timecodes no texto'))
    options.addWidget(p.view_speakers);options.addWidget(p.view_timecodes);options.addStretch(1)
    text.addWidget(p.copy_options);p.copy_options.hide()
    for control in (p.view_speakers,p.view_timecodes):control.toggled.connect(p.render_project)
    p.review_toolbar=QWidget();grid=QGridLayout(p.review_toolbar);grid.setContentsMargins(0,0,0,0)
    p.open_result_button=compact(button(tr('Abrir resultado'),'folder',p.open_project),30)
    p.save_result_button=compact(button(tr('Salvar alterações'),'file',p.save_project),30)
    p.correct_button=compact(button(tr('Corrigir fala'),'file',p.correct_speaker),30)
    p.export_result_button=compact(button(tr('Exportar resultado'),'file',p.export_project),30)
    for index,control in enumerate((p.open_result_button,p.save_result_button,p.correct_button,p.export_result_button)):grid.addWidget(control,index//2,index%2)
    text.addWidget(p.review_toolbar)


class AdvancedControls:
    def init_advanced(self):
        self.project=None;self.project_path=None;self.block_segments=[];self.sample_process=None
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

    def reset_project(self):
        self.project=None;self.project_path=None;self.block_segments=[];self.speaker_box.hide();self.copy_options.hide()
        self.lock_advanced(self.busy())

    def load_project(self,path):
        value=project_data.load(path)
        self.project=value;self.project_path=Path(path)
        self.view_speakers.setChecked(bool(value['options'].get('speakers')))
        self.view_timecodes.setChecked(bool(value['options'].get('timecodes')))
        self.copy_options.show();self.render_project();self.lock_advanced(self.busy())
        self.folder_button.setEnabled(True);self.paths=[str(path)];self.preview.show()

    def render_project(self,*args):
        if not getattr(self,'project',None):return
        text,self.block_segments=project_data.render(self.project,self.view_speakers.isChecked(),self.view_timecodes.isChecked(),tr)
        self.preview.setPlainText(text)
        previous=self.speaker_select.currentData();self.speaker_select.clear()
        for identifier in project_data.active_speakers(self.project):self.speaker_select.addItem(project_data.name(self.project,identifier,tr),identifier)
        self.speaker_select.setCurrentIndex(max(0,self.speaker_select.findData(previous)))
        self.speaker_box.setVisible(bool(self.project['document']['speakers']))
        self.undo_button.setEnabled(bool(self.project['history']) and not self.busy())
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
        block=self.preview.textCursor().blockNumber()
        if block>=len(self.block_segments):return
        identifiers=self.block_segments[block]
        if len(identifiers)>1:
            by_id={row['id']:row for row in self.project['document']['segments']}
            descriptions=[tr('Todas as falas do parágrafo')]+[
                project_data.timestamp(by_id[key]['start'],True)+' · '+by_id[key]['text'][:90] for key in identifiers]
            choice,ok=QInputDialog.getItem(self,tr('Corrigir fala'),tr('Fala a corrigir'),descriptions,0,False)
            if not ok:return
            index=descriptions.index(choice)
            if index:identifiers=[identifiers[index-1]]
        candidates=[None]+project_data.active_speakers(self.project)
        choices=[tr('Locutor indefinido')]+[project_data.name(self.project,key,tr)+' ['+key+']' for key in candidates[1:]]
        text,ok=QInputDialog.getItem(self,tr('Corrigir fala'),tr('Locutor desta fala'),choices,0,False)
        if ok:project_data.assign(self.project,identifiers,candidates[choices.index(text)]);self.review_change()

    def undo_review(self):
        if self.project and project_data.undo(self.project):self.review_change()

    def save_project(self):
        if not self.project:return
        try:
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
            project_data.export(self.project,target,kind,self.view_speakers.isChecked(),self.view_timecodes.isChecked(),tr)
            self.paths.append(str(target));self.status.setText(tr('Resultado exportado.'))
        except (OSError,ValueError) as exc:self.status.setText(message(str(exc)))

    def listen_speaker(self):
        if not self.project or self.sample_process:return
        segment=project_data.sample(self.project,self.speaker_select.currentData())
        if not segment:self.status.setText(tr('Nenhum trecho representativo disponível.'));return
        source=self.project['source'];audio=Path(source.get('sample_audio') or '')
        offset=source.get('sample_audio_offset',0)
        if not audio.is_file():audio=Path(source.get('file') or '');offset=0
        if not audio.is_file():self.status.setText(tr('Áudio de origem indisponível para ouvir.'));return
        destination=data_dir()/'transcription/samples';destination.mkdir(parents=True,exist_ok=True)
        target=destination/(uuid.uuid4().hex+'.wav')
        process=QProcess(self);self.sample_process=process;self.listen_button.setEnabled(False)
        def finished(code,*args):
            self.sample_process=None;process.deleteLater();self.listen_button.setEnabled(True)
            if code or not target.is_file() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(target))):
                self.status.setText(tr('Não foi possível reproduzir o trecho.'))
        process.finished.connect(finished)
        process.start(media_tools()[0],['-nostdin','-v','error','-n','-ss',str(max(0,segment['start']-offset)),
            '-i',str(audio),'-t',str(min(8,segment['end']-segment['start'])),'-vn','-ac','1','-ar','16000',str(target)])
