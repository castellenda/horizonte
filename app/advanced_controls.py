"""Compact advanced controls added to the existing transcription columns."""
from .theme import C, qss
from pathlib import Path
from PySide6.QtCore import Qt,QSize,QRect,QSignalBlocker
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QCheckBox,
    QLineEdit,QScrollArea,QFileDialog,QInputDialog,QSizePolicy,QStyledItemDelegate,QToolButton,QFrame)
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
        for count in range(1,5):self.addItem('',count)
        self.retranslate()
    def value(self):return self.currentData()
    def setValue(self,value):self.setCurrentIndex(self.findData(int(value) if int(value) in range(5) else 0))
    def retranslate(self):
        from .i18n import locale
        if getattr(self,'_locale',None)==locale():return
        self._locale=locale()
        self.setItemText(0,tr('Automático'))
        for count in range(1,5):self.setItemText(count,tr('1 locutor') if count==1 else tr('{count} locutores').format(count=count))


from .partial_download_ui import IntervalBar


class ClipBar(IntervalBar):
    """Where the clip falls inside the analyzed media; r6: handles can be dragged."""
    def __init__(self,page):
        super().__init__();self.page=page;self.setMinimumWidth(60)
    def total(self):
        try:return float((getattr(self.page,'metadata_event',None) or {}).get('duration') or 0)
        except (TypeError,ValueError):return 0
    def values(self):
        from .advanced_runtime import parse_time
        try:
            start=parse_time(self.page.range_start.text()) or 0;end=parse_time(self.page.range_end.text())
        except (ValueError,TypeError):return None
        return None if end is None else (start,end)
    def write(self,start,end):
        from .partial_download import timestamp
        self.page.range_start.setText(timestamp(start));self.page.range_end.setText(timestamp(end))


