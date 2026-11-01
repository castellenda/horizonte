"""Presentation-only search over spoken body spans, with UTF-16 Qt offsets."""
from .theme import C, qss
import re
from PySide6.QtCore import QObject,QEvent,Qt,QSignalBlocker
from PySide6.QtGui import QColor,QTextCursor
from PySide6.QtWidgets import QWidget,QHBoxLayout,QLineEdit,QTextEdit
from .interface import label,button,compact
from .i18n import tr
from .review_selection import units


class SearchKeys(QObject):
    def __init__(self,page):super().__init__(page);self.page=page
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
            self.page.find_in_text(-1 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1)
            return True
        return False


def build(p,layout):
    p.search_row=QWidget();row=QHBoxLayout(p.search_row);row.setContentsMargins(0,0,0,0);row.setSpacing(4)
    p.search_text=QLineEdit();p.search_text.setMinimumWidth(0);p.search_text.setPlaceholderText(tr('Buscar no texto…'));p.search_text.setFixedHeight(34)
    p.search_text.setStyleSheet(qss('QLineEdit{padding:5px 8px;font-size:13px;}'));row.addWidget(p.search_text,1)
    p.search_count=label('','muted');p.search_count.setWordWrap(False);p.search_count.setProperty('i18n_verbatim',True);p.search_count.setStyleSheet(qss('font-size:11px;'));row.addWidget(p.search_count)
    p.search_previous=compact(button('','previous',lambda:p.find_in_text(-1)),30)
    p.search_next=compact(button('','next',lambda:p.find_in_text(1)),30)
    for control,title in ((p.search_previous,'Ocorrência anterior'),(p.search_next,'Próxima ocorrência')):
        control.setFixedWidth(30);control.setFocusPolicy(Qt.FocusPolicy.NoFocus);control.setToolTip(tr(title));control.setAccessibleName(tr(title));control.setEnabled(False);row.addWidget(control)
    layout.addWidget(p.search_row);p.search_hits=[];p.search_active=-1;p.review_highlights=[]
    p.search_keys=SearchKeys(p);p.search_text.installEventFilter(p.search_keys)
    p.search_text.textChanged.connect(lambda:rebuild(p,scroll=True))


def rebuild(p,scroll=False):
    query=p.search_text.text();text=p.preview.toPlainText();hits=[]
    offsets={0:0};position=0
    for n,char in enumerate(text):
        position+=2 if ord(char)>0xffff else 1;offsets[position]=n+1
    if query:
        # One body range per displayed group, including spaces between its
        # immutable utterances; headers and speaker names are never indexed.
        groups={}
        for span in p.review_spans:
            key=tuple(span['group_ids']);a,b=groups.get(key,(span['start'],span['end']))
            groups[key]=(min(a,span['start']),max(b,span['end']))
        pattern=re.compile(re.escape(query),re.IGNORECASE)
        for a,b in groups.values():
            body=text[offsets[a]:offsets[b]]
            for match in pattern.finditer(body):hits.append((a+units(body[:match.start()]),a+units(body[:match.end()])))
    p.search_hits=hits;p.search_active=0 if hits else -1
    present(p,scroll)


def present(p,scroll=False):
    hits=p.search_hits;query=p.search_text.text()
    p.search_count.setText((tr('{current} de {total}').format(current=p.search_active+1,total=len(hits)) if hits else tr('0 resultados')) if query else '')
    for control in (p.search_previous,p.search_next):control.setEnabled(bool(hits))
    selections=list(p.review_highlights)
    for n,(a,b) in enumerate(hits):
        selection=QTextEdit.ExtraSelection();cursor=QTextCursor(p.preview.document());cursor.setPosition(a);cursor.setPosition(b,QTextCursor.MoveMode.KeepAnchor)
        selection.cursor=cursor;selection.format.setBackground(QColor(C('#E6B65E') if n==p.search_active else C('#384C66')));selection.format.setForeground(QColor(C('#0D2021') if n==p.search_active else C('#EEF5FA')));selections.append(selection)
    p.preview.setExtraSelections(selections)
    if scroll and hits:
        # Scroll using a temporary cursor, then restore the native selection.
        # Block signals so search never changes the review/playback target.
        saved=p.preview.textCursor();a,b=hits[p.search_active]
        with QSignalBlocker(p.preview):
            cursor=QTextCursor(p.preview.document());cursor.setPosition(a);cursor.setPosition(b,QTextCursor.MoveMode.KeepAnchor)
            p.preview.setTextCursor(cursor);p.preview.ensureCursorVisible();bar=p.preview.verticalScrollBar();position=bar.value()
            p.preview.setTextCursor(saved);bar.setValue(position)


def navigate(p,direction=1):
    if p.search_hits:p.search_active=(p.search_active+direction)%len(p.search_hits)
    present(p,scroll=True)


def review_highlights(p,selections):
    p.review_highlights=selections;present(p)
