"""Explicit per-utterance speaker overrides over the existing revision layer."""
from .theme import C, qss
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QGridLayout,QPushButton,QSizePolicy,QButtonGroup
from .interface import label,button,compact
from .i18n import tr
from . import transcription_project as data


def color(identifier):
    from .transcription_review import COLORS
    return COLORS[(int(identifier.rsplit('_',1)[1])-1)%len(COLORS)] if identifier else C('#A8BDD0')


def build(p,layout):
    p.assignment_box=QWidget();p.assignment_box.setMinimumWidth(0);box=QVBoxLayout(p.assignment_box);box.setContentsMargins(0,2,0,0);box.setSpacing(5)
    box.addWidget(label(tr('Definir locutor'),'fieldLabel'))
    p.assignment_hint=label(tr('Escolha o locutor correto para este trecho.'),'muted');p.assignment_hint.setWordWrap(True);p.assignment_hint.setStyleSheet(qss('font-size:11px;'));box.addWidget(p.assignment_hint)
    p.assignment_grid=QGridLayout();p.assignment_grid.setSpacing(5);box.addLayout(p.assignment_grid)
    p.assignment_buttons={};p.assignment_group=QButtonGroup(p.assignment_box);p.assignment_signature=None;p.assignment_pending=None;p.assignment_state=None
    layout.addWidget(p.assignment_box);p.assignment_box.hide()


def state(p):
    if not p.project or not p.review_ids or not p.project['document']['speakers']:return None
    rows={r['id']:r for r in p.project['document']['segments']};ids=tuple(p.review_ids)
    if any(key not in rows for key in ids):return None
    # Assignments are per immutable utterance. A partial word selection must
    # never silently relabel the unselected remainder of that utterance.
    if p.active_range and any(part['start']!=0 or part['end']!=len(data.text_for(p.project,rows[part['id']])) for part in p.active_range['parts']):return None
    assignments=p.project['edits']['assignments']
    current=tuple((key,data.effective(p.project,rows[key]),key in assignments) for key in ids)
    return p.project['id'],ids,current


def changed(p):
    if not p.assignment_state or (p.assignment_pending is not None and p.assignment_pending not in data.active_speakers(p.project)):return False
    rows={r['id']:r for r in p.project['document']['segments']};assignments=p.project['edits']['assignments']
    for key in p.assignment_state[1]:
        row=rows[key];uncertain=key not in assignments and (row.get('ambiguous') or row.get('speaker_id') is None)
        if (uncertain and p.assignment_pending is not None) or (not uncertain and data.effective(p.project,row)!=p.assignment_pending):return True
    return False


def refresh(p):
    if not hasattr(p,'assignment_box'):return
    value=state(p)
    rows={r['id']:r for r in p.project['document']['segments']} if p.project else {}
    unresolved=bool(p.project and any(key in rows and (data.effective(p.project,rows[key]) is None or (rows[key].get('ambiguous') and key not in p.project['edits']['assignments'])) for key in p.review_ids))
    # r3: any selected speech can be (re)assigned, not only undefined/ambiguous ones.
    p.assignment_box.setVisible(bool(p.project and p.project['document']['speakers'] and p.review_ids))
    if not value:
        for control in p.assignment_buttons.values():control.setEnabled(False)
        p.assignment_state=None;p.assignment_signature=None
        p.assignment_hint.setText(tr('Para definir o locutor, clique no timecode no texto transcrito.'));return
    options=[(key,data.name(p.project,key,tr)) for key in data.active_speakers(p.project)]+[(None,tr('Sem locutor identificado'))]   # v1.0.6.1
    signature=(value,tuple(options))
    if signature!=p.assignment_signature:
        previous_pending=p.assignment_pending if value==p.assignment_state else None
        for control in p.assignment_buttons.values():p.assignment_grid.removeWidget(control);p.assignment_group.removeButton(control);control.hide();control.deleteLater()
        p.assignment_buttons={};p.assignment_state=value;p.assignment_signature=signature
        rows={r['id']:r for r in p.project['document']['segments']};assignments=p.project['edits']['assignments']
        effective={None if key not in assignments and rows[key].get('ambiguous') else data.effective(p.project,rows[key]) for key in value[1]}
        p.assignment_pending=previous_pending if previous_pending in dict(options) and previous_pending is not None else next(iter(effective)) if len(effective)==1 else None
        for key,name in options:
            control=QPushButton(name);control.setProperty('i18n_verbatim',True);control.setProperty('speaker_id',key);control.setToolTip(name);control.setAccessibleName(name)
            control.setCheckable(True);control.setMinimumWidth(0);control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);control.setFixedHeight(30)
            tint=color(key);control.setStyleSheet(qss('QPushButton{font-size:11px;padding:3px 5px;border-radius:5px;color:'+tint+';}QPushButton:checked{background:#263D4B;border-color:'+tint+';}QPushButton:disabled{color:#667382;border-color:#2E3D4E;background:#202C3A;}'))
            p.assignment_group.addButton(control);control.clicked.connect(lambda checked=False,key=key:choose(p,key));p.assignment_buttons[key]=control
        p.assignment_columns=None;reflow(p)
    p.assignment_hint.setText(tr('Escolha o locutor correto para este trecho.'))
    for key,control in p.assignment_buttons.items():control.setChecked(key==p.assignment_pending);control.setEnabled(not p.busy())