def build_options(p,form):
    outer=form
    p.advanced_fold=QToolButton();p.advanced_fold.setText(tr('Locutores e timecodes'));p.advanced_fold.setCheckable(True)
    p.advanced_fold.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon);p.advanced_fold.setArrowType(Qt.ArrowType.DownArrow)
    # r3: always visible (no fold); the fold object stays for compatibility.
    p.advanced_fold.blockSignals(True);p.advanced_fold.setChecked(True);p.advanced_fold.blockSignals(False);p.advanced_fold.hide()
    p.advanced_heading=label(tr('Locutores e timecodes'),'sectionLabel');outer.addSpacing(6);outer.addWidget(p.advanced_heading)
    # v1.0.4: a thin divider replaces the extra heading inside the Ajustes card (object kept for compatibility).
    p.advanced_heading.hide();p.advanced_divider=QFrame();p.advanced_divider.setObjectName('separator');p.advanced_divider.setFixedHeight(1);outer.addWidget(p.advanced_divider)
    p.advanced_group=QWidget();p.advanced_group.setMinimumWidth(0);form=QVBoxLayout(p.advanced_group);form.setContentsMargins(0,0,0,0);form.setSpacing(5);form.setAlignment(Qt.AlignmentFlag.AlignTop)
    outer.addWidget(p.advanced_group)
    p.advanced_fold.toggled.connect(p.advanced_group.setVisible)
    p.advanced_fold.toggled.connect(lambda shown:p.advanced_fold.setArrowType(Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow))
    p.advanced_fold.toggled.connect(p.update_layout_size)
    box=QWidget();box.setMinimumWidth(0);layout=QVBoxLayout(box);layout.setContentsMargins(0,0,0,0);layout.setSpacing(4)
    from .switch import Switch
    p.identify_speakers=Switch(tr('Identificar locutores'));p.include_timecodes=Switch(tr('Incluir timecodes'))
    layout.addWidget(p.identify_speakers)
    row=QHBoxLayout();heading=label(tr('Locutores esperados'),'muted');heading.setWordWrap(True)
    row.addWidget(heading,1)
    p.expected_speakers=SpeakerCount();p.expected_speakers.setMinimumWidth(110);p.expected_speakers.setMaximumWidth(150)
    p.expected_speakers.setFixedHeight(28)
    p.expected_speakers.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
    p.expected_speakers.setStyleSheet(qss('QComboBox{padding:4px 24px 4px 8px;font-size:12px;}'))
    row.addWidget(p.expected_speakers,1);layout.addLayout(row)
    # r6 revisão: "Incluir timecodes" left the setup - every transcription keeps timestamps internally
    # (segments always; per word when the advanced engine runs). Showing them is the
    # "Timecodes no texto" option of the result. The object stays, hidden, for compatibility.
    p.include_timecodes.setParent(box);p.include_timecodes.hide()
    p.range_enabled=Switch(tr('Processar trecho selecionado'));layout.addWidget(p.range_enabled)
    # r3: same clip controls as Baixar — Início / Fim, duration and a bar over the media.
    from PySide6.QtWidgets import QLabel as _QLabel
    p.range_row=QWidget();clip=QVBoxLayout(p.range_row);clip.setContentsMargins(0,2,0,0);clip.setSpacing(6)
    times=QHBoxLayout();times.setSpacing(6);clip.addLayout(times)
    from .partial_download_ui import TimecodeEdit
    p.range_start=TimecodeEdit('');p.range_end=TimecodeEdit('')  # r6: same field as Baixar (HH:MM:SS, never cut)
    for title,widget in ((tr('Início'),p.range_start),(tr('Fim'),p.range_end)):
        caption=_QLabel(title);caption.setObjectName('muted');times.addWidget(caption)
        times.addWidget(widget)
    times.addStretch(1)
    p.range_duration=label('','muted');p.range_duration.setWordWrap(False);clip.addWidget(p.range_duration)
    p.range_bar=ClipBar(p);clip.addWidget(p.range_bar)
    def refresh_clip(*unused):
        from .advanced_runtime import parse_time
        from .presentation import duration_label
        try:
            total=(getattr(p,'metadata_event',None) or {}).get('duration')
            if p.range_enabled.isChecked() and not p.range_end.text().strip() and not total:
                # r6: no duration yet - wait for it instead of calling the interval invalid
                p.range_duration.setText(tr('Aguardando a duração da mídia para sugerir o trecho…'));p.range_bar.update();return
            start=parse_time(p.range_start.text()) or 0;end=parse_time(p.range_end.text())
            if end is None or end<=start:p.range_duration.setText(tr('Intervalo inválido'))
            elif total and end>total+.5:p.range_duration.setText(tr('O fim passa da duração da mídia'))
            else:p.range_duration.setText(tr('Duração: ')+duration_label(end-start))
        except ValueError as exc:p.range_duration.setText(str(exc))
        p.range_bar.update()
    p.refresh_clip=refresh_clip
    for widget in (p.range_start,p.range_end):widget.textChanged.connect(refresh_clip)
    refresh_clip()
    layout.addWidget(p.range_row);p.range_row.hide()
    p.range_enabled.toggled.connect(p.range_row.setVisible)
    p.range_enabled.toggled.connect(lambda on:on and default_range(p))
    p.range_enabled.toggled.connect(p.advanced_options_changed)
    p.advanced_available=label('','muted');layout.addWidget(p.advanced_available)
    form.addWidget(box)
    p.speaker_box=QWidget();p.speaker_box.setMinimumWidth(0);speakers=QVBoxLayout(p.speaker_box);speakers.setContentsMargins(0,0,0,0);speakers.setSpacing(6)
    speakers.setAlignment(Qt.AlignmentFlag.AlignTop)
    p.speaker_box.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Maximum)
    speakers.addWidget(label(tr('Participantes detectados'),'fieldLabel'))
    # Retain the internal selector contract for assignment/legacy merge tools,
    # but expose only stable-ID inline name fields in this card.
    p.speaker_select=ComboBox(p.speaker_box);p.speaker_select.setProperty('i18n_native_names',True);p.speaker_select.hide()
    p.participant_fields={};p.participant_grid=QGridLayout();p.participant_grid.setContentsMargins(0,0,0,0);p.participant_grid.setSpacing(6)
    p.participant_content=QWidget();p.participant_content.setLayout(p.participant_grid)
    p.participant_scroll=QScrollArea();p.participant_scroll.setWidgetResizable(True);p.participant_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
    p.participant_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);p.participant_scroll.setMinimumWidth(0);p.participant_scroll.setWidget(p.participant_content);speakers.addWidget(p.participant_scroll)
    p.rename_button=compact(button(tr('Renomear'),'file',p.rename_speaker),30);p.rename_button.setParent(p.speaker_box);p.rename_button.hide()
    p.merge_button=compact(button(tr('Unir locutores'),'repeat',p.merge_speakers),30);p.merge_button.setParent(p.speaker_box);p.merge_button.hide()
    p.undo_button=compact(button(tr('Desfazer revisão'),'undo',p.undo_review),30)
    form.addWidget(p.speaker_box);p.speaker_box.hide()
    outer.addWidget(p.undo_button);p.undo_button.hide()
    for control in (p.identify_speakers,p.include_timecodes):control.toggled.connect(p.advanced_options_changed)


DEFAULT_RANGE=30


