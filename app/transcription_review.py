"""Contextual review over one text document; original data stays immutable."""
from .theme import C, qss
from pathlib import Path
from PySide6.QtCore import Qt,QSignalBlocker
from PySide6.QtGui import QFont,QColor,QTextCursor,QTextCharFormat,QSyntaxHighlighter
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QTextEdit,QLineEdit,QSizePolicy,QBoxLayout
from .interface import label,button,compact
from .selectors import ComboBox
from .i18n import tr
from . import transcription_project as data
from . import review_selection as ranges
from .review_player import ReviewPlayer
from .paths import data_dir

COLORS=(C('#E98ACF'),C('#E6B65E'),C('#70D2B4'),C('#B9A1E8'),C('#F49B80'))



def phrase_color():
    """The selected line: the accent, transparent enough to keep the text easy to read."""
    from .theme import T
    color=QColor(T('accent'));color.setAlpha(58);return color


def word_color():
    """The word being heard, inside the selected line."""
    from .theme import T
    color=QColor(T('accent'));color.setAlpha(125);return color

class SpeakerHighlighter(QSyntaxHighlighter):
    def __init__(self,document):super().__init__(document);self.headers={};self.gutter=False
    def highlightBlock(self,text):
        for start,length,color,kind in self.headers.get(self.currentBlock().blockNumber(),[]):
            style=QTextCharFormat();style.setFontWeight(500 if kind=='timecode' else 600);style.setFontItalic(kind=='timecode')
            if self.gutter:
                # v1.0.4 (redesign): time and speaker are drawn in the gutter; the inline header stays
                # in the text (copy/export/offsets unchanged) but is rendered tiny and transparent.
                style.setForeground(QColor(0,0,0,0));style.setFontPointSize(7 if kind=='timecode' else 1)
                if kind!='timecode':style.setFontLetterSpacingType(QFont.SpacingType.AbsoluteSpacing);style.setFontLetterSpacing(-0.6)  # the hidden time line doubles as spacing
            else:style.setForeground(QColor(color))
            self.setFormat(start,length,style)


def build_review(p,box):
    p.review_player=ReviewPlayer();box.addWidget(p.review_player)
    p.listen_button=p.review_player.play_button
    box.addWidget(label(tr('Fala selecionada'),'title'))
    p.selection_timecode=label('—','muted');p.selection_timecode.setProperty('i18n_verbatim',True);p.selection_timecode.setStyleSheet(qss('font-size:12px;font-style:italic;color:#62C5E8;'));p.selection_timecode.setTextFormat(Qt.TextFormat.PlainText);box.addWidget(p.selection_timecode)
    p.review_mode=ComboBox();p.review_mode.addItem(tr('Timecode completo'),'full');p.review_mode.addItem(tr('Trecho selecionado'),'selection')
    p.review_mode.setMinimumWidth(0);p.review_mode.setFixedHeight(34);box.addWidget(p.review_mode)
    p.review_mode.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
    p.review_mode.setStyleSheet(qss('QComboBox{padding:4px 24px 4px 8px;font-size:12px;}'))
    p.review_mode.hide() # The text selection is the mode; no redundant selector.
    p.selection_kind=label(tr('Timecode completo'),'muted');p.selection_kind.hide() # Internal selection state, never an extra visible row.
    # Internal utterance data/choice API remains; the redundant button is gone.
    p.utterance_select=ComboBox();p.utterance_select.setProperty('i18n_native_names',True);p.utterance_select.setMinimumWidth(0)
    p.utterance_select.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);p.utterance_select.setFixedHeight(36);box.addWidget(p.utterance_select)
    p.utterance_select.setStyleSheet(qss('QComboBox{padding:5px 24px 5px 8px;font-size:12px;}'));p.utterance_select.hide()
    p.selection_info=label(tr('Clique no texto para localizar uma fala.'),'muted');p.selection_info.setWordWrap(True);p.selection_info.hide()
    p.selection_info.setTextFormat(Qt.TextFormat.PlainText)
    p.selection_speaker=label('','muted');p.selection_speaker.setProperty('i18n_verbatim',True);p.selection_speaker.setTextFormat(Qt.TextFormat.PlainText);box.addWidget(p.selection_speaker)
    p.revision_text=QPlainTextEdit();p.revision_text.setMinimumWidth(0);p.revision_text.setMinimumHeight(80);p.revision_text.setMaximumHeight(150)
    p.revision_text.setPlaceholderText(tr('Texto da fala selecionada'));box.addWidget(p.revision_text)
    p.revision_text.setStyleSheet(qss('QPlainTextEdit{padding:8px;font-size:13px;background:#0D1620;border:1px solid #30465B;}QPlainTextEdit:focus{border-color:#30465B;}'))
    p.apply_text_button=compact(button(tr('Corrigir fala'),'file',p.apply_review_text),34);box.addWidget(p.apply_text_button)
    p.apply_text_button.setToolTip(tr('Selecione palavras para corrigir. Os tempos originais são preservados.'))
    # r6: the permanent hint under "Corrigir fala" was removed (the button's tooltip keeps it).
    box.addWidget(p.selection_info)
    p.revision_text.setMinimumHeight(64);p.revision_text.setMaximumHeight(100)
    p.selection_info.setStyleSheet(qss('font-size:12px;'))
    from .speaker_assignment import build as build_assignment
    build_assignment(p,box)
    from .transcript_clip_ui import build as build_clip
    build_clip(p,box)
    p.utterance_select.currentIndexChanged.connect(p.review_choice)
    p.review_player.positionChanged.connect(p.playback_position)
    p.preview.cursorPositionChanged.connect(p.review_cursor)
    p.preview.selectionChanged.connect(p.review_cursor)
    p.review_mode.currentIndexChanged.connect(p.review_mode_changed)
    p.revision_text.textChanged.connect(p.remember_draft)