def choose(p,key):
    if key not in p.assignment_buttons:return
    p.assignment_pending=key;apply(p)


def apply(p):
    if p.busy() or state(p)!=p.assignment_state or not changed(p):return
    from PySide6.QtGui import QTextCursor
    from PySide6.QtCore import QSignalBlocker,QTimer
    project_id=p.project['id'];ids=list(p.assignment_state[1]);before=next(s for s in p.review_spans if s['id']==ids[0])
    cursor=QTextCursor(p.preview.document());cursor.setPosition(before['start']);top=p.preview.cursorRect(cursor).top()
    scrolls=[(w.verticalScrollBar(),w.verticalScrollBar().value()) for w in (p,p.preview,p.review_scroller)]
    selected=p.preview.textCursor().hasSelection()
    data.assign(p.project,ids,p.assignment_pending);p.review_change()
    def restore():
        if not p.project or p.project['id']!=project_id or p.review_ids!=ids:return
        spans=[s for s in p.review_spans if s['id'] in ids]
        if not spans:return
        p.setting_review=True
        with QSignalBlocker(p.preview):
            cursor=QTextCursor(p.preview.document());cursor.setPosition(spans[0]['start'])
            if selected:cursor.setPosition(spans[-1]['end'],QTextCursor.MoveMode.KeepAnchor)
            p.preview.setTextCursor(cursor)
        p.setting_review=False
        for bar,value in scrolls:bar.setValue(value)
        anchor=QTextCursor(p.preview.document());anchor.setPosition(spans[0]['start'])
        bar=p.preview.verticalScrollBar();position=bar.value();current=p.preview.cursorRect(anchor).top()
        # QPlainTextEdit scrolls in visual lines, rather than pixels.
        probe=position+1 if position<bar.maximum() else position-1
        bar.setValue(probe);step=p.preview.cursorRect(anchor).top()-current
        bar.setValue(position)
        if step:bar.setValue(position+round((top-current)*(probe-position)/step))
        p.highlight_identifiers(ids)
    restore();QTimer.singleShot(0,restore)


def reflow(p):
    if not hasattr(p,'assignment_grid'):return
    width=p.review_scroller.viewport().width() if hasattr(p,'review_scroller') else 300
    available=max(80,width-24)
    columns=2 if available>=260 else 1
    if getattr(p,'assignment_columns',None)!=columns:
        p.assignment_columns=columns
        for control in p.assignment_buttons.values():p.assignment_grid.removeWidget(control)
        for n,(key,control) in enumerate(p.assignment_buttons.items()):
            if key is None and columns>1 and n%columns==0:p.assignment_grid.addWidget(control,n//columns,0,1,columns)   # c036: "Sem locutor identificado" gets the whole row
            else:p.assignment_grid.addWidget(control,n//columns,n%columns)
        for n in range(2):p.assignment_grid.setColumnStretch(n,1 if n<columns else 0)
    for key,control in p.assignment_buttons.items():
        name=tr('Sem locutor identificado') if key is None else data.name(p.project,key,tr)
        room=available-14 if key is None and columns>1 else max(30,(available-(columns-1)*5)//columns-14)   # c036: the whole row for "Sem locutor"
        control.setText(control.fontMetrics().elidedText(name,Qt.TextElideMode.ElideRight,room))