def default_range(p,force=False):
    """r6: turning "Processar trecho selecionado" on proposes a valid interval: the current
    selection when there is one, otherwise the first 30 s (or the whole media if shorter).
    Without a known duration the fields wait (no invented interval, no premature error)."""
    from .advanced_runtime import parse_time
    from .partial_download import timestamp
    import math
    try:
        start=parse_time(p.range_start.text());end=parse_time(p.range_end.text())
        if not force and start is not None and end is not None and end>start:p.refresh_clip();return
    except ValueError:pass
    total=float((getattr(p,'metadata_event',None) or {}).get('duration') or 0)
    selection=None
    try:
        exact=getattr(p,'clip_exact',None)
        if exact and getattr(p,'project',None):selection=exact
    except Exception:selection=None
    if selection and (not total or selection[1]<=total+.5):
        a,b=math.floor(selection[0]),math.ceil(selection[1])
    elif total>0:
        a,b=0,int(min(DEFAULT_RANGE,math.floor(total))) or 1
    else:
        p.range_start.setText(timestamp(0));p.range_end.setText('');p.refresh_clip();return
    if total:b=min(b,int(math.ceil(total)))
    if b<=a:b=a+1
    p.range_start.setText(timestamp(a));p.range_end.setText(timestamp(b));p.refresh_clip()


def build_result(p,text):
    p.copy_options=QWidget();options=QHBoxLayout(p.copy_options);options.setContentsMargins(0,0,0,0)
    p.view_speakers=QCheckBox(tr('Locutores no texto'));p.view_timecodes=QCheckBox(tr('Timecodes no texto'))
    options.addWidget(p.view_speakers);options.addWidget(p.view_timecodes);options.addStretch(1)
    text.addWidget(p.copy_options);p.copy_options.hide()
    for control in (p.view_speakers,p.view_timecodes):control.toggled.connect(p.render_project)
    p.review_toolbar=QWidget();grid=QGridLayout(p.review_toolbar);grid.setContentsMargins(0,0,0,0);grid.setSpacing(4)
    p.open_result_button=compact(button(tr('Abrir pasta'),'folder',p.open_folder),34)
    p.save_result_button=compact(button(tr('Salvar alterações'),'file',p.save_project),34)
    p.export_result_button=compact(button(tr('Exportar'),'file',p.export_project),34)
    p.result_actions_grid=grid
    for index,control in enumerate((p.open_result_button,p.save_result_button,p.export_result_button)):
        control.setMinimumWidth(0);control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        grid.addWidget(control,0,index);grid.setColumnStretch(index,1)
    text.addWidget(p.review_toolbar)


