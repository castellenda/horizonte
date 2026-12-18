"""v1.0.6.1: Transcrever as a conversation (canvas "Transcrever na conversa").

The page keeps its whole engine and its review (player, text, search, the selected line, the
clip, the speakers); this only changes where things are, like Imagens:
  - the start screen is the conversation box ("O que você quer transcrever?"; + chooses a file);
  - the link or the file becomes a message and Horizonte answers: the source, then one card with
    Idioma · Locutores · Parte do áudio, the new "Nomes e termos" and Transcrever;
  - the work is shown in stages (Preparando o áudio → Transcrevendo → Detectando locutores);
    if separating the voices fails, the text still comes (with a warning);
  - the review opens inside the reply, wider (the conversation widens for the text; a button
    gives the normal width back).
The options drive the page's own controls (language, identify_speakers, range_enabled/start/end),
so every rule of the previous screen still applies."""
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLayout, QLineEdit, QPushButton, QSizePolicy, QVBoxLayout,
                               QWidget, QWidgetItem)

from .chat_shell import ChatShell
from .chat_widgets import Block, ComboMenuButton, GradientProgress, Segments, calm, swing
from . import motion as M   # c037: the motion rule
from .i18n import message, tr
from .theme import T

CARD_W = 684
TERMS_KEY = 'transcription_terms'
WIDE_KEY = 'transcription_wide'