class ReviewControls:
    def load_simple_result(self,event):
        rows=[dict(row,id=str(index),speaker_id=None,words=[],candidates=[],ambiguous=False,overlap=False) for index,row in enumerate(event['review_segments'])]
        document=dict(metadata=dict(duration=event['duration'],timecode_reference='original_source',timing_method='ASR segments; not forced alignment'),
            speakers={},segments=rows,diarization=dict(turns=[],exclusive_turns=[]))
        project=data.create(document,event['review_source'],dict(speakers=False,timecodes=False),self.task_id)
        if event.get('paths'):project['output_directory']=str(Path(event['paths'][0]).parent)
        directory=data_dir()/'transcription/projects'/self.task_id;directory.mkdir(parents=True,exist_ok=True)
        path=directory/'project.json'
        if not path.exists():data.atomic(directory/'original.json',document);data.save(project,path)
        self.load_project(path);self.paths=list(event['paths'])+[str(path)]

    def init_review(self):
        self.review_spans=[];self.review_headers=[];self.review_ids=[];self.review_group=[];self.review_drafts={};self.setting_review=False
        self.active_range=None;self.full_edit_range=None;self.range_drafts={}
        self.highlighter=SpeakerHighlighter(self.preview.document());self.review_player.play_button.clicked.disconnect()
        self.review_player.play_button.clicked.connect(self.listen_speaker)
        self.utterance_select.setEnabled(False);self.apply_text_button.setEnabled(False);self.revision_text.setReadOnly(True)

    def render_review(self):
        selected=list(self.review_ids);position=self.preview.textCursor().position()
        self.review_ids=[]
        text,self.review_spans,self.review_headers,self.block_segments=data.render_review(self.project,self.view_speakers.isChecked(),self.view_timecodes.isChecked(),tr)
        self.setting_review=True
        with QSignalBlocker(self.preview):self.preview.setPlainText(text)
        headers={}
        for item in self.review_headers:
            block=self.preview.document().findBlock(item['start']);number=block.blockNumber();color=C('#62C5E8') if item['kind']=='timecode' else C('#A8BDD0')
            if item['speaker_id']:color=COLORS[(int(item['speaker_id'].rsplit('_',1)[1])-1)%len(COLORS)]
            headers.setdefault(number,[]).append((item['start']-block.position(),item['end']-item['start'],color,item['kind']))
        self.highlighter.gutter=hasattr(self.preview,'set_rows')
        self.highlighter.headers=headers;self.highlighter.rehighlight();self.setting_review=False
        if self.highlighter.gutter:self.preview.set_rows(self.gutter_rows())
        self.active_range=None
        if selected:self.focus_identifiers(selected,scroll=False)
        elif self.review_spans:self.focus_identifiers(self.review_spans[0]['group_ids'],scroll=False)
        from .transcript_search import rebuild
        rebuild(self)
        self.preview.setToolTip(tr('Clique em uma fala para revisar e ouvir o trecho correspondente.'))

    def gutter_rows(self):
        """v1.0.4: one gutter entry per displayed speech - start time and speaker (if identified)."""
        from .theme import T
        rows=[];seen=set();speakers=bool(self.project['document'].get('speakers'))
        starts={}
        for span in self.review_spans:
            key=tuple(span['group_ids'])
            if key not in starts:starts[key]=span['start']
        for group in data.groups(self.project):
            key=tuple(group['ids'])
            if key not in starts or key in seen:continue
            seen.add(key);seconds=max(0,group['start'])
            hours,rest=divmod(int(seconds),3600);minutes,secs=divmod(rest,60)
            time=f'{hours}:{minutes:02}:{secs:02}' if hours else f'{minutes}:{secs:02}'   # c036: 0:21 - no leading zeros, no tenths
            name=color=None
            if speakers:
                speaker=None if group['ambiguous'] else group['speaker_id']
                name=data.name(self.project,speaker,tr)
                color=COLORS[(int(speaker.rsplit('_',1)[1])-1)%len(COLORS)] if speaker else T('text_sec')
                if group['overlap']:name+=' ·  '+tr('Sobreposição')
            rows.append(dict(position=starts[key],time=time,name=name,color=color,group_ids=list(group['ids'])))
        return rows

    def copy_prefix(self,cursor):
        """Header text (per the toggles) for a selection that starts inside a speech, after its header."""
        if not cursor.hasSelection():return ''
        start=cursor.selectionStart()
        span=next((s for s in self.review_spans if s['start']<=start<=s['end']),None)
        if span is None:return ''
        heads=[h for h in self.review_headers if h['group_ids']==span['group_ids']]
        if not heads or start<=heads[0]['start']:return ''
        def text(h):
            c=QTextCursor(self.preview.document());c.setPosition(h['start']);c.setPosition(h['end'],QTextCursor.MoveMode.KeepAnchor);return c.selectedText()
        parts=[text(h)+('\n' if h['kind']=='timecode' else ' ') for h in heads]
        return ''.join(parts)

    def reset_review(self):
        self.review_player.close_player();self.review_spans=[];self.review_headers=[];self.review_ids=[];self.review_group=[];self.review_drafts={};self.active_range=None;self.full_edit_range=None;self.range_drafts={}
        self.setting_review=True;self.utterance_select.clear();self.revision_text.clear();self.setting_review=False
        if hasattr(self.preview,'set_rows'):self.preview.set_rows([])
        self.highlighter.headers={};self.search_hits=[];self.search_active=-1;self.review_highlights=[];self.preview.setExtraSelections([]);self.selection_info.setText(tr('Clique no texto para localizar uma fala.'))
        from .transcript_search import present
        present(self)
        self.apply_text_button.setEnabled(False);self.utterance_select.setEnabled(False)
        self.selection_timecode.setText('—');self.selection_speaker.clear();self.assignment_box.hide();self.assignment_state=None;self.assignment_signature=None
        # A newly opened project can have a different (or empty) speaker set.
        # Discard controls bound to the previous project before any reflow.
        for control in self.assignment_buttons.values():
            self.assignment_grid.removeWidget(control);self.assignment_group.removeButton(control);control.hide();control.deleteLater()
        self.assignment_buttons={};self.assignment_pending=None
        self.selection_kind.setText(tr('Timecode completo'))
        if hasattr(self,'clip_box') and self.clip_process is None:
            self.clip_start.clear();self.clip_end.clear();self.clip_status.clear();self.clip_box.hide()

    def show_selection_time(self,start,end,precise=True):
        self.selection_timecode.setText(short_time(start)+' → '+short_time(end) if precise else tr('Timecode indisponível para esta seleção.'))   # c036: 0:21 → 0:30

    def edit_selection(self):
        return self.active_range or self.full_edit_range

    def update_correction_state(self):
        value=self.edit_selection() if self.project else None
        rows={r['id']:r for r in self.project['document']['segments']} if self.project else {}
        valid=bool(value and value['parts'] and all(part['id'] in rows and data.text_for(self.project,rows[part['id']])==part['before'] for part in value['parts']))
        editable=valid and not self.busy()
        self.revision_text.setReadOnly(not editable)
        text=self.revision_text.toPlainText()
        self.apply_text_button.setEnabled(bool(editable and text.strip() and text!=value['text']))
        from .speaker_assignment import refresh
        refresh(self)

    def remember_draft(self):
        if self.setting_review:return
        value=self.edit_selection()
        if value:
            key=tuple((part['id'],part['start'],part['end']) for part in value['parts'])
            text=self.revision_text.toPlainText()
            if text!=value['text']:self.range_drafts[key]=(value,text)
            else:self.range_drafts.pop(key,None)
        self.update_correction_state()

    def review_mode_changed(self,*args):
        if self.setting_review or not self.project:return
        if self.review_mode.currentData()=='full' and self.review_group:self.focus_identifiers(list(self.review_group))
        else:self.review_cursor()

    def full_review_range(self):
        if self.review_group:self.focus_identifiers(list(self.review_group))

    def select_range(self,value):
        if self.active_range==value:return
        self.select_review(value['ids'],next(s['group_ids'] for s in self.review_spans if s['id']==value['ids'][0]),force=True)
        self.active_range=value;self.setting_review=True
        self.review_mode.setCurrentIndex(self.review_mode.findData('selection'))
        key=tuple((part['id'],part['start'],part['end']) for part in value['parts'])
        self.revision_text.setPlainText(self.range_drafts.get(key,(None,value['text']))[1])
        self.setting_review=False
        # r6 fix: a selection without word timings no longer blocks playback - it uses the
        # touched segments' real limits and says so when that is approximate.
        if value['precise']:
            # the first and last words are reliable, so the interval is exact; low-confidence
            # words in the middle do not change it (that warning confused whole-phrase selections)
            note=tr('Tempos alinhados das palavras.')
        elif value.get('approximate'):
            note=tr('Aproximado: sem tempo por palavra, o trecho usa os limites das frases selecionadas.')
        else:note=tr('Tempos das frases selecionadas.')
        self.selection_info.setText(note);self.selection_info.show();self.selection_kind.setText(tr('Trecho selecionado'))
        self.show_selection_time(value['start'],value['end'],not value.get('approximate'))
        self.review_player.set_context(self.project['source'],value['start'],value['end'])
        self.review_player.allow_playback(True);self.update_correction_state()
        self.set_review_highlights([]) # Keep the user's native text selection intact.

    def review_cursor(self):
        if self.setting_review or not self.project or not self.review_spans:return
        cursor=self.preview.textCursor();start,end=cursor.selectionStart(),cursor.selectionEnd()
        if not cursor.hasSelection():
            header=next((h for h in self.review_headers if h['kind']=='timecode' and h['start']<=start<h['end']),None)
            if header:
                with QSignalBlocker(self.review_mode):self.review_mode.setCurrentIndex(self.review_mode.findData('full'))
                self.select_review(list(header['group_ids']),list(header['group_ids']),force=True);return
        if cursor.hasSelection():
            value=ranges.selection(self.project,self.review_spans,start,end)
            if value:self.select_range(value);return
        hits=[s for s in self.review_spans if (s['end']>start and s['start']<end)] if cursor.hasSelection() else []
        if not hits:
            hit=next((s for s in self.review_spans if s['start']<=start<=s['end']),None)
            if hit is None:hit=next((s for s in self.review_spans if s['group_start']<=start<=s['group_end']),self.review_spans[-1])
            hits=[hit]
        # A plain click always means the displayed block. Do not carry the
        # previous drag's selection mode into a new block/internal segment.
        identifiers=list(hits[0]['group_ids'])
        self.select_review(identifiers,hits[0]['group_ids'],force=self.active_range is not None)

    def select_review(self,identifiers,group,force=False):
        if not force and identifiers==self.review_ids and group==self.review_group:return
        self.active_range=None
        self.selection_kind.setText(tr('Timecode completo') if identifiers==group else tr('Fala interna'))
        with QSignalBlocker(self.review_mode):self.review_mode.setCurrentIndex(self.review_mode.findData('full'))
        self.review_ids=list(identifiers);self.review_group=list(group);self.setting_review=True
        self.utterance_select.clear();by_id={row['id']:row for row in self.project['document']['segments']}
        if len(group)>1:self.utterance_select.addItem(tr('Todas as falas do parágrafo'),list(group))
        for identifier in group:
            row=by_id[identifier];text=data.timestamp(row['start'],True)+' · '+data.text_for(self.project,row)
            self.utterance_select.addItem(text,[identifier]);self.utterance_select.setItemData(self.utterance_select.count()-1,text,Qt.ItemDataRole.ToolTipRole)
        index=next((i for i in range(self.utterance_select.count()) if self.utterance_select.itemData(i)==identifiers),0)
        self.utterance_select.setCurrentIndex(index);self.utterance_select.setEnabled(not self.busy())
        rows=[by_id[key] for key in identifiers];start=min(r['start'] for r in rows);end=max(r['end'] for r in rows)
        from .speaker_assignment import color
        labels=[];colors=[]
        for row in rows:
            sid=data.effective(self.project,row);unresolved=row.get('ambiguous') and row['id'] not in self.project['edits']['assignments']
            name=data.name(self.project,sid,tr)
            if unresolved:name=tr('Locutor indefinido')
            labels.append(name);colors.append(color(None if unresolved else sid))
        self.selection_speaker.setText(' / '.join(dict.fromkeys(labels))+(' ['+tr('Sobreposição')+']' if any(r.get('overlap') for r in rows) else ''))
        self.selection_speaker.setStyleSheet(qss('font-size:12px;color:'+(colors[0] if len(set(colors))==1 else C('#A8BDD0'))+';'))
        self.selection_info.setText('')
        self.selection_info.setVisible(bool(self.selection_info.text()))
        self.show_selection_time(start,end)

        self.full_edit_range=ranges.complete(self.project,identifiers)
        key=tuple((part['id'],part['start'],part['end']) for part in self.full_edit_range['parts'])
        content=self.range_drafts.get(key,(None,self.full_edit_range['text']))[1]
        self.revision_text.setPlainText(content)
        self.setting_review=False;self.highlight_identifiers(identifiers)
        self.review_player.set_context(self.project['source'],start,end)
        self.review_player.allow_playback(True);self.update_correction_state()

    def review_choice(self,*args):
        if self.setting_review or not self.project:return
        identifiers=self.utterance_select.currentData()
        if identifiers:self.focus_identifiers(identifiers)

    def highlight_identifiers(self,identifiers):
        selected=[]
        for span in self.review_spans:
            if span['id'] not in identifiers:continue
            choice=QTextEdit.ExtraSelection();cursor=QTextCursor(self.preview.document());cursor.setPosition(span['start']);cursor.setPosition(span['end'],QTextCursor.MoveMode.KeepAnchor)
            choice.cursor=cursor;choice.format.setBackground(phrase_color());selected.append(choice)  # v1.0.6.1: clearer selected line (accent tint)
        self._phrase_highlights=selected;self._follow_word=None
        self.set_review_highlights(selected)

    def focus_identifiers(self,identifiers,scroll=True):
        spans=[s for s in self.review_spans if s['id'] in identifiers]
        if not spans:return
        self.setting_review=True
        with QSignalBlocker(self.review_mode):self.review_mode.setCurrentIndex(self.review_mode.findData('full'))
        cursor=self.preview.textCursor();cursor.setPosition(min(s['start'] for s in spans));cursor.setPosition(max(s['end'] for s in spans),QTextCursor.MoveMode.KeepAnchor)
        if not scroll:cursor.clearSelection()
        self.preview.setTextCursor(cursor);self.setting_review=False
        self.select_review(list(identifiers),spans[0]['group_ids'],force=True);self.highlight_identifiers(identifiers)
        if scroll:
            self.preview.ensureCursorVisible();self.ensureWidgetVisible(self.preview)
            start=min(s['start'] for s in spans)
            self.keep_reading_start(start)
            # r6 (M7): the right-hand panel can change height right after a selection;
            # re-check once the layout settles so the start of the speech stays in view.
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0,lambda start=start:self.keep_reading_start(start))

    def keep_reading_start(self,start):
        """Scroll so the first line of the selected speech is visible (top third)."""
        try:
            cursor=QTextCursor(self.preview.document());cursor.setPosition(start)
            bar=self.preview.verticalScrollBar();height=self.preview.viewport().height()
            # QPlainTextEdit scrolls by lines, so step until the start sits in the upper part.
            for _ in range(200):
                top=self.preview.cursorRect(cursor).top()
                if top<0 and bar.value()>bar.minimum():bar.setValue(bar.value()-1);continue
                if top>height*2//3 and bar.value()<bar.maximum():bar.setValue(bar.value()+1);continue
                break
        except (RuntimeError,ValueError,AttributeError):pass

    def apply_review_text(self):
        self.update_correction_state()
        if not self.apply_text_button.isEnabled():return
        try:
            value=self.edit_selection();ranges.replace(self.project,value,self.revision_text.toPlainText())
            key=tuple((part['id'],part['start'],part['end']) for part in value['parts'])
            self.range_drafts.pop(key,None);self.active_range=None;self.full_edit_range=None
            self.review_change()
        except ValueError as exc:self.status.setText(str(exc))

    def commit_review_drafts(self):
        if not self.project:return
        # Validate and commit as a transaction: conflicting stale ranges never
        # partially overwrite another pending edit or the saved project.
        import copy
        candidate=copy.deepcopy(self.project)
        for value,text in self.range_drafts.values():
            if text!=value['text']:ranges.replace(candidate,value,text)
        by_id={row['id']:row for row in self.project['document']['segments']}
        for identifier,text in self.review_drafts.items():
            if identifier in by_id and text!=data.text_for(self.project,by_id[identifier]) and not text.strip():raise ValueError(tr('Selecione uma fala e informe o texto.'))
        changed=bool(candidate['edits']!=self.project['edits'])
        for identifier,text in self.review_drafts.items():
            if identifier in by_id and text.strip()!=data.text_for(candidate,by_id[identifier]):data.edit_text(candidate,identifier,text);changed=True
        self.project=candidate;self.review_drafts={};self.range_drafts={}
        if changed:self.render_project()

    # ---- r6 revisão: the text follows the audio ----
    MANUAL_PAUSE=4.0  # seconds the follow waits after the user scrolls the text himself

    def playback_position(self,seconds):
        if not self.project:return
        player=self.review_player;context=player.context or {}
        inside=context and context.get('start',0)-.05<=seconds<=context.get('end',0)+.05
        if self.active_range and inside:return  # a free selection stays untouched while its own audio plays
        rows=[r for r in self.project['document']['segments'] if r['start']<=seconds<r['end']]
        if not rows:return
        ids=[r['id'] for r in rows]
        if ids!=getattr(self,'_follow_ids',None):
            self._follow_ids=ids;self.highlight_identifiers(ids)
            if player.playing or not inside:self.follow_scroll(ids)
        self.highlight_word(rows,seconds)

    def follow_scroll(self,identifiers):
        """Keep the spoken phrase near the vertical centre, smoothly; never fight the user."""
        import time
        if time.monotonic()<getattr(self,'_manual_scroll_until',0):return
        spans=[s for s in self.review_spans if s['id'] in identifiers]
        if not spans:return
        cursor=QTextCursor(self.preview.document());cursor.setPosition(min(s['start'] for s in spans))
        bar=self.preview.verticalScrollBar();height=self.preview.viewport().height()
        line=max(1,self.preview.fontMetrics().lineSpacing())
        # QPlainTextEdit scrolls by blocks: put the phrase's block about half a page below the top
        target=max(bar.minimum(),min(bar.maximum(),cursor.blockNumber()-int(height/line/2)))
        if abs(target-bar.value())<1:return
        from PySide6.QtCore import QPropertyAnimation,QEasingCurve
        animation=getattr(self,'_follow_animation',None)
        if animation is None:
            animation=self._follow_animation=QPropertyAnimation(bar,b'value',self.preview)
            from .motion import FAST,smooth;animation.setDuration(FAST);animation.setEasingCurve(smooth())   # c037
            bar.valueChanged.connect(self._scroll_moved);bar.sliderPressed.connect(self._manual_scroll)
            from PySide6.QtCore import QObject
            class WheelWatch(QObject):
                def __init__(self,owner):super().__init__(owner.preview);self.owner=owner
                def eventFilter(self,watched,event):
                    from PySide6.QtCore import QEvent
                    if event.type()==QEvent.Type.Wheel:self.owner._manual_scroll()
                    return False
            self._wheel_watch=WheelWatch(self);self.preview.viewport().installEventFilter(self._wheel_watch)
        self._auto_scroll=True;animation.stop();animation.setStartValue(bar.value());animation.setEndValue(target)
        animation.finished.connect(self._auto_scroll_done) if not getattr(self,'_follow_connected',False) else None
        self._follow_connected=True;animation.start()

    def _auto_scroll_done(self):self._auto_scroll=False

    def _scroll_moved(self,*unused):
        animation=getattr(self,'_follow_animation',None)
        if not getattr(self,'_auto_scroll',False) and not (animation and animation.state()==animation.State.Running):self._manual_scroll()

    def _manual_scroll(self):
        import time
        self._manual_scroll_until=time.monotonic()+self.MANUAL_PAUSE

    def highlight_word(self,rows,seconds):
        """With real word timings, mark the spoken word too (no new processing)."""
        words=[w for r in rows for w in (r.get('words') or []) if w.get('start') is not None and w.get('end') is not None]
        current=next((w for w in words if w['start']<=seconds<w['end']),None)
        if current is None:return
        key=(current['start'],current.get('word'))
        if key==getattr(self,'_follow_word',None):return
        self._follow_word=key
        row=next(r for r in rows if current in (r.get('words') or []))
        span=next((s for s in self.review_spans if s['id']==row['id']),None)
        if not span:return
        text=self.preview.document().toPlainText()[span['start']:span['end']]
        position=0;target=None
        for word in row['words']:
            token=str(word.get('word','')).strip()
            if not token:continue
            found=text.find(token,position)
            if found<0:return  # edited text no longer matches the timings: phrase highlight only
            if word is current:target=(found,found+len(token));break
            position=found+len(token)
        if not target:return
        selection=QTextEdit.ExtraSelection();cursor=QTextCursor(self.preview.document())
        cursor.setPosition(span['start']+target[0]);cursor.setPosition(span['start']+target[1],QTextCursor.MoveMode.KeepAnchor)
        selection.cursor=cursor;selection.format.setBackground(word_color())
        self.set_review_highlights(list(getattr(self,'_phrase_highlights',[]))+[selection])

    def listen_selected(self):
        if not self.project:return
        if not self.review_ids:
            row=data.sample(self.project,self.speaker_select.currentData())
            if row:self.focus_identifiers([row['id']])
        self.review_player.toggle()

    def set_review_highlights(self,selections):
        from .transcript_search import review_highlights
        review_highlights(self,selections)

    def find_in_text(self,direction=1):
        from .transcript_search import navigate
        navigate(self,direction)



def short_time(seconds):
    """c036 (canvas "Transcrição v2"): minutes and seconds (0:21; 1:02:03 past an hour) - no zeros in front, no tenths."""
    seconds = max(0, int(seconds or 0)); hours, rest = divmod(seconds, 3600); minutes, secs = divmod(rest, 60)
    return f'{hours}:{minutes:02}:{secs:02}' if hours else f'{minutes}:{secs:02}'
