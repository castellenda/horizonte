"""Contextual review over one text document; original data stays immutable."""
from pathlib import Path
from PySide6.QtCore import Qt,QSignalBlocker
from PySide6.QtGui import QColor,QTextCursor,QTextCharFormat,QSyntaxHighlighter
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QTextEdit,QLineEdit,QSizePolicy
from .interface import label,button,compact
from .selectors import ComboBox
from .i18n import tr
from . import transcription_project as data
from .review_player import ReviewPlayer
from .paths import data_dir

COLORS=('#B9A1E8','#70D2B4','#7EC6E4','#E6BC7C','#E49BAF')


class SpeakerHighlighter(QSyntaxHighlighter):
    def __init__(self,document):super().__init__(document);self.headers={}
    def highlightBlock(self,text):
        for start,length,color in self.headers.get(self.currentBlock().blockNumber(),[]):
            style=QTextCharFormat();style.setForeground(QColor(color));style.setFontWeight(600);self.setFormat(start,length,style)


def build_review(p,box):
    p.review_player=ReviewPlayer();box.addWidget(p.review_player)
    p.listen_button=p.review_player.play_button
    box.addWidget(label(tr('Fala selecionada'),'title'))
    p.utterance_select=ComboBox();p.utterance_select.setProperty('i18n_native_names',True);p.utterance_select.setMinimumWidth(0)
    p.utterance_select.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);p.utterance_select.setFixedHeight(36);box.addWidget(p.utterance_select)
    p.utterance_select.setStyleSheet('QComboBox{padding:5px 24px 5px 8px;font-size:12px;}')
    p.selection_info=label(tr('Clique no texto para localizar uma fala.'),'muted');p.selection_info.setWordWrap(True);box.addWidget(p.selection_info)
    p.selection_info.setTextFormat(Qt.TextFormat.PlainText)
    p.revision_text=QPlainTextEdit();p.revision_text.setMinimumWidth(0);p.revision_text.setMinimumHeight(80);p.revision_text.setMaximumHeight(150)
    p.revision_text.setPlaceholderText(tr('Texto da fala selecionada'));box.addWidget(p.revision_text)
    p.revision_text.setStyleSheet('QPlainTextEdit{padding:8px;font-size:13px;}')
    p.apply_text_button=compact(button(tr('Aplicar correção de texto'),'file',p.apply_review_text),34);box.addWidget(p.apply_text_button)
    p.review_hint=label(tr('Selecione uma fala individual para editar. Os horários originais são preservados.'),'muted');p.review_hint.setWordWrap(True);box.addWidget(p.review_hint)
    p.utterance_select.currentIndexChanged.connect(p.review_choice)
    p.review_player.positionChanged.connect(p.playback_position)
    p.preview.cursorPositionChanged.connect(p.review_cursor)
    p.revision_text.textChanged.connect(p.remember_draft)