class TermsToggle(QPushButton):
    """The folded line of Nomes e termos: › Nomes e termos (3) opcional. c053 (user, 05/12): `caps` is the same line
    inside the options card (NOMES E TERMOS opcional ›), which now folds too."""
    def __init__(self, caps=False):
        super().__init__(); self.setObjectName('termsToggle'); self.setFixedHeight(28 if caps else 40); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True); self.angle = 0.0; self.count = 0; self.caps = caps
        if caps: self.setStyleSheet('QPushButton#termsToggle{background:transparent;border:none;}')
        row = QHBoxLayout(self); row.setContentsMargins(20 if caps else 34, 0, 14, 0); row.setSpacing(10)
        self.caption = QLabel(tr('Nomes e termos').upper() if caps else tr('Nomes e termos')); self.caption.setObjectName('capsLabel' if caps else 'termsCaption')
        if caps: self.caption.setProperty('i18n_verbatim', True)
        row.addWidget(self.caption)
        self.badge = QLabel('0'); self.badge.setObjectName('termsBadge'); row.addWidget(self.badge)
        self.hint = QLabel(tr('opcional')); self.hint.setObjectName('replyMuted'); row.addWidget(self.hint); row.addStretch(1)
        for label in (self.caption, self.badge, self.hint): label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAccessibleName(tr('Nomes e termos'))
    def set_count(self, count): self.count = count; self.badge.setText(str(count)); self.badge.setVisible(count > 0)
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(6 if self.caps else 19, self.height() / 2); p.rotate(self.angle)
        p.setPen(QPen(QColor(T('text_sec')), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolyline([QPoint(-2, -4), QPoint(2, 0), QPoint(-2, 4)])


class NoHero:
    """The old start screen is replaced by the conversation (start() still calls hero.leave)."""
    hero = False
    def leave(self, *a, **k): pass
    def enter(self, *a, **k): pass


class FlowLayout(QLayout):
    """Items left to right, wrapping to the next line (the term chips)."""
    def __init__(self, parent=None, spacing=6):
        super().__init__(parent); self.items = []; self.gap = spacing; self.setContentsMargins(0, 0, 0, 0)
    def addItem(self, item): self.items.append(item)
    def count(self): return len(self.items)
    def itemAt(self, index): return self.items[index] if 0 <= index < len(self.items) else None
    def takeAt(self, index): return self.items.pop(index) if 0 <= index < len(self.items) else None
    def expandingDirections(self): return Qt.Orientation(0)
    def hasHeightForWidth(self): return True
    def heightForWidth(self, width):
        m = self.contentsMargins(); return self.arrange(QRect(0, 0, width - m.left() - m.right(), 0), True) + m.top() + m.bottom()
    def setGeometry(self, rect):   # c053: inside its margins and centred in the height (the example sat on the ceiling)
        super().setGeometry(rect); m = self.contentsMargins(); inner = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        used = self.arrange(inner, True); self.arrange(inner.translated(0, max(0, (inner.height() - used) // 2)), False)
    def sizeHint(self): return self.minimumSize()
    def minimumSize(self):
        size = QSize()
        for item in self.items: size = size.expandedTo(item.minimumSize())
        return size
    def arrange(self, rect, test):
        x, y, line = rect.x(), rect.y(), 0
        for item in self.items:
            if item.widget() is not None and item.widget().isHidden(): continue
            hint = item.sizeHint(); right = x + hint.width()
            if right > rect.right() + 1 and line > 0:
                x = rect.x(); y += line + self.gap; right = x + hint.width(); line = 0
            if not test: item.setGeometry(QRect(QPoint(x, y), hint))
            x = right + self.gap; line = max(line, hint.height())
        return y + line - rect.y()


class TermsField(QFrame):
    """Nomes e termos: chips you can remove (×) and a field; Enter or a comma adds."""
    changed = Signal()

    def __init__(self):
        super().__init__(); self.setObjectName('termsBox'); self.terms = []
        self.flow = FlowLayout(self, 6); self.flow.setContentsMargins(6, 4, 6, 4)
        self.field = QLineEdit(); self.field.setObjectName('termsInput'); self.field.setMinimumWidth(180); self.field.setFixedHeight(26)
        self.field.setPlaceholderText(tr('Ex.: nomes dos apresentadores, marcas, siglas'))
        self.field.returnPressed.connect(self.take); self.field.textChanged.connect(self.typed)
        self.flow.addWidget(self.field)

    def typed(self, text):
        if ',' in text or ';' in text: self.take()

    def take(self):
        for part in self.field.text().replace(';', ',').split(','):
            self.add(part)
        self.field.clear()

    def add(self, term):
        term = ' '.join(str(term).split()).strip(' ,.')
        if not term or term.lower() in [t.lower() for t in self.terms]: return
        self.terms.append(term[:60]); self.rebuild(); self.changed.emit()

    def remove(self, term):
        if term in self.terms: self.terms.remove(term); self.rebuild(); self.changed.emit()

    def set_terms(self, terms):
        self.terms = []
        for term in terms or []:
            term = ' '.join(str(term).split()).strip(' ,.')
            if term and term.lower() not in [t.lower() for t in self.terms]: self.terms.append(term[:60])
        self.rebuild()

    def rebuild(self):
        while self.flow.count() > 1:
            item = self.flow.takeAt(0)
            if item.widget() is not None and item.widget() is not self.field: item.widget().deleteLater()
        self.flow.takeAt(0)
        for term in self.terms:
            chip = QPushButton(term + '  ×'); chip.setObjectName('termChip'); chip.setFixedHeight(26); chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setToolTip(tr('Tirar')); chip.setProperty('i18n_verbatim', True); chip.clicked.connect(lambda checked=False, t=term: self.remove(t))
            self.flow.addWidget(chip)
        self.flow.addWidget(self.field)
        self.field.setPlaceholderText(tr('Adicionar…') if self.terms else tr('Ex.: nomes dos apresentadores, marcas, siglas'))
        self.updateGeometry()

    def value(self):
        pending = self.field.text().strip()
        if pending: self.take()
        return list(self.terms)


class StageMark(QWidget):
    """20 px: waiting (ring), running (turning arc), done (green check), failed (amber !)."""
    def __init__(self):
        super().__init__(); self.setFixedSize(20, 20); self.state = 'wait'; self.angle = 0.0
        self.timer = QTimer(self); self.timer.setInterval(16); self.timer.timeout.connect(self.tick)
    def set_state(self, state):
        self.state = state
        if state == 'run' and not calm(): self.timer.start()
        else: self.timer.stop()
        self.update()
    def tick(self): self.angle = (self.angle + 6) % 360; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(1.5, 1.5, 17, 17)
        if self.state == 'done':
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('accent'))); p.drawEllipse(r)
            p.setPen(QPen(QColor(T('on_accent')), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([QPoint(6, 10), QPoint(9, 13), QPoint(14, 7)])
        elif self.state == 'fail':
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#F2C66D')); p.drawEllipse(r)
            p.setPen(QPen(QColor('#2A2418'), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)); p.drawLine(10, 6, 10, 11); p.drawPoint(10, 14)
        else:
            track = QColor(T('border_strong')); p.setPen(QPen(track, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(r)
            if self.state == 'run':
                p.setPen(QPen(QColor(T('accent')), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawArc(r, int(-self.angle * 16), int(-100 * 16))


class StepDots(QWidget):
    """c036 (canvas "Transcrição v2"): the steps side by side - a dot and a word each; done green, the current one lit."""
    def __init__(self):
        super().__init__(); self.items = []; self.setFixedHeight(18)
    def set_items(self, items):
        self.items = list(items); self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        from PySide6.QtGui import QFont
        font = QFont(self.font()); font.setPixelSize(12); p.setFont(font); x = 0.0
        for label, state in self.items:
            dot = QColor(T('accent')) if state in ('done', 'run') else QColor(T('border_strong'))
            if state == 'fail': dot = QColor('#F2C66D')
            if state == 'run':
                glow = QColor(T('accent')); glow.setAlpha(70); p.setPen(Qt.PenStyle.NoPen); p.setBrush(glow); p.drawEllipse(QRectF(x - 2, 3, 11, 11))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(dot); p.drawEllipse(QRectF(x, 5.5, 7, 7))
            ink = QColor(T('text') if state == 'run' else T('accent') if state == 'done' else T('text_ter'))
            if state == 'done': ink.setAlpha(210)
            p.setPen(ink); width = p.fontMetrics().horizontalAdvance(label)
            p.drawText(QRectF(x + 12, 0, width + 4, 18), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label); x += 12 + width + 18


class StageRow(QWidget):
    def __init__(self, text):
        super().__init__(); row = QHBoxLayout(self); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(10)
        self.mark = StageMark(); row.addWidget(self.mark)
        self.label = QLabel(text); self.label.setObjectName('stageText'); row.addWidget(self.label, 1)
        self.right = QLabel(''); self.right.setObjectName('monoSmall'); row.addWidget(self.right)
        self.base = text
    def set(self, state, text=None, right=''):
        self.mark.set_state(state); self.label.setText(text or self.base); self.right.setText(right)
        self.label.setProperty('stage', state); self.label.style().unpolish(self.label); self.label.style().polish(self.label)


def cell(title, control):
    frame = QFrame(); frame.setObjectName('chatCardCell'); box = QVBoxLayout(frame); box.setContentsMargins(12, 10, 12, 10); box.setSpacing(7)
    caption = QLabel(title.upper()); caption.setObjectName('capsLabel'); caption.setProperty('i18n_verbatim', True)
    box.addWidget(caption); box.addWidget(control, 0, Qt.AlignmentFlag.AlignLeft)
    return frame


def attach(p):
    p.chat_mode = True
    shell = ChatShell(p.widget(), tr('O que você quer transcrever?'), tr('Cole um link ou escolha um arquivo com o +'),
                      tr('Vídeos do YouTube e de outros sites, ou um arquivo de áudio ou vídeo do computador.'),
                      tr('Escolher arquivo de áudio ou vídeo'), think_text=tr('Analisando…'))
    p.chat = shell   # c039 (canvas "Transcrever: largura", 01/12): the same width as Baixar and Imagens until the first transcription is ready
    for widget in (p.heading, p.hero_bar, p.hero.top): widget.hide()
    p.hero = NoHero()
    p.page_box.removeWidget(p.work_area); p.work_area.hide()
    p.page_box.insertWidget(0, shell, 1)
    composer = shell.composer
    composer.layout().insertWidget(0, composer.plus_button); composer.plus_button.show(); composer.plus_button.setFixedSize(34, 34)
    composer.plus_button.setCursor(Qt.CursorShape.PointingHandCursor); composer.layout().setContentsMargins(10, 9, 9, 9)
    composer.plus.connect(lambda: choose(p))
    shell.sent.connect(lambda text: send(p, text))
    from .tutorials import attach_peek, mark_used   # c052
    attach_peek(shell, p.window, 'tr', 'transcribe'); shell.sent.connect(lambda text: mark_used(p.window, 'transcribe'))

    holder = QWidget(); box = QVBoxLayout(holder); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(12)
    # the source (video or file)
    from .chat_download import Thumb, text_label
    card = QFrame(); card.setObjectName('chatCard'); card.setFixedWidth(CARD_W); row = QHBoxLayout(card); row.setContentsMargins(10, 10, 18, 10); row.setSpacing(14)
    p.chat_thumb = Thumb(132, 74); row.addWidget(p.chat_thumb)
    info = QVBoxLayout(); info.setSpacing(5); info.addStretch(1)
    p.chat_title = text_label('', 'cardTitle'); p.chat_title.setProperty('i18n_verbatim', True); info.addWidget(p.chat_title)
    p.chat_meta = text_label('', 'cardMeta'); p.chat_meta.setProperty('i18n_verbatim', True); info.addWidget(p.chat_meta); info.addStretch(1)
    row.addLayout(info, 1); box.addWidget(card, 0, Qt.AlignmentFlag.AlignLeft); p.chat_source = card

    # options: Idioma · Locutores · Parte do áudio, then Nomes e termos, then Transcrever
    options = QWidget(); ob = QVBoxLayout(options); ob.setContentsMargins(0, 0, 0, 0); ob.setSpacing(10)
    grid = QFrame(); grid.setObjectName('chatCard'); grid.setFixedWidth(CARD_W)
    # c036 (canvas "Transcrição v2"): one card - the three choices, how many people speak, and Nomes e termos
    whole = QVBoxLayout(grid); whole.setContentsMargins(0, 0, 0, 0); whole.setSpacing(0)
    cells_row = QWidget(); cells = QHBoxLayout(cells_row); cells.setContentsMargins(0, 0, 0, 0); cells.setSpacing(0); whole.addWidget(cells_row)
    p.chat_language = ComboMenuButton(p.language); p.chat_language.setFixedSize(190, 32)
    p.chat_speakers = Segments([tr('Detectar'), tr('Não separar')], 190)
    p.chat_speakers.changed.connect(lambda index: p.identify_speakers.setChecked(index == 0))
    p.chat_part = Segments([tr('Inteiro'), tr('Trecho')], 200)
    p.chat_part.changed.connect(lambda index: part_changed(p, index))
    first = cell(tr('Idioma'), p.chat_language); first.setObjectName('plainCell'); cells.addWidget(first)
    cells.addWidget(cell(tr('Locutores'), p.chat_speakers)); last = cell(tr('Parte do áudio'), p.chat_part); cells.addWidget(last, 1)
    p.chat_count_row = QWidget(); cr = QHBoxLayout(p.chat_count_row); cr.setContentsMargins(14, 0, 14, 10); cr.setSpacing(12)
    ask = QLabel(tr('Quantas pessoas falam?')); ask.setObjectName('replyMuted'); cr.addWidget(ask)
    p.chat_count = Segments([tr('Auto'), '1', '2', '3', '4'], 230); p.chat_count.changed.connect(lambda i: p.expected_speakers.setValue(i)); cr.addWidget(p.chat_count)
    p.chat_count_note = QLabel(''); p.chat_count_note.setObjectName('replyMuted'); cr.addWidget(p.chat_count_note, 1)
    p.chat_count.changed.connect(lambda i: count_note(p)); whole.addWidget(p.chat_count_row)
    p.chat_speakers.changed.connect(lambda index: swing(p.chat_count_row, index == 0))   # c038
    line = QFrame(); line.setFixedHeight(1); line.setObjectName('chatCardLine'); whole.addWidget(line)
    p.chat_terms_inside = QWidget(); ti = QVBoxLayout(p.chat_terms_inside); ti.setContentsMargins(14, 10, 14, 12); ti.setSpacing(7)
    # c053 (user, 05/12): only "NOMES E TERMOS opcional", and the section folds (closed unless there are terms)
    p.chat_terms_head = TermsToggle(caps=True); p.chat_terms_head.clicked.connect(lambda: fold_terms(p))
    ti.addWidget(p.chat_terms_head); whole.addWidget(p.chat_terms_inside)
    ob.addWidget(grid, 0, Qt.AlignmentFlag.AlignLeft)
    # the interval (only with "Só um trecho")
    from .chat_download import TimeField
    p.chat_range = QFrame(); p.chat_range.setObjectName('chatCard'); p.chat_range.setFixedWidth(CARD_W)
    rr = QHBoxLayout(p.chat_range); rr.setContentsMargins(14, 10, 14, 10); rr.setSpacing(10)
    start_caption = QLabel(tr('Início')); start_caption.setObjectName('replyMuted'); rr.addWidget(start_caption)
    p.chat_from = TimeField(lambda value: range_typed(p, 'start', value)); rr.addWidget(p.chat_from)
    arrow = QLabel('→'); arrow.setObjectName('replyMuted'); rr.addWidget(arrow)
    end_caption = QLabel(tr('Fim')); end_caption.setObjectName('replyMuted'); rr.addWidget(end_caption)
    p.chat_to = TimeField(lambda value: range_typed(p, 'end', value)); rr.addWidget(p.chat_to)
    p.chat_range_note = QLabel(''); p.chat_range_note.setObjectName('replyMuted'); rr.addWidget(p.chat_range_note, 1)
    ob.addWidget(p.chat_range, 0, Qt.AlignmentFlag.AlignLeft); p.chat_range.hide()
    for field in (p.chat_from, p.chat_to): field.textEdited.connect(lambda *_: preview_range(p))   # the duration follows the typing
    # v1.0.6.1 (caixa de ferramentas): Nomes e termos stays folded - a line with the count; a click opens it
    terms_card = QFrame(); terms_card.setObjectName('chatCard'); terms_card.setFixedWidth(CARD_W)
    tb = QVBoxLayout(terms_card); tb.setContentsMargins(0, 0, 0, 0); tb.setSpacing(0)
    p.chat_terms_toggle = TermsToggle(); p.chat_terms_toggle.clicked.connect(lambda: toggle_terms(p)); tb.addWidget(p.chat_terms_toggle)
    p.chat_terms_body = QWidget(); body = QVBoxLayout(p.chat_terms_body); body.setContentsMargins(14, 0, 14, 12); body.setSpacing(8)
    p.chat_terms = TermsField(); p.chat_terms.set_terms(saved_terms(p)); p.chat_terms.setMinimumHeight(36); ti.addWidget(p.chat_terms)   # c036: inside the card
    note = QLabel(tr('Ajuda a escrever certo nomes próprios e palavras técnicas. Separe com Enter ou vírgula — fica guardado para as próximas.'))
    note.setObjectName('replyMuted'); note.setWordWrap(True); body.addWidget(note)
    tb.addWidget(p.chat_terms_body); p.chat_terms_body.hide(); p.chat_terms_open = False
    p.chat_terms.changed.connect(lambda: p.chat_terms_toggle.set_count(len(p.chat_terms.terms))); p.chat_terms_toggle.set_count(len(p.chat_terms.terms))
    p.chat_terms.changed.connect(lambda: p.chat_terms_head.set_count(len(p.chat_terms.terms))); p.chat_terms_head.set_count(len(p.chat_terms.terms))
    p.chat_terms_inside_open = bool(p.chat_terms.terms); p.chat_terms.setVisible(p.chat_terms_inside_open)   # c053
    p.chat_terms_head.setChecked(p.chat_terms_inside_open); p.chat_terms_head.angle = 90.0 if p.chat_terms_inside_open else 0.0
    p.chat_terms_card = terms_card; terms_card.hide()   # c036: the folded "Nomes e termos" line is replaced by the section inside the options card
    actions = QHBoxLayout(); actions.setSpacing(10)
    p.chat_start = QPushButton(tr('Transcrever')); p.chat_start.setObjectName('pillPrimaryMid'); p.chat_start.setFixedHeight(38)
    p.chat_start.setCursor(Qt.CursorShape.PointingHandCursor); p.chat_start.clicked.connect(lambda: transcribe(p)); actions.addWidget(p.chat_start)
    p.chat_folder = QPushButton(); p.chat_folder.setObjectName('linkMuted'); p.chat_folder.setCursor(Qt.CursorShape.PointingHandCursor)
    p.chat_folder.clicked.connect(p.choose); actions.addWidget(p.chat_folder)
    p.destination.textChanged.connect(lambda *_: refresh_folder(p)); refresh_folder(p)
    actions.addStretch(1)
    p.chat_engine = QLabel(tr('Whisper Turbo no seu computador')); p.chat_engine.hide()   # v1.0.6.1: off the card (it is in Detalhes da operação)
    ob.addLayout(actions)
    p.chat_options_note = QLabel(''); p.chat_options_note.setObjectName('replyMuted'); p.chat_options_note.setWordWrap(True); p.chat_options_note.hide()
    ob.addWidget(p.chat_options_note)
    p.chat_options = Block(options); box.addWidget(p.chat_options); p.chat_options.vanish()

    # stages
    stages = QFrame(); stages.setObjectName('chatCard'); stages.setFixedWidth(CARD_W)
    sb = QVBoxLayout(stages); sb.setContentsMargins(14, 12, 14, 12); sb.setSpacing(10)
    p.chat_stage_audio = StageRow(tr('Preparando o áudio')); sb.addWidget(p.chat_stage_audio)
    p.chat_stage_text = StageRow(tr('Transcrevendo')); sb.addWidget(p.chat_stage_text)
    p.chat_stage_words = StageRow(tr('Alinhando as palavras')); sb.addWidget(p.chat_stage_words)
    p.chat_stage_voices = StageRow(tr('Detectando locutores')); sb.addWidget(p.chat_stage_voices)
    # c036 (canvas "Transcrição v2"): one line (the step being done, % and time left), the bar, and the steps as
    # dots side by side; the rows above stay as the state they read from (hidden)
    for row in (p.chat_stage_audio, p.chat_stage_text, p.chat_stage_words, p.chat_stage_voices): row.setParent(None); row.hide()
    head = QHBoxLayout(); head.setSpacing(10); p.chat_now_mark = StageMark(); head.addWidget(p.chat_now_mark)
    p.chat_now = QLabel(''); p.chat_now.setObjectName('stageText'); head.addWidget(p.chat_now, 1)
    p.chat_now_right = QLabel(''); p.chat_now_right.setObjectName('monoSmall'); head.addWidget(p.chat_now_right); sb.addLayout(head)
    p.chat_bar = GradientProgress(); sb.addWidget(p.chat_bar)
    p.chat_dots = StepDots(); sb.addWidget(p.chat_dots)
    tail = QHBoxLayout(); tail.setSpacing(10)
    p.chat_stage_note = QLabel(''); p.chat_stage_note.setObjectName('replyMuted'); p.chat_stage_note.setWordWrap(True); tail.addWidget(p.chat_stage_note, 1)
    p.chat_cancel = QPushButton(tr('Cancelar')); p.chat_cancel.setObjectName('pillSmall'); p.chat_cancel.setFixedHeight(30)
    p.chat_cancel.setCursor(Qt.CursorShape.PointingHandCursor); p.chat_cancel.clicked.connect(p.cancel); tail.addWidget(p.chat_cancel)
    p.chat_retry = QPushButton(tr('Tentar de novo')); p.chat_retry.setObjectName('pillSmall'); p.chat_retry.setFixedHeight(30)
    p.chat_retry.setCursor(Qt.CursorShape.PointingHandCursor); p.chat_retry.clicked.connect(lambda: transcribe(p)); tail.addWidget(p.chat_retry); p.chat_retry.hide()
    sb.addLayout(tail)
    p.chat_stages = Block(stages); box.addWidget(p.chat_stages); p.chat_stages.vanish()

    # the voices could not be separated: the text still comes
    banner = QFrame(); banner.setObjectName('warnCard'); banner.setFixedWidth(CARD_W)
    bl = QHBoxLayout(banner); bl.setContentsMargins(14, 10, 14, 10); bl.setSpacing(10)
    text = QLabel(tr('O texto está pronto, mas não consegui separar as vozes. As falas ficaram sem locutor.')); text.setObjectName('warnText'); text.setWordWrap(True); bl.addWidget(text, 1)
    p.chat_warn = Block(banner); box.addWidget(p.chat_warn); p.chat_warn.vanish()

    # the review: the page's own work area (player, text, review), wider
    # v1.0.6.1: the review is a toolbox (canvas "Transcrever — caixa de ferramentas"): the page's own tools in
    # cards that can be moved, resized, added and removed; the arrangement is kept for the next transcription
    review = QWidget(); rb = QVBoxLayout(review); rb.setContentsMargins(0, 0, 0, 0); rb.setSpacing(8)
    p.chat_review_box = rb
    p.chat_is_wide = True   # v1.0.6.1 (c021): one width only - the wide one (the Largura normal button is gone)
    p.chat_wide = QPushButton(tr('Largura normal') if p.chat_is_wide else tr('Mais espaço')); p.chat_wide.setObjectName('pillSmall'); p.chat_wide.setFixedHeight(30)
    p.chat_wide.setCursor(Qt.CursorShape.PointingHandCursor); p.chat_wide.clicked.connect(lambda: toggle_wide(p))
    from .transcription_toolbox import Toolbox
    p.toolbox = Toolbox(p.window.store, tool_contents(p)); p.toolbox.wide = True; p.chat_wide.hide()
    # c036 (canvas "Transcrição v2"): the box is a layer in front of the conversation (the conversation steps back);
    # the conversation keeps a card "Transcrição de … · Abrir" in its place
    p.chat_layer = QWidget(shell); p.chat_layer.hide(); lb = QVBoxLayout(p.chat_layer); lb.setContentsMargins(0, 0, 0, 0); lb.addWidget(p.toolbox)
    p.chat_layer_open = False
    p.toolbox.back_button.show(); p.toolbox.back_button.clicked.connect(lambda: close_layer(p))
    p.chat_done = DoneCard(); p.chat_done.opened.connect(lambda: open_layer(p)); rb.addWidget(p.chat_done)
    p.chat_review = Block(review); box.addWidget(p.chat_review); p.chat_review.vanish()

    shell.result = Block(holder); shell.shelf_box.addWidget(shell.result)
    shell.snapshot = lambda: snapshot(p)
    shell.thread.viewport().installEventFilter(_Resizer(p))
    shell.placed.connect(lambda: fit_review(p))   # follows the widening frame by frame (no squeezed review)

    original = p.handle_event
    def handle(event):
        original(event)
        try: on_event(p, event); compact_stages(p)
        except Exception as exc:   # the conversation must never break the engine
            p.log.appendPlainText('chat: ' + str(exc))
    p.handle_event = handle
    original_load = p.load_project
    def load_project(path):
        result = original_load(path); p.chat_dirty = False
        try: opened(p)
        except Exception as exc: p.log.appendPlainText('chat: ' + str(exc))
        return result
    p.load_project = load_project
    # c036: unsaved corrections are known (asked about before another link takes the place)
    p.chat_dirty = False
    original_change = p.review_change
    def review_change():
        original_change(); p.chat_dirty = True
    p.review_change = review_change
    original_save = p.save_project
    def save_project():
        original_save(); p.chat_dirty = False
    p.save_project = save_project
    if hasattr(p.preview, 'pick_speaker'): p.preview.pick_speaker = lambda row, point: speaker_menu(p, row, point)
    original_finished = p.finished
    def finished(code, status=None):
        original_finished(code, status)
        try: on_finished(p)
        except Exception as exc: p.log.appendPlainText('chat: ' + str(exc))
    p.finished = finished
    return shell


class _Resizer(QWidget):
    def __init__(self, p): super().__init__(); self.p = p
    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.Type.Resize: QTimer.singleShot(0, lambda: fit_review(self.p))
        return False


# ---------------------------------------------------------------------------- helpers
def saved_terms(p):
    import json
    try: value = json.loads(p.window.store.get(TERMS_KEY, '[]') or '[]')
    except (TypeError, ValueError): value = []
    return [str(v) for v in value if isinstance(v, str)][:40]


def save_terms(p, terms):
    import json
    try: p.window.store.set(TERMS_KEY, json.dumps(list(terms)[:40], ensure_ascii=False))
    except Exception: pass


def refresh_folder(p):
    path = p.destination.text().strip(); name = Path(path).name or path
    p.chat_folder.setText(tr('Salva em {p}').format(p=name)); p.chat_folder.setToolTip(path)


def slide(widget, show, duration=None):
    """Show or hide a row by growing or shrinking its height, so what is under it moves along instead of jumping."""
    from .chat_widgets import animate, EASE
    if show == (widget.isVisible() and widget.maximumHeight() > 0): return
    full = max(1, widget.sizeHint().height())
    if show: widget.setMaximumHeight(0); widget.show()
    def step(t): widget.setMaximumHeight(int(full * (t if show else 1 - t)))
    def done():
        widget.setMaximumHeight(16777215)
        if not show: widget.hide()
    animate(widget, duration or (M.MEDIUM if show else M.FAST), step, M.smooth(), done=done)   # c037


def part_changed(p, index):
    clip = index == 1
    p.range_enabled.setChecked(clip); swing(p.chat_range, clip)   # c038: opens and closes without squashing (canvas "Pulos parte 2")
    if clip:
        duration = float((p.metadata_event or {}).get('duration') or 0)
        from .partial_download import timestamp
        if not p.range_end.text().strip() and duration:
            p.range_start.setText(timestamp(0)); p.range_end.setText(timestamp(min(60, int(duration))))
        sync_range(p)


def sync_range(p):
    from .chat_download import mmss
    from .advanced_runtime import parse_time
    a = parse_time(p.range_start.text()) or 0; b = parse_time(p.range_end.text())
    p.chat_from.set_value(mmss(a)); p.chat_to.set_value(mmss(b) if b is not None else '')
    p.chat_range_note.setText(tr('{d} de áudio').format(d=_duration(b - a)) if b is not None and b > a else tr('Intervalo inválido'))


def preview_range(p):
    """While typing: the duration note updates at once (the fields are applied on Enter or leaving)."""
    from .advanced_runtime import parse_time
    total = float((p.metadata_event or {}).get('duration') or 0)
    a = parse_time(p.chat_from.text()); b = parse_time(p.chat_to.text())
    if a is None or b is None: return
    if total: a, b = min(a, total), min(b, total)
    p.chat_range_note.setText(tr('{d} de áudio').format(d=_duration(b - a)) if b > a else tr('Intervalo inválido'))


def _duration(value):
    from .chat_download import human_duration
    return human_duration(value)


def range_typed(p, which, value):
    from .partial_download import timestamp
    from .advanced_runtime import parse_time
    if value is not None:
        total = float((p.metadata_event or {}).get('duration') or 0)
        if total: value = max(0.0, min(value, total))
        a = parse_time(p.range_start.text()) or 0; b = parse_time(p.range_end.text()) or (total or value + 1)
        if which == 'start': a = min(value, max(0.0, b - 1))
        else: b = max(value, a + 1)
        p.range_start.setText(timestamp(a)); p.range_end.setText(timestamp(b))
    sync_range(p)


def snapshot(p):
    """What an earlier link keeps in the conversation once a new one is sent.
    c036: a live card - Abrir reopens that transcription; with unsaved corrections it asks, right there, whether to
    save them (Salvar / Descartar)."""
    title = p.chat_title.text()
    if not title: return None
    project = getattr(p, 'project', None); path = getattr(p, 'project_path', None)
    if not project or not path:
        label = QLabel(tr('Transcrição de "{t}" — está no Histórico.').format(t=title)); label.setObjectName('replyMuted'); label.setWordWrap(True)
        return label
    card = DoneCard(); card.set_info(title, p.chat_done.length)
    def reopen():
        if p.busy(): return
        try: p.load_project(str(path))
        except Exception as exc: p.log.appendPlainText('chat: ' + str(exc))
    card.opened.connect(reopen)
    if getattr(p, 'chat_dirty', False):
        import copy
        kept = copy.deepcopy(project)
        def save():
            from . import transcription_project as data
            try: data.save(kept, path); card.answered(tr('Alterações salvas · está no Histórico'))
            except (OSError, ValueError) as exc: card.answered(message(str(exc)))
        card.ask(title, save, lambda: card.answered(tr('Alterações descartadas · está no Histórico')))
    p.chat_dirty = False
    return card


def choose(p):
    if p.busy(): return
    from PySide6.QtWidgets import QFileDialog
    filters = tr('Arquivos de áudio e vídeo') + ' (*.mp4 *.mkv *.mov *.webm *.avi *.mp3 *.wav *.m4a *.flac *.opus);;' + tr('Todos os arquivos') + ' (*)'
    path, _ = QFileDialog.getOpenFileName(p, tr('Selecionar arquivo para transcrever'), '', filters)
    if path: send_file(p, path)


def send_file(p, path):
    if getattr(p, 'chat_layer_open', False): close_layer(p, lambda: send_file(p, path)); return
    if p.busy(): return
    from .tutorials import mark_used
    mark_used(p.window, 'transcribe')   # c052
    p.source.setCurrentIndex(p.source.findData('local'))
    p.local_path = str(Path(path).resolve()); p.local_file.setText(Path(path).name); p.local_file.setToolTip(p.local_path)
    begin(p, tr('Arquivo'), Path(path).name)
    p.start('analyze')
    if not p.busy(): failed(p, p.status.text())


def send(p, text):
    if getattr(p, 'chat_layer_open', False):   # c036: the box steps back, the conversation returns, then the new link
        p.chat.composer.field.clear(); close_layer(p, lambda: send(p, text)); return
    if p.busy():
        if getattr(p, 'current_action', '') == 'transcribe' and text.strip():   # c036: the next one waits its turn
            p.chat_pending = text.strip(); p.chat.composer.field.clear()
            p.chat_stage_note.setText(tr('Próximo da fila: começa quando este terminar.')); return
        return
    candidate = Path(text.strip().strip('"').strip("'")).expanduser()
    if text.strip().startswith('/') and candidate.is_file(): send_file(p, str(candidate)); return
    from .catalog import validate_url
    try: validate_url(text)
    except ValueError as exc:
        warning = message(str(exc))
        if p.chat.state == 'hero': p.chat.warn(warning)
        else: failed(p, warning, link=text)
        return
    from .chat_download import source_name
    p.source.setCurrentIndex(p.source.findData('url')); p.url.setText(text)
    begin(p, source_name(text), text)
    p.start('analyze')
    if not p.busy(): failed(p, p.status.text())


def begin(p, source, link):
    shell = p.chat
    # the earlier review leaves the conversation (its picture stays)
    if p.chat_review.shown: shelve_review(p)
    shell.begin(source, link)
    for block in (p.chat_options, p.chat_stages, p.chat_warn, p.chat_review): block.vanish()
    p.chat_title.setText(''); p.chat_meta.setText(''); p.chat_thumb.set_image(None); p.chat_thumb.set_badge('', None)
    p.chat_options_note.hide(); p.chat_speakers.set_index(0 if p.identify_speakers.isChecked() else 1)
    p.chat_part.set_index(0); p.range_enabled.setChecked(False); p.chat_range.hide()
    p.chat_count.set_index(max(0, min(4, int(p.expected_speakers.value() or 0)))); count_note(p)
    p.chat_count_row.setMaximumHeight(16777215); p.chat_count_row.setVisible(p.identify_speakers.isChecked())
    # c038 (canvas "Fim da transcrição"): the conversation keeps one width from start to end (it used to narrow here
    # and jump wide when the text was ready - the whole conversation moved 50 px sideways)


def failed(p, text, link=None):
    shell = p.chat
    if shell.turn is None and link: shell.begin('', link)
    shell.answered(); shell.intro.vanish(); shell.error_label.setText(tr('Não consegui analisar.') + ('\n' + text if text else ''))
    shell.error.appear(0); shell.to_bottom()


def show_source(p):
    event = p.metadata_event or {}
    from .chat_download import human_duration, mmss
    p.chat_title.setText(event.get('title') or '')
    bits = [message(event.get('platform') or '')]
    if event.get('duration'): bits.append(human_duration(event['duration']))
    p.chat_meta.setText(' · '.join(b for b in bits if b))
    p.chat_thumb.set_badge(mmss(event['duration']) if event.get('duration') else '', None)
    url = event.get('thumbnail')
    if url and hasattr(p.window, 'thumbnails'):
        p.chat_thumb.set_image(p.window.thumbnails.cached(url)); p.window.thumbnails.load(url, p.chat_thumb.set_image)


def transcribe(p):
    if p.busy(): return
    terms = p.chat_terms.value(); p.terms = terms; save_terms(p, terms)
    p.identify_speakers.setChecked(p.chat_speakers.index() == 0)
    p.chat_options_note.hide()
    p.start('transcribe')
    if not p.busy():
        p.chat_options_note.setText(p.status.text()); p.chat_options_note.show(); return
    shell = p.chat; shell.composer.set_busy(True)
    shell.intro_label.setText(tr('Transcrevendo…'))
    speakers = p.identify_speakers.isChecked(); advanced = p.advanced_requested()
    p.chat_stage_audio.set('run'); p.chat_stage_text.set('wait'); p.chat_stage_words.set('wait'); p.chat_stage_voices.set('wait')
    p.chat_stage_words.skip = not advanced; p.chat_stage_voices.skip = not speakers   # c036: hidden rows; the dots follow these
    p.chat_bar.set_value(0, True); p.chat_bar.show(); p.chat_stage_note.setText(''); p.chat_cancel.show(); p.chat_cancel.setEnabled(True); p.chat_retry.hide()
    p.chat_warn.vanish(); p.chat_review.vanish()
    compact_stages(p)
    p.chat_options.fold(); p.chat_stages.appear(M.STAGGER); shell.to_bottom()


def on_event(p, event):
    name = event.get('event'); shell = p.chat
    if name == 'metadata':
        show_source(p)
    elif name == 'analyzed':
        shell.answered(); show_source(p)
        shell.intro_label.setText(tr('Achei o áudio. Como você quer transcrever?'))
        p.chat_speakers.set_index(0 if p.identify_speakers.isChecked() else 1)
        shell.show_result(); p.chat_options.appear(M.MICRO + M.STAGGER, kind='grow')
    elif name == 'audio_progress':
        p.chat_stage_audio.set('run', right=f"{event['percent']:.0f}%" if event.get('percent') is not None else '')
        p.chat_bar.set_value((event.get('percent') or 0) / 100, event.get('percent') is None)
    elif name == 'stage':
        text = event.get('message', '')
        if text.startswith('Transcrevendo bloco'):
            p.chat_stage_audio.set('done'); part = text.replace('Transcrevendo bloco', '').strip(' …')
            p.chat_stage_text.set('run', tr('Transcrevendo · parte {n}').format(n=part.replace('/', tr(' de '))))
        elif text.startswith(('Carregando Whisper', 'CPU:')):
            p.chat_stage_audio.set('done'); p.chat_stage_text.set('run', tr('Transcrevendo · carregando o modelo'))
        elif text.startswith('Exportando'):
            p.chat_stage_text.set('done')
    elif name == 'transcription_progress':
        p.chat_stage_audio.set('done'); percent = event.get('percent')
        p.chat_stage_text.set('run', p.chat_stage_text.label.text() if p.chat_stage_text.mark.state == 'run' else None,
                              f'{percent:.0f}%' if percent is not None else '')
        p.chat_bar.set_value((percent or 0) / 100, percent is None)
    elif name == 'advanced_progress':
        stage = event.get('stage'); percent = event.get('percent')
        right = f'{percent:.0f}%' if percent is not None else ''
        if stage == 'extraction': p.chat_stage_audio.set('run', right=right)
        elif stage == 'transcription': p.chat_stage_audio.set('done'); p.chat_stage_text.set('run', right=right)
        elif stage == 'alignment': p.chat_stage_text.set('done'); p.chat_stage_words.set('run', right=right)
        elif stage == 'diarization':
            p.chat_stage_text.set('done'); p.chat_stage_words.set('done'); p.chat_stage_voices.set('run', right=right)
        elif stage in ('association', 'export'):
            p.chat_stage_text.set('done'); p.chat_stage_words.set('done')
            if p.chat_stage_voices.mark.state == 'run': p.chat_stage_voices.set('done')
        p.chat_bar.set_value((percent or 0) / 100, percent is None)
    elif name == 'speakers_failed':
        p.chat_stage_voices.set('fail', right=tr('não concluído'))
        p.chat_speakers_failed = True
    elif name == 'complete':
        for row in (p.chat_stage_audio, p.chat_stage_text, p.chat_stage_words):
            if row.mark.state != 'fail': row.set('done')
        if not getattr(p.chat_stage_voices, 'skip', False) and p.chat_stage_voices.mark.state != 'fail':
            if event.get('speakers_failed'): p.chat_stage_voices.set('fail', right=tr('não concluído'))
            else: p.chat_stage_voices.set('done')
        p.chat_bar.set_value(1.0); p.chat_bar.hide(); p.chat_cancel.hide()
        p.chat_stage_note.setText('')
        p.chat_failed_voices = bool(event.get('speakers_failed'))
    elif name in ('error', 'cancelled'):
        for row in (p.chat_stage_audio, p.chat_stage_text, p.chat_stage_words, p.chat_stage_voices):
            if row.mark.state == 'run': row.set('fail')
        p.chat_bar.hide(); p.chat_cancel.hide(); p.chat_retry.show()
        p.chat_stage_note.setText(message(event.get('message') or '') if name == 'error' else tr('Cancelado.'))
        shell.composer.set_busy(False)
        if getattr(p, 'current_action', 'transcribe') == 'analyze':
            failed(p, message(event.get('message') or ''))


def compact_stages(p):
    """c036: the stage card's single line and dots, read from the (hidden) stage rows."""
    if not hasattr(p, 'chat_dots'): return
    rows = [(p.chat_stage_audio, tr('Áudio')), (p.chat_stage_text, tr('Texto')), (p.chat_stage_words, tr('Palavras')), (p.chat_stage_voices, tr('Locutores'))]
    shown = [(r, n) for r, n in rows if not getattr(r, 'skip', False)]
    p.chat_dots.set_items([(n, r.mark.state) for r, n in shown])
    now = next((r for r, _ in shown if r.mark.state == 'run'), None) or next((r for r, _ in shown if r.mark.state == 'fail'), None)
    if now is None and all(r.mark.state == 'done' for r, _ in shown): now = shown[-1][0]
    if now is None: return
    p.chat_now.setText(now.label.text()); p.chat_now_right.setText(now.right.text())
    state = 'done' if all(r.mark.state == 'done' for r, _ in shown) else now.mark.state
    if p.chat_now_mark.state != state: p.chat_now_mark.set_state(state)


def on_finished(p):
    shell = p.chat; shell.composer.set_busy(False)
    pending = getattr(p, 'chat_pending', None)
    if pending:   # c036: the link sent during the transcription starts now
        p.chat_pending = None; QTimer.singleShot(1800, lambda: send(p, pending))
    if getattr(p, 'current_action', 'transcribe') != 'transcribe': return
    if getattr(p, 'terminal', None) not in ('completed', 'finished') or not getattr(p, 'project', None): return
    shell.intro_label.setText(tr('Pronto. Aqui está o texto — dá para ouvir, corrigir e cortar trechos por aqui.'))
    if getattr(p, 'chat_failed_voices', False): p.chat_warn.appear(M.MICRO)
    show_review(p)


def opened(p):
    """A result loaded outside the conversation flow (Histórico, Retomar, the Companion) opens in it too."""
    if not getattr(p, 'project', None) or p.chat_review.shown: return
    if p.busy() and getattr(p, 'current_action', 'transcribe') == 'transcribe': return   # the flow of this run shows it at the end
    shell = p.chat; source = p.project.get('source') or {}
    title = source.get('title') or tr('Transcrição')
    if shell.turn is None or shell.turn.has_result:
        shell.begin(tr('Transcrição'), source.get('url') or title)
        for block in (p.chat_options, p.chat_stages, p.chat_warn): block.vanish()
    shell.answered(); p.chat_title.setText(title)
    duration = float(((p.project.get('document') or {}).get('metadata') or {}).get('duration') or 0)
    from .chat_download import human_duration, mmss
    p.chat_meta.setText(human_duration(duration) if duration else ''); p.chat_thumb.set_badge(mmss(duration) if duration else '', None)
    shell.intro_label.setText(tr('Aqui está a transcrição — dá para ouvir, corrigir e cortar trechos por aqui.'))
    shell.show_result(); show_review(p)


def speaker_menu(p, row, point):
    """c036: the speaker of one speech, changed from its name in the text (a small menu with the speakers)."""
    if not getattr(p, 'project', None) or p.busy(): return
    from PySide6.QtWidgets import QMenu
    from . import transcription_project as data
    menu = QMenu(p)
    options = [(key, data.name(p.project, key, tr)) for key in data.active_speakers(p.project)] + [(None, tr('Sem locutor identificado'))]
    current = row.get('name')
    for key, name in options:
        action = menu.addAction(('✓  ' if name == current else '    ') + name)
        action.triggered.connect(lambda checked=False, key=key: (data.assign(p.project, list(row['group_ids']), key), p.review_change()))
    menu.exec(point)


def count_note(p):
    i = p.chat_count.index()
    p.chat_count_note.setText(tr('o Horizonte descobre sozinho') if i == 0 else (tr('separa em 1 pessoa') if i == 1 else tr('separa em {n} pessoas').format(n=i)))


def fold_terms(p):
    """c053: NOMES E TERMOS inside the options card opens and closes (the chevron turns, the field slides)."""
    from .chat_widgets import animate, calm
    opening = not p.chat_terms_inside_open; p.chat_terms_inside_open = opening; head = p.chat_terms_head; body = p.chat_terms
    head.setChecked(opening)
    if opening: body.setMaximumHeight(0); body.show()
    full = max(36, body.heightForWidth(max(1, body.width())) if body.hasHeightForWidth() else body.sizeHint().height())
    def step(t):
        k = t if opening else 1 - t
        head.angle = 90 * k; head.update(); body.setMaximumHeight(int(full * k))
    def done():
        body.setMaximumHeight(16777215)
        if not opening: body.hide()
    if calm(): step(1.0); done()
    else: animate(head, M.MEDIUM if opening else M.FAST, step, M.smooth(), done=done)
    if opening: QTimer.singleShot(0, body.field.setFocus)


def toggle_terms(p):
    """Nomes e termos opens and closes with a short movement (the chevron turns, the chips slide open)."""
    from .chat_widgets import animate
    opening = not p.chat_terms_open; p.chat_terms_open = opening; p.chat_terms_toggle.setChecked(opening)
    body = p.chat_terms_body; toggle = p.chat_terms_toggle
    if opening: body.setMaximumHeight(0); body.show()
    full = max(1, body.sizeHint().height())
    def step(t):
        k = t if opening else 1 - t
        toggle.angle = 90 * k; toggle.update(); body.setMaximumHeight(int(full * k))
    def done():
        if opening: body.setMaximumHeight(16777215)
        else: body.hide(); body.setMaximumHeight(16777215)
    from .chat_widgets import EASE
    animate(body if opening else toggle, M.MEDIUM if opening else M.FAST, step, M.smooth(), done=done)   # c037
    if opening: QTimer.singleShot(0, p.chat_terms.field.setFocus)


def tool_contents(p):
    """The page's own review widgets, one group per tool of the box."""
    def plain(widget):
        widget.setObjectName('plain'); widget.style().unpolish(widget); widget.style().polish(widget)
        if widget.layout() is not None: widget.layout().setContentsMargins(0, 0, 0, 0)
        return widget
    def group(*widgets, spacing=8, horizontal=False):
        holder = QWidget(); lay = (QHBoxLayout if horizontal else QVBoxLayout)(holder); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(spacing)
        for w in widgets:
            if isinstance(w, QLayout): lay.addLayout(w)
            else: w.setParent(None); lay.addWidget(w)
        return holder
    contents = {}
    p.review_player.setParent(None); contents['player'] = group(p.review_player)
    # the search gets its own full line (in a side column it was squeezed to "…"); the display options go under it
    p.search_row.setParent(None); p.search_text.setMinimumWidth(140)
    bar = QHBoxLayout(); bar.setSpacing(6)
    # c035: only Locutores and Timecodes under the search - the copy button and the replace row (Corrigir · Nesta
    # ocorrência · Em todas) leave the card; they wait in a hidden holder so nothing else breaks
    p.chat_parked = QWidget(); p.chat_parked.hide(); parked = QVBoxLayout(p.chat_parked)
    # c036: Locutores / Timecodes leave the search too (they only changed the side column; the names are changed
    # by clicking them in the text, the times are always there)
    for w in (p.copy_options, p.copy_button) + ((p.replace_row,) if hasattr(p, 'replace_row') else ()): w.setParent(p.chat_parked); parked.addWidget(w)
    contents['search'] = group(p.search_row)
    p.text_card.setParent(None); contents['text'] = group(p.text_card)
    for heading in p.review_panel.findChildren(QLabel):   # the card's title already says it
        if heading.objectName() == 'title' and heading.text() == tr('Fala selecionada'): heading.hide()
    # c036 (canvas "Transcrição v2"): who speaks goes to its own card (Locutor); Fala keeps the text and Corrigir fala
    p.assignment_box.setParent(None)
    p.review_panel.setParent(None); contents['fala'] = group(plain(p.review_panel))
    p.clip_title.hide(); p.clip_box.setParent(None)
    from . import clip_card
    clip_card.arrange(p)   # c035: option A - the strip, the times at its ends, one double button (no title)
    contents['trecho'] = group(plain(p.clip_box))
    p.chat_details = QLabel(''); p.chat_details.setObjectName('toolDetails'); p.chat_details.setWordWrap(True); p.chat_details.setTextFormat(Qt.TextFormat.RichText)
    p.chat_details.setProperty('i18n_verbatim', True)
    contents['detalhes'] = group(p.chat_details)   # (the technical log stays in the classic screen)
    p.speakers_heading.hide(); p.speaker_box.setParent(None)
    p.chat_no_speakers = QLabel(tr('As vozes não foram separadas nesta transcrição.')); p.chat_no_speakers.setObjectName('replyMuted'); p.chat_no_speakers.setWordWrap(True)
    names = QLabel(tr('Nomes')); names.setObjectName('replyMuted')
    p.chat_names_caption = names
    contents['locutores'] = group(p.assignment_box, names, plain(p.speaker_box), p.chat_no_speakers, spacing=10)
    from .review_video import ReviewVideo
    p.review_video = ReviewVideo(p); contents['video'] = group(p.review_video)
    return contents


def refresh_tools(p):
    project = getattr(p, 'project', None) or {}
    document = project.get('document') or {}; metadata = document.get('metadata') or {}; source = project.get('source') or {}
    from .chat_download import human_duration
    duration = float(metadata.get('duration') or 0)
    title = source.get('title') or tr('Transcrição')
    p.toolbox.meta.setText(title + (' · ' + human_duration(duration) if duration else ''))
    speakers = document.get('speakers') or {}
    p.chat_no_speakers.setVisible(not speakers); p.chat_names_caption.setVisible(bool(speakers))
    import html
    language = metadata.get('language') or (p.language.currentData() or '')
    names = {'pt': 'Português', 'en': 'Inglês', 'es': 'Espanhol'}
    terms = getattr(p, 'terms', None) or project.get('terms') or []
    rows = [(tr('Motor'), p.processor_label.text() or 'Whisper Turbo'),
            (tr('Idioma'), names.get(language, language) or tr('Automático')),
            (tr('Termos'), ', '.join(terms) if terms else '—'),
            (tr('Locutores'), (tr('Não separei as vozes') if getattr(p, 'chat_failed_voices', False) else
                               (str(len(speakers)) if speakers else tr('Não separados')))),
            (tr('Duração'), human_duration(duration) if duration else '—')]
    muted = T('text_ter')
    p.chat_details.setText('<table cellspacing="0" cellpadding="2">' + ''.join(
        '<tr><td style="color:%s;padding-right:12px">%s</td><td>%s</td></tr>' % (muted, html.escape(a), html.escape(str(b))) for a, b in rows) + '</table>')


def show_review(p):
    refresh_tools(p)
    from .review_video import local_video
    video = local_video(getattr(p, 'project', None))
    p.toolbox.show_video(video is not None); p.review_video.load(video)   # c036: a local video file shows its picture
    fit_review(p); p.toolbox.relayout()   # c045 (02/12): the conversation keeps Baixar's width (c039 widened it); the box opens over it with its own width
    # once the box is here, the options and the steps leave: only the video card and the box stay
    # c027: one thing at a time - the options fold away first, then the box rises in (a plain fade and lift, no
    # scaling of the large picture); the page's own relayout waits until the movement is over (it caused the stutter)
    from .chat_download import human_duration
    duration = float((((getattr(p, 'project', None) or {}).get('document') or {}).get('metadata') or {}).get('duration') or 0)
    p.chat_done.set_info(p.chat_title.text() or tr('Transcrição'), human_duration(duration) if duration else '')
    # c038 (canvas "Fim da transcrição → ferramenta"): one movement - the loading card itself turns into the result
    # (no fold and then a new card), and then that card grows into the box
    if getattr(p.chat_options, 'shown', False): p.chat_options.fold()
    if getattr(p.chat_stages, 'shown', False) and not getattr(p.chat_warn, 'shown', False):
        p.chat_stages.morph_into(p.chat_review); wait = M.MEDIUM + M.FAST
    else:
        if getattr(p.chat_stages, 'shown', False): p.chat_stages.fold()
        p.chat_review.appear(0); wait = M.SLOW
    p.chat.to_bottom()
    QTimer.singleShot(wait, lambda: open_layer(p))


def shelve_review(p):
    if getattr(p, 'chat_layer_open', False): close_layer(p, animate=False)
    p.chat_review.vanish()


class DoneCard(QFrame):
    """c036: "Transcrição de X · 30 s" with Abrir - what the conversation keeps of a transcription."""
    opened = Signal()
    def __init__(self):
        super().__init__(); self.setObjectName('chatCard'); self.setFixedWidth(CARD_W); self.length = ''
        box = QVBoxLayout(self); box.setContentsMargins(12, 10, 12, 10); box.setSpacing(10)
        row = QHBoxLayout(); row.setSpacing(12)
        from .visuals import icon
        mark = QLabel(); mark.setPixmap(icon('waveform', color=T('accent')).pixmap(18, 18)); mark.setFixedSize(30, 30)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter); mark.setObjectName('doneMark'); row.addWidget(mark)
        words = QVBoxLayout(); words.setSpacing(2)
        self.title = QLabel(''); self.title.setObjectName('cardTitle'); self.title.setProperty('i18n_verbatim', True); words.addWidget(self.title)
        self.note = QLabel(tr('Está no Histórico')); self.note.setObjectName('replyMuted'); words.addWidget(self.note)
        row.addLayout(words, 1)
        self.open_button = QPushButton(tr('Abrir')); self.open_button.setObjectName('pillSmall'); self.open_button.setFixedHeight(30)
        self.open_button.setCursor(Qt.CursorShape.PointingHandCursor); self.open_button.clicked.connect(self.opened.emit); row.addWidget(self.open_button)
        box.addLayout(row)
        self.question = QWidget(); q = QHBoxLayout(self.question); q.setContentsMargins(0, 0, 0, 0); q.setSpacing(8)
        self.question_text = QLabel(''); self.question_text.setObjectName('replyText'); self.question_text.setWordWrap(True); q.addWidget(self.question_text, 1)
        self.discard = QPushButton(tr('Descartar')); self.discard.setObjectName('pillSmall'); self.discard.setFixedHeight(30)
        self.keep = QPushButton(tr('Salvar')); self.keep.setObjectName('pillSmallPrimary'); self.keep.setFixedHeight(30)
        for b in (self.discard, self.keep): b.setCursor(Qt.CursorShape.PointingHandCursor); q.addWidget(b)
        box.addWidget(self.question); self.question.hide()
    def set_info(self, title, length):
        self.length = length or ''
        self.title.setText(tr('Transcrição de {t}').format(t=title) + (' · ' + self.length if self.length else ''))
    def ask(self, title, save, discard):
        self.question_text.setText(tr('Salvar as alterações em {t}?').format(t=title))
        self.keep.clicked.connect(save); self.discard.clicked.connect(discard); self.question.show()
    def answered(self, text):
        self.question.hide(); self.note.setText(text)


BOX_W = 1080   # c045: the transcription box's width - its own, not the conversation's


def layer_rect(p):
    shell = p.chat; w, h = shell.width(), shell.height()
    width = max(320, min(w - 48, BOX_W)); bottom = h - 58 - 22 - 8
    return QRect(int((w - width) / 2), 8, width, max(200, bottom - 8))


def place_layer(p):
    if not getattr(p, 'chat_layer', None): return
    r = layer_rect(p); p.chat_layer.setGeometry(r)
    back = getattr(p, 'chat_back', None)
    if back is not None and getattr(p, 'chat_layer_open', False) and back.size() != p.chat.thread.size():
        refresh_back(p)
    if p.toolbox.width() != r.width() or p.toolbox.height() != r.height():
        p.toolbox.setFixedSize(r.width(), r.height()); p.toolbox.board.resize(r.width(), max(1, r.height() - 54)); p.toolbox.relayout()


WINDOW_MIN = (850, 480)   # app/ui.py's own minimum


def keep_room(p):
    """c046 (user, 03/12): while the box is open the window cannot get smaller than what its tools need whole -
    it stops shrinking before any tool would show a scroll bar inside."""
    window = getattr(p, 'window', None); shell = getattr(p, 'chat', None)
    if window is None or shell is None or not getattr(p, 'chat_layer_open', False): return
    bw, bh = p.toolbox.need()
    box_w = min(BOX_W, bw); box_h = bh + 54                    # 54: the box's own header above the board
    dw = max(0, window.width() - shell.width()); dh = max(0, window.height() - shell.height())
    want = QSize(max(WINDOW_MIN[0], box_w + 48 + dw), max(WINDOW_MIN[1], box_h + 96 + dh))   # layer_rect's margins
    if window.minimumSize() != want: window.setMinimumSize(want)


def free_room(p):
    window = getattr(p, 'window', None)
    if window is not None: window.setMinimumSize(*WINDOW_MIN)


def keep_box_on_top(p):
    shell = p.chat; shell.composer.raise_()
    floor = getattr(shell.composer, 'shadow', None)
    if floor is not None: floor.stackUnder(shell.composer)


class Expander(QWidget):
    """c038: the card that grows into the box (and back). An opaque card frame from one rectangle to another,
    with the card's picture dissolving at the start and the box's picture appearing at the end - never two
    half see-through layers over the conversation ("um quadrado atrás que some")."""
    def __init__(self, host, card_rect, box_rect, card_pm, box_pm):
        super().__init__(host); self.a = QRectF(card_rect); self.b = QRectF(box_rect); self.card = card_pm; self.box = box_pm; self.t = 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.setGeometry(host.rect())
        self.fill_a = self.sample(card_pm); self.fill_b = self.sample(box_pm, self.fill_a.name())   # c039: never black

    @staticmethod
    def sample(pm, fallback=None):
        """The card's own colour: the first opaque pixel along the middle line (a transparent corner read as black)."""
        from PySide6.QtGui import QColor
        if pm is None or pm.isNull(): return QColor(fallback or '#1B1C20')
        image = pm.toImage(); y = image.height() // 2
        for x in range(int(6 * pm.devicePixelRatio()), min(image.width(), int(80 * pm.devicePixelRatio()))):
            colour = image.pixelColor(x, y)
            if colour.alpha() >= 250: colour.setAlpha(255); return colour
        return QColor(fallback or '#1B1C20')

    def k(self):   # opening eases out towards the box; closing eases out towards the card
        if getattr(self, 'closing', False): return 1 - M.smooth().valueForProgress(1 - self.t)
        return M.smooth().valueForProgress(self.t)

    def rect_now(self):
        k = self.k(); a, b = self.a, self.b
        return QRectF(a.x() + (b.x() - a.x()) * k, a.y() + (b.y() - a.y()) * k, a.width() + (b.width() - a.width()) * k, a.height() + (b.height() - a.height()) * k)

    def paintEvent(self, event):
        from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = self.rect_now(); k = self.k(); radius = 16 + (12 - 16) * k
        fa, fb = self.fill_a, self.fill_b
        fill = QColor(int(fa.red() + (fb.red() - fa.red()) * k), int(fa.green() + (fb.green() - fa.green()) * k), int(fa.blue() + (fb.blue() - fa.blue()) * k))
        path = QPainterPath(); path.addRoundedRect(r, radius, radius)
        p.fillPath(path, fill); p.setPen(QPen(QColor(255, 255, 255, 26), 1)); p.drawPath(path)
        p.setClipPath(path)
        card = max(0.0, 1 - self.t / .25)
        if card > 0 and self.card is not None: p.setOpacity(card); p.drawPixmap(r.topLeft(), self.card)
        box = max(0.0, min(1.0, (self.t - .6) / .4))
        if box > 0 and self.box is not None: p.setOpacity(box * box * (3 - 2 * box)); p.drawPixmap(r.topLeft(), self.box)


def card_rect(p, card):
    """Where the conversation's card is, in the shell (or a small rect at the bottom when it is out of sight)."""
    shell = p.chat
    try:
        if card is not None and card.isVisible() and card.width() > 0:
            top_left = card.mapTo(shell, QPoint(0, 0)); r = QRect(top_left, card.size())
            if shell.rect().intersects(r): return r
    except Exception: pass
    box = layer_rect(p); return QRect(box.x(), box.bottom() - 70, box.width(), 70)


BACK_DIM = .3   # c045 (canvas "Transcrição — abrir sem apagar a conversa", option B approved 02/12): how much of the conversation shows behind the box


def settle(widget):
    """c049 (user, 05/12): lay out what changed while the page was hidden (the transcribed video's card arrived on
    another tab) before taking its picture - a picture of the old layout made the card jump when the box closed."""
    from PySide6.QtCore import QCoreApplication, QEvent
    inner = widget.widget() if hasattr(widget, 'widget') and callable(widget.widget) else None
    for w in (inner, widget):
        if w is not None and w.layout() is not None: w.layout().activate()
    QCoreApplication.sendPostedEvents(None, int(QEvent.Type.LayoutRequest.value))


def page_shown(p):
    """The Transcrever page comes back on screen with the box open: the conversation behind it is pictured again."""
    if getattr(p, 'chat_layer_open', False) and getattr(p, 'chat_back', None) is not None:
        refresh_back(p)


def refresh_back(p):
    """The conversation's picture behind the open box (taken again when the window changes size)."""
    back = getattr(p, 'chat_back', None); thread = p.chat.thread
    if back is None: return
    was = thread.isVisible(); thread.show(); settle(thread)
    back.pixmap = thread.grab(); back._soft = None; back._soft_key = None
    if not was: thread.hide()
    back.setGeometry(thread.geometry()); back.update()


def make_back(p):
    from .chat_widgets import Ghost
    shell = p.chat; thread = shell.thread
    old = getattr(p, 'chat_back', None)
    if old is not None: old.hide(); old.deleteLater()
    was = thread.isVisible(); thread.show(); settle(thread); picture = thread.grab()
    if not was: thread.hide()
    back = Ghost(shell, picture); back.setGeometry(thread.geometry()); back.show()
    back.stackUnder(p.chat_layer); p.chat_back = back; thread.hide()
    return back


def drop_back(p):
    back = getattr(p, 'chat_back', None); p.chat_back = None
    if back is not None: back.hide(); back.deleteLater()


class Flight(QWidget):
    """c045: the box's cards leaving the conversation's card (and going back into it). Pictures only - the real
    box shows when they land - each card one STAGGER after the other; the box's frame (header) fades in with them."""
    def __init__(self, host, source, items, frame_pm, frame_rect, closing=False):
        super().__init__(host); self.source = QRectF(source); self.items = items; self.frame_pm = frame_pm
        self.frame_rect = QRectF(frame_rect); self.closing = closing; self.ms = 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.setGeometry(host.rect())

    @staticmethod
    def total(n): return M.MEDIUM + M.STAGGER * max(0, n - 1)

    def progress(self, i):
        n = len(self.items); order = (n - 1 - i) if self.closing else i
        local = max(0.0, min(1.0, (self.ms - order * M.STAGGER) / M.MEDIUM))
        return M.smooth().valueForProgress(local)

    def paintEvent(self, event):
        from PySide6.QtGui import QPainter
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # c046 (02/12): the box's header (Voltar, title, layout buttons) does not fade over the conversation - its
        # letters looked bad half-transparent on the blurred text behind; it goes at once when closing and comes with
        # the real box when the cards land
        p.setOpacity(1.0)
        src = self.source
        for i, (pm, rect) in enumerate(self.items):
            k = self.progress(i); k = (1 - k) if self.closing else k
            if k <= 0: continue
            r = QRectF(rect); s0 = max(.2, min(src.width() / max(1, r.width()), src.height() / max(1, r.height())))
            s = s0 + (1 - s0) * k
            cx = src.center().x() + (r.center().x() - src.center().x()) * k; cy = src.center().y() + (r.center().y() - src.center().y()) * k
            p.setOpacity(min(1.0, k / .55))
            p.save(); p.translate(cx, cy); p.scale(s, s); p.drawPixmap(QPointF(-r.width() / 2, -r.height() / 2), pm); p.restore()


def flight_items(p):
    """Pictures of the box's visible cards where they sit, and of the box without them (header, frame)."""
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QEvent
    from .chat_widgets import picture
    shell = p.chat; layer = p.chat_layer
    QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
    cards = [c for c in p.toolbox.cards.values() if c.isVisible() and c.width() > 0]
    cards.sort(key=lambda c: (c.mapTo(shell, QPoint(0, 0)).x() // 40, c.mapTo(shell, QPoint(0, 0)).y()))
    items = [(picture(c), QRect(c.mapTo(shell, QPoint(0, 0)), c.size())) for c in cards]
    for c in cards: c.hide()
    frame_pm = picture(layer)
    for c in cards: c.show()
    return items, frame_pm, layer.geometry()


def open_layer(p, animate=True, origin=None):
    """c038: the box opens from the conversation's card. c045 (canvas "Transcrição — abrir sem apagar a conversa",
    option B, 02/12): the conversation stays behind - dimmed and a little out of focus - and the box's cards come out
    of the card one after the other (no more empty dark box growing over a conversation that disappeared)."""
    if getattr(p, 'chat_layer_open', False) or not getattr(p, 'project', None): return
    from .chat_widgets import animate as run, calm
    shell = p.chat; thread = shell.thread; layer = p.chat_layer
    origin = origin if origin is not None else p.chat_done
    start = card_rect(p, origin)
    from .tutorials import first_box_setup
    first_box_setup(p)   # c053: the first box's default setup before it is laid out (after, the cards jumped)
    p.chat_layer_open = True; shell.layer_open = True; place_layer(p)
    p.toolbox.on_need = lambda: keep_room(p); keep_room(p)   # c046: the window keeps room for the tools
    def tips():   # c052: the first box: the invitation to its tour; later, a "Novo" stop for a card an update brought
        if getattr(p, 'chat_layer_open', False):
            from .tutorials import box_opened
            box_opened(p)
    QTimer.singleShot(1200 if animate else 300, tips)
    back = make_back(p)
    if not animate or calm() or not shell.isVisible():
        back.opacity = BACK_DIM; back.blur = 1.0; back.update(); box_depth(p, 1.0)
        layer.show(); layer.raise_(); keep_box_on_top(p); return
    layer.show(); layer.raise_(); p.toolbox.relayout()
    items, frame_pm, frame_rect = flight_items(p); layer.hide()
    flight = Flight(shell, start, items, frame_pm, frame_rect); flight.show(); flight.raise_(); keep_box_on_top(p)
    total = Flight.total(len(items))
    def step(t):
        flight.ms = t * total; flight.update()
        k = M.smooth().valueForProgress(min(1.0, t * total / M.MEDIUM))
        back.opacity = 1 - (1 - BACK_DIM) * k; back.blur = k; back.update(); box_depth(p, k)
    def done():
        back.opacity = BACK_DIM; back.blur = 1.0; back.update(); box_depth(p, 1.0)
        flight.hide(); flight.deleteLater(); layer.show(); layer.raise_(); keep_box_on_top(p)
    step(0.0)
    run(flight, total, step, QEasingCurve(QEasingCurve.Type.Linear), done=done)


def box_depth(p, k):
    """c054: the transcription box open is the deepest step: the dots go one step further back and fainter."""
    backdrop = getattr(p.window, 'backdrop', None)
    if backdrop is not None: backdrop.follow(p.chat, box=k)


def close_layer(p, then=None, animate=True, origin=None):
    """The way back: the cards go back into the card they came from; the conversation comes into focus again."""
    if not getattr(p, 'chat_layer_open', False):
        if then: then()
        return
    from .chat_widgets import animate as run, calm
    shell = p.chat; thread = shell.thread; layer = p.chat_layer
    origin = origin if origin is not None else p.chat_done
    p.chat_layer_open = False; shell.layer_open = False
    p.toolbox.on_need = None; free_room(p)
    back = getattr(p, 'chat_back', None)
    if not animate or calm() or not shell.isVisible() or back is None:
        layer.hide(); drop_back(p); thread.show(); keep_box_on_top(p); box_depth(p, 0.0)
        if then: then()
        return
    refresh_back(p)   # c049: the picture that fades back in is the conversation as it is now (no jump at the end)
    items, frame_pm, frame_rect = flight_items(p); layer.hide()
    thread.show(); settle(thread); end = card_rect(p, origin); thread.hide()
    flight = Flight(shell, end, items, frame_pm, frame_rect, closing=True); flight.show(); flight.raise_(); keep_box_on_top(p)
    total = Flight.total(len(items))
    def step(t):
        flight.ms = t * total; flight.update()
        k = M.smooth().valueForProgress(max(0.0, min(1.0, (t * total - M.STAGGER) / M.MEDIUM)))
        back.opacity = BACK_DIM + (1 - BACK_DIM) * k; back.blur = 1 - k; back.update(); box_depth(p, 1 - k)
    def done():
        flight.hide(); flight.deleteLater(); drop_back(p); thread.show(); keep_box_on_top(p); box_depth(p, 0.0)
        if then: then()
    step(0.0)
    run(flight, total, step, QEasingCurve(QEasingCurve.Type.Linear), done=done)


def toggle_wide(p):
    p.chat_is_wide = not p.chat_is_wide; p.toolbox.wide = p.chat_is_wide
    try: p.window.store.set(WIDE_KEY, '1' if p.chat_is_wide else '0')
    except Exception: pass
    p.chat.set_wide(p.chat_is_wide); p.chat_wide.setText(tr('Largura normal') if p.chat_is_wide else tr('Mais espaço'))
    QTimer.singleShot(M.SLOW, lambda: (fit_review(p), p.update_layout_size()))


def fit_review(p):
    """The box fills the visible height and the conversation's width - recomputed on every frame of the widening."""
    if not getattr(p, 'chat', None) or not hasattr(p, 'toolbox'): return
    if getattr(p, 'chat_layer', None) is not None: place_layer(p); return   # c036: the box is a layer
    under = p.chat.col.contentsMargins().bottom() - 24   # c035: the conversation now runs under the box (same room as before)
    height = max(460, p.chat.thread.viewport().height() - under - 70)
    width = max(320, p.chat.docked_width() - 6 - 34)
    if p.toolbox.width() != width or p.toolbox.height() != height:
        p.toolbox.setFixedSize(width, height); p.toolbox.board.resize(width, max(1, height - 54)); p.toolbox.relayout()


def new_conversation(p):
    if p.busy(): return
    if p.chat_review.shown: shelve_review(p)
    p.chat.reset(); p.chat.set_wide(False)   # c039: a new conversation starts again at Baixar's width (it widens with its first transcription)
    p.reset_project() if hasattr(p, 'reset_project') else None