class AdvancedControls(ReviewControls):
    def init_advanced(self):
        self.project=None;self.project_path=None;self.block_segments=[];self.sample_process=None
        self.init_review()
        self.advanced_options_changed();self.lock_advanced(False)

    def advanced_requested(self):
        """Word-level engine: speaker identification or a selected interval (r6)."""
        return self.identify_speakers.isChecked() or self.range_enabled.isChecked()

    def advanced_options_changed(self,*args):
        enabled=self.advanced_requested()
        self.expected_speakers.setEnabled(self.identify_speakers.isChecked() and not self.busy())
        self.range_enabled.setEnabled(not self.busy())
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
        return dict(speakers=self.identify_speakers.isChecked(),timecodes=True,  # r6: always kept internally
            speakers_expected=self.expected_speakers.value(),start=start,end=end)

    def lock_advanced(self,busy):
        for control in (self.identify_speakers,self.include_timecodes,self.expected_speakers,self.range_enabled,self.range_start,self.range_end,self.reopen_button):control.setEnabled(not busy)
        for control in (self.speaker_select,self.rename_button,self.listen_button,self.merge_button,self.undo_button,
                        self.open_result_button,self.save_result_button,self.export_result_button):control.setEnabled(bool(self.project) and not busy)
        for field in self.participant_fields.values():field.setEnabled(bool(self.project) and not busy)
        self.expected_speakers.setEnabled(self.identify_speakers.isChecked() and not busy)
        self.range_enabled.setEnabled(not busy)
        self.update_correction_state()
        self.utterance_select.setEnabled(bool(self.project) and not busy)
        context=self.review_player.context
        self.listen_button.setEnabled(bool(self.project) and not busy and self.review_player.selection_playable and bool(context and context['audio'].is_file()) and self.review_player.process is None)

    def reset_project(self):
        self.reset_review()
        self.project=None;self.project_path=None;self.block_segments=[];self.speaker_box.hide();self.copy_options.hide()
        self.undo_button.hide()
        self.lock_advanced(self.busy())

    def load_project(self,path):
        if hasattr(self,'hero'):
            from .transcription_hero import leave
            leave(self,animate=False)  # a project opens straight on its text
        value=project_data.load(path)
        if not self.project or self.project['id']!=value['id']:
            self.reset_review()
            for field in self.participant_fields.values():field.setModified(False)
        self.project=value;self.project_path=Path(path)
        self.view_speakers.setChecked(bool(value['options'].get('speakers')))
        self.view_speakers.setEnabled(bool(value['document']['speakers']))
        self.view_timecodes.setChecked(bool(value['options'].get('timecodes')))
        self.copy_options.show();self.render_project();self.lock_advanced(self.busy())
        from PySide6.QtCore import QTimer as _QTimer
        _QTimer.singleShot(0,self.update_layout_size)  # r3: show the Configurações tab/cards for the loaded result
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
        self.refresh_participants()
        self.speaker_box.setVisible(bool(self.project['document']['speakers']))
        self.advanced_fold.setText(tr('Locutores e timecodes')+' ('+str(len(project_data.active_speakers(self.project)))+')')
        self.undo_button.setEnabled(bool(self.project['history']) and not self.busy())
        self.undo_button.setVisible(bool(self.project['history']))
        self.update_layout_size()

    def layout_participants(self):
        columns=1  # v1.0.4 (redesign): one speaker per row - color, name (editable), number of speeches
        for field in self.participant_fields.values():field.setFixedHeight(34)
        if getattr(self,'participant_columns',None)==columns:return
        self.participant_columns=columns
        counts=getattr(self,'participant_counts',{})
        for field in self.participant_fields.values():self.participant_grid.removeWidget(field)
        for widget in counts.values():self.participant_grid.removeWidget(widget)
        for n,(key,field) in enumerate(self.participant_fields.items()):
            field.setFixedHeight(34);self.participant_grid.addWidget(field,n,0)
            if key in counts:self.participant_grid.addWidget(counts[key],n,1)
        self.participant_grid.setColumnStretch(0,1);self.participant_grid.setColumnStretch(1,0)
        rows=len(self.participant_fields)
        self.participant_scroll.setFixedHeight(min(5,rows)*40+2)

    def refresh_participants(self):
        identifiers=project_data.active_speakers(self.project)
        for identifier in list(self.participant_fields):
            if identifier not in identifiers:
                field=self.participant_fields.pop(identifier);self.participant_grid.removeWidget(field);field.hide();field.deleteLater()
                count=getattr(self,'participant_counts',{}).pop(identifier,None)
                if count is not None:self.participant_grid.removeWidget(count);count.hide();count.deleteLater()
        for identifier in identifiers:
            name=project_data.name(self.project,identifier,tr)
            if identifier not in self.participant_fields:
                field=QLineEdit();field.setMinimumWidth(0);field.setFixedHeight(34);field.setStyleSheet(qss('QLineEdit{padding:5px 8px;font-size:13px;}'))
                field.setProperty('i18n_verbatim',True);field.setProperty('speaker_id',identifier)
                field.editingFinished.connect(lambda key=identifier:self.confirm_participant(key))
                self.participant_fields[identifier]=field
            field=self.participant_fields[identifier]
            # Keep an unconfirmed edit when another participant is committed.
            if not field.isModified():
                with QSignalBlocker(field):field.setText(name);field.setProperty('confirmed_name',name)
            field.setToolTip(name);field.setAccessibleName(name);field.setEnabled(not self.busy())
            self.style_participant(identifier,field)
        self.participant_columns=None;self.layout_participants()

    def style_participant(self,identifier,field):
        """v1.0.4: speaker row - colored marker, flat editable name, count of speeches on the right."""
        from .transcription_review import COLORS
        try:color=COLORS[(int(identifier.rsplit('_',1)[1])-1)%len(COLORS)]
        except (ValueError,IndexError):color=C('#A8BDD0')
        field.setFixedHeight(34);field.setStyleSheet(qss('QLineEdit{padding:4px 8px 4px 10px;font-size:13px;font-weight:600;border:1px solid transparent;border-left:3px solid '+color+';border-radius:6px;background:transparent;}QLineEdit:hover{border-color:#304B5B;border-left:3px solid '+color+';}QLineEdit:focus{border-color:#55E2AB;border-left:3px solid '+color+';}'))
        counts=self.__dict__.setdefault('participant_counts',{})
        if identifier not in counts:
            counts[identifier]=label('','muted');counts[identifier].setWordWrap(False);counts[identifier].setProperty('i18n_verbatim',True)
        total=sum(1 for row in self.project['document']['segments'] if project_data.effective(self.project,row)==identifier)
        counts[identifier].setText(f"{total} {tr('fala') if total==1 else tr('falas')}")

    def confirm_participant(self,identifier):
        field=self.participant_fields.get(identifier)
        if not field or not self.project or self.busy() or not field.isModified():return
        current=project_data.name(self.project,identifier,tr);text=field.text().strip()
        if text and current==field.property('confirmed_name') and text!=current:
            project_data.rename(self.project,identifier,text);field.setModified(False);self.review_change()
        else:
            with QSignalBlocker(field):field.setText(current);field.setModified(False);field.setProperty('confirmed_name',current)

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