class ReviewControls:
    def load_simple_result(self,event):
        rows=[dict(row,id=str(index),speaker_id=None,words=[],candidates=[],ambiguous=False,overlap=False) for index,row in enumerate(event['review_segments'])]
        document=dict(metadata=dict(duration=event['duration'],timecode_reference='original_source',timing_method='ASR segments; not forced alignment'),
            speakers={},segments=rows,diarization=dict(turns=[],exclusive_turns=[]))
        project=data.create(document,event['review_source'],dict(speakers=False,timecodes=False),self.task_id)
        directory=data_dir()/'transcription/projects'/self.task_id;directory.mkdir(parents=True,exist_ok=True)
        path=directory/'project.json'
        if not path.exists():data.atomic(directory/'original.json',document);data.save(project,path)
        self.load_project(path);self.paths=list(event['paths'])+[str(path)]

    def init_review(self):
        self.review_spans=[];self.review_headers=[];self.review_ids=[];self.review_group=[];self.review_drafts={};self.setting_review=False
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
            block=self.preview.document().findBlock(item['start']);number=block.blockNumber();color='#7EC6E4'
            if item['speaker_id']:color=COLORS[(int(item['speaker_id'].rsplit('_',1)[1])-1)%len(COLORS)]
            headers.setdefault(number,[]).append((item['start']-block.position(),item['end']-item['start'],color))
        self.highlighter.headers=headers;self.highlighter.rehighlight();self.setting_review=False
        if selected:self.focus_identifiers(selected,scroll=False)
        elif self.review_spans:self.focus_identifiers([self.review_spans[0]['id']],scroll=False)
        self.preview.setToolTip(tr('Clique em uma fala para revisar e ouvir o trecho correspondente.'))

    def reset_review(self):
        self.review_player.close_player();self.review_spans=[];self.review_headers=[];self.review_ids=[];self.review_group=[];self.review_drafts={}
        self.setting_review=True;self.utterance_select.clear();self.revision_text.clear();self.setting_review=False
        self.highlighter.headers={};self.preview.setExtraSelections([]);self.selection_info.setText(tr('Clique no texto para localizar uma fala.'))
        self.apply_text_button.setEnabled(False);self.utterance_select.setEnabled(False)

    def remember_draft(self):
        if not self.setting_review and len(self.review_ids)==1:
            self.review_drafts[self.review_ids[0]]=self.revision_text.toPlainText()

    def review_cursor(self):
        if self.setting_review or not self.project or not self.review_spans:return
        cursor=self.preview.textCursor();start,end=cursor.selectionStart(),cursor.selectionEnd()
        hits=[s for s in self.review_spans if (s['end']>start and s['start']<end)] if cursor.hasSelection() else []
        if not hits:
            hit=next((s for s in self.review_spans if s['start']<=start<=s['end']),None)
            if hit is None:hit=next((s for s in self.review_spans if s['group_start']<=start<=s['group_end']),self.review_spans[-1])
            hits=[hit]
        self.select_review([s['id'] for s in hits],hits[0]['group_ids'])

    def select_review(self,identifiers,group):
        if identifiers==self.review_ids and group==self.review_group:return
        self.review_ids=list(identifiers);self.review_group=list(group);self.setting_review=True
        self.utterance_select.clear();by_id={row['id']:row for row in self.project['document']['segments']}
        if len(group)>1:self.utterance_select.addItem(tr('Todas as falas do parágrafo'),list(group))
        for identifier in group:
            row=by_id[identifier];text=data.timestamp(row['start'],True)+' · '+data.text_for(self.project,row)
            self.utterance_select.addItem(text,[identifier]);self.utterance_select.setItemData(self.utterance_select.count()-1,text,Qt.ItemDataRole.ToolTipRole)
        index=next((i for i in range(self.utterance_select.count()) if self.utterance_select.itemData(i)==identifiers),0)
        self.utterance_select.setCurrentIndex(index);self.utterance_select.setEnabled(not self.busy())
        rows=[by_id[key] for key in identifiers];start=min(r['start'] for r in rows);end=max(r['end'] for r in rows)
        names=list(dict.fromkeys(data.name(self.project,data.effective(self.project,row),tr) for row in rows))
        info=data.timestamp(start,True)+' → '+data.timestamp(end,True)+'\n'+' / '.join(names)
        if any(r.get('overlap') for r in rows):info+=' · '+tr('Sobreposição')
        if any(r.get('ambiguous') and r['id'] not in self.project['edits']['assignments'] for r in rows) and tr('Locutor indefinido') not in names:info+=' · '+tr('Locutor indefinido')
        self.selection_info.setText(info)
        content=self.review_drafts.get(identifiers[0],data.text_for(self.project,rows[0])) if len(rows)==1 else ' '.join(data.text_for(self.project,r) for r in rows)
        self.revision_text.setPlainText(content);self.revision_text.setReadOnly(len(rows)!=1 or self.busy());self.apply_text_button.setEnabled(len(rows)==1 and not self.busy())
        self.setting_review=False;self.highlight_identifiers(identifiers)
        self.review_player.set_context(self.project['source'],start,end)

    def review_choice(self,*args):
        if self.setting_review or not self.project:return
        identifiers=self.utterance_select.currentData()
        if identifiers:self.focus_identifiers(identifiers)

    def highlight_identifiers(self,identifiers):
        selected=[]
        for span in self.review_spans:
            if span['id'] not in identifiers:continue
            choice=QTextEdit.ExtraSelection();cursor=QTextCursor(self.preview.document());cursor.setPosition(span['start']);cursor.setPosition(span['end'],QTextCursor.MoveMode.KeepAnchor)
            choice.cursor=cursor;choice.format.setBackground(QColor('#28434E'));selected.append(choice)
        self.preview.setExtraSelections(selected)

    def focus_identifiers(self,identifiers,scroll=True):
        spans=[s for s in self.review_spans if s['id'] in identifiers]
        if not spans:return
        self.setting_review=True;cursor=self.preview.textCursor();cursor.setPosition(min(s['start'] for s in spans));cursor.setPosition(max(s['end'] for s in spans),QTextCursor.MoveMode.KeepAnchor)
        if not scroll:cursor.clearSelection()
        self.preview.setTextCursor(cursor);self.setting_review=False
        self.select_review(list(identifiers),spans[0]['group_ids']);self.highlight_identifiers(identifiers)
        if scroll:self.preview.ensureCursorVisible();self.ensureWidgetVisible(self.preview)

    def apply_review_text(self):
        if not self.project or len(self.review_ids)!=1:return
        try:
            key=self.review_ids[0];data.edit_text(self.project,key,self.revision_text.toPlainText());self.review_drafts.pop(key,None);self.review_change()
        except ValueError as exc:self.status.setText(str(exc))

    def commit_review_drafts(self):
        if not self.project:return
        by_id={row['id']:row for row in self.project['document']['segments']}
        for identifier,text in self.review_drafts.items():
            if identifier in by_id and text!=data.text_for(self.project,by_id[identifier]) and not text.strip():raise ValueError(tr('Selecione uma fala e informe o texto.'))
        changed=False
        for identifier,text in self.review_drafts.items():
            if identifier in by_id and text.strip()!=data.text_for(self.project,by_id[identifier]):data.edit_text(self.project,identifier,text);changed=True
        self.review_drafts={}
        if changed:self.render_project()

    def playback_position(self,seconds):
        if not self.project:return
        rows=[r for r in self.project['document']['segments'] if r['start']<=seconds<r['end']]
        if rows:self.highlight_identifiers([r['id'] for r in rows])

    def listen_selected(self):
        if not self.project:return
        if not self.review_ids:
            row=data.sample(self.project,self.speaker_select.currentData())
            if row:self.focus_identifiers([row['id']])
        self.review_player.toggle()

    def find_in_text(self):
        query=self.search_text.text().strip()
        if not query:return
        if not self.preview.find(query):
            cursor=self.preview.textCursor();cursor.movePosition(QTextCursor.MoveOperation.Start);self.preview.setTextCursor(cursor);self.preview.find(query)
        self.preview.ensureCursorVisible()
