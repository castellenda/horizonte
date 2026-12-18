"""v1.0.6: the conversation frame shared by the sections that work like a chat (Imagens; Transcrever
in 1.0.7): a headline and the link box in the centre that slides down to the bottom when a link is
sent, the link as a message on the right and Horizonte's reply on the left (avatar, "thinking" with
the passing light and the skeleton lines, then whatever the section puts in the reply).

Baixar (chat_download.py) has its own copy of this frame with its extra parts (chips, recent
downloads); the geometry and the motion are the same."""
from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget, QGraphicsOpacityEffect

from . import motion as M
from .chat_widgets import Block, BotAvatar, Bubble, Composer, DOCK, ReplyText, ShimmerText, Skeleton, animate, calm
from .i18n import tr

COLUMN = 760


class Turn(QWidget):
    """One link and its reply. Earlier turns stay in the conversation; the live result of the section
    (`shell.result`) is lent to the newest one, and the older ones keep a picture of what they showed."""
    def __init__(self, shell, source, link, think_text):
        super().__init__(); self.shell = shell; self.link = link
        box = QVBoxLayout(self); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(22)
        row = QHBoxLayout(); row.addStretch(1); self.bubble = Bubble(); self.bubble.set_link(source, link); row.addWidget(self.bubble)
        holder = QWidget(); holder.setLayout(row); self.user_block = Block(holder); box.addWidget(self.user_block)
        bot = QWidget(); bot_row = QHBoxLayout(bot); bot_row.setContentsMargins(0, 0, 0, 0); bot_row.setSpacing(10)   # v1.0.6.1: the mark closer to the reply
        self.avatar = BotAvatar(); bot_row.addWidget(self.avatar, 0, Qt.AlignmentFlag.AlignTop)
        self.reply_widget = QWidget(); self.reply = QVBoxLayout(self.reply_widget); self.reply.setContentsMargins(0, 1, 0, 0); self.reply.setSpacing(14)
        bot_row.addWidget(self.reply_widget, 1); self.bot_block = Block(bot); box.addWidget(self.bot_block)
        think = QWidget(); tb = QVBoxLayout(think); tb.setContentsMargins(0, 0, 0, 0); tb.setSpacing(9)
        self.think_text = ShimmerText(think_text); tb.addWidget(self.think_text)
        for fraction in (.92, .76, .54): tb.addWidget(Skeleton(fraction))
        self.think = Block(think); self.reply.addWidget(self.think)
        self.intro_label = ReplyText()   # c028: in a balloon whose tail points at the logo
        self.intro = Block(self.intro_label); self.reply.addWidget(self.intro)
        self.slot = self.reply.count()   # where the live result goes
        error = QWidget(); el = QVBoxLayout(error); el.setContentsMargins(0, 0, 0, 0); el.setSpacing(10)
        self.error_label = ReplyText(); el.addWidget(self.error_label)
        from PySide6.QtWidgets import QPushButton
        again = QPushButton(tr('Tentar de novo')); again.setObjectName('pillSmall'); again.setFixedHeight(34); again.setCursor(Qt.CursorShape.PointingHandCursor)
        again.clicked.connect(lambda: shell.sent.emit(self.link)); er = QHBoxLayout(); er.addWidget(again); er.addStretch(1); el.addLayout(er)
        self.error = Block(error); self.reply.addWidget(self.error)
        self.has_result = False


class ChatShell(QWidget):
    sent = Signal(str)
    placed = Signal()   # v1.0.6.1: after every layout pass (the Transcrever box follows the widening)

    def __init__(self, parent, headline, placeholder, hint, plus_tip=None, think_text=None):
        super().__init__(parent); self.setObjectName('mainPage'); self.dock = 0.0; self._moving = None; self.state = 'hero'; self.cap = COLUMN
        self.think_label = think_text or tr('Analisando o link…'); self.turn = None; self.turns = []
        self.snapshot = None   # callable returning a QWidget that pictures the live result (set by the section)
        self.thread = QScrollArea(self); self.thread.setWidgetResizable(True); self.thread.setFrameShape(QFrame.Shape.NoFrame)
        self.thread.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QWidget(); holder.setObjectName('mainPage'); self.thread.setWidget(holder)
        centre = QHBoxLayout(holder); centre.setContentsMargins(0, 0, 0, 0); centre.addStretch(1)
        self.column = QWidget(); self.column.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        centre.addWidget(self.column); centre.addStretch(1)
        col = self.col = QVBoxLayout(self.column); col.setContentsMargins(6, 32, 0, 24); col.setSpacing(34); col.addStretch(1)
        self.shelf = QWidget(self); self.shelf.hide(); self.shelf_box = QVBoxLayout(self.shelf)
        bar = self.thread.verticalScrollBar(); bar.rangeChanged.connect(self.keep_bottom)
        bar.sliderMoved.connect(lambda value: setattr(self, 'follow_bottom', value >= bar.maximum() - 40))

        self.headline = QLabel(headline, self); self.headline.setObjectName('heroTitle'); self.headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.composer = Composer(placeholder, plus_tip or ''); self.composer.setParent(self); self.composer.sent.connect(self.send)
        self.hint = QLabel(hint, self); self.hint.setObjectName('replyMuted'); self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter); self.hint.setWordWrap(True)
        self.hint_text = hint; self.result = None
        from .chat_widgets import ComposerRest
        self.rester = ComposerRest(self); self.place()

    def __getattr__(self, name):
        """bubble, think, intro, intro_label, error, error_label, reply… of the newest turn."""
        turn = self.__dict__.get('turn')
        if turn is not None:
            try: return getattr(turn, name)
            except AttributeError: pass
        raise AttributeError(name)

    # ------------------------------------------------------------------ geometry
    def resizeEvent(self, event): super().resizeEvent(event); self.place()

    def docked_width(self):
        return max(320, min(self.width() - 48, self.cap))

    def set_wide(self, wide, width=1080, instant=False):
        """v1.0.6.1 (Transcrever): more room for the text - the conversation and the box widen together."""
        target = width if wide else COLUMN
        if target == self.cap: return
        if instant: self.cap = target; self.place(); return
        start = self.cap
        def step(t): self.cap = int(start + (target - start) * t); self.place()
        animate(self, M.MEDIUM, step, M.smooth())

    def reply_width(self):
        return max(320, self.docked_width() - 6 - 46)

    def place(self):
        w, h = self.width(), self.height(); t = self.dock
        width = min(w - 48, int(680 + (self.cap - 680) * t)); ch = 58
        hero_top = max(150, int(h * 0.36)); docked_top = h - ch - 22
        top = int(hero_top + (docked_top - hero_top) * t)
        self.place_composer(QRect(int((w - width) / 2), top, width, ch))
        self.column.setFixedWidth(self.docked_width())   # the mark lines up with the box's left edge
        self.headline.setGeometry(0, hero_top - 76 - int(20 * t), w, 44)
        self.hint.setGeometry(int((w - 680) / 2), top + ch + 16 + int(10 * t), 680, 40)
        # c035: the conversation runs under the box and fades into the floor behind it (it was cut at the box's top edge);
        # the column keeps the same room at its end, so the last message still stops above the box
        self.thread.setGeometry(0, 0, w, h); under = h - max(0, docked_top - 8)
        if self.col.contentsMargins().bottom() != 24 + under: self.col.setContentsMargins(6, 32, 0, 24 + under)
        for widget, value in ((self.headline, 1 - t), (self.hint, 1 - t), (self.thread, t)): self.fade(widget, value, self)
        if self.__dict__.get('peek') is not None:   # c052: "Ver como funciona" under the hint, until the tool is used once
            from .tutorials import place_peek
            place_peek(self, top + ch + 64 + int(10 * t), 0.0 if getattr(self, 'layer_open', False) else 1 - t, lambda wd, v: self.fade(wd, v, self))
        if getattr(self, 'layer_open', False): self.thread.hide()   # c036: the transcription box is in front (the conversation stepped back)
        self.composer.raise_()
        floor = getattr(self.composer, 'shadow', None)
        if floor is not None: floor.stackUnder(self.composer)   # c035: the floor stays between the conversation and the box
        backdrop = getattr(self.window(), 'backdrop', None)   # c054: the dots step back with the box going down
        if backdrop is not None: backdrop.follow(self, sent=t, travel=docked_top - hero_top)
        self.placed.emit()

    def place_composer(self, open_rect):
        """c025: the box in its fixed band at the bottom - open, or resting as a small line (ComposerRest)."""
        rester = self.__dict__.get('rester')
        r = rester.shape(open_rect) if rester is not None else open_rect
        self.composer.setFixedHeight(max(1, r.height())); self.composer.setGeometry(r)

    @staticmethod
    def fade(widget, value, host=None):
        if isinstance(widget, QScrollArea): widget.setVisible(value > 0.01); return   # never an effect over the conversation
        from .chat_widgets import fades, snapshot_fade
        if not fades():   # v1.0.6.1: the Mac fades a picture of the widget (no graphics effect)
            if host is not None: snapshot_fade(host, widget, value)
            else: widget.setVisible(value > 0.01)
            return
        widget.setVisible(value > 0.01)
        if value >= 0.999:
            if widget.graphicsEffect() is not None: widget.setGraphicsEffect(None)
            return
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect): effect = QGraphicsOpacityEffect(widget); widget.setGraphicsEffect(effect)
        effect.setOpacity(max(0.0, value))

    def set_dock(self, docked, animate_it=True):
        target = 1.0 if docked else 0.0
        if self._moving is not None: self._moving.stop(); self._moving = None
        self.composer.hero = not docked; self.composer.refresh_send(); self.composer.update()
        if not animate_it or calm() or not self.isVisible():
            self.dock = target; self.place(); return
        start = self.dock
        self._moving = animate(self, M.MEDIUM, lambda t: (setattr(self, 'dock', start + (target - start) * t), self.place()), M.smooth(),
                               done=lambda: setattr(self, '_moving', None))
        rester = self.__dict__.get('rester')
        if docked and rester is not None: rester.dock_with(M.MEDIUM, M.smooth())   # c026: down and into the pill together

    def keep_bottom(self, low, high):
        if getattr(self, 'follow_bottom', True): self.thread.verticalScrollBar().setValue(high)

    def to_bottom(self):
        from PySide6.QtCore import QTimer
        from .chat_widgets import glide_to_bottom
        self.follow_bottom = True; bar = self.thread.verticalScrollBar(); glide_to_bottom(bar, self)   # c035: smooth, no jump
        QTimer.singleShot(M.SLOW, lambda: glide_to_bottom(bar, self, M.FAST) if getattr(self, 'follow_bottom', True) else None)

    # ------------------------------------------------------------------ exchange
    def send(self):
        text = self.composer.field.text().strip()
        if not text:
            from PySide6.QtWidgets import QApplication
            text = QApplication.clipboard().text().strip()
        if text: self.sent.emit(text)
        else: self.composer.field.setFocus()

    def warn(self, text):
        """A message under the box on the start screen."""
        self.hint.setText(text); self.hint.setProperty('error', bool(text)); self.hint.style().unpolish(self.hint); self.hint.style().polish(self.hint)

    def freeze(self, turn):
        """The live result leaves `turn`; a picture of it stays there."""
        if turn is None or self.result is None or turn.reply.indexOf(self.result) < 0: return
        if turn.has_result and self.result.shown and self.snapshot is not None:
            picture = self.snapshot()
            if picture is not None: turn.reply.insertWidget(turn.reply.indexOf(self.result), picture)
        self.result.vanish(); self.shelf_box.addWidget(self.result)

    def begin(self, source, link, blocks=()):
        self.warn(''); self.hint.setText(self.hint_text)
        self.freeze(self.turn)
        turn = Turn(self, source, link, self.think_label)
        self.col.insertWidget(self.col.count() - 1, turn); self.turns.append(turn); self.turn = turn
        if self.result is not None: turn.reply.insertWidget(turn.slot, self.result)
        self.state = 'thinking'; self.composer.field.clear()
        first = self.dock < 0.5   # c054d: the conversation's first message settles with the dots
        self.set_dock(True); self.composer.set_busy(True)
        from .chat_widgets import SPRING_ENTRY
        spring = SPRING_ENTRY   # c034: your message springs in from the right, the reply from the left
        # c054d: like Baixar, the first message waits for the conversation to show (it popped) and settles with the dots
        turn.user_block.appear(M.FAST if first else 0, 40, kind='spring_in' if spring else None, depth=first); turn.bot_block.shown = True; turn.bot_block.show(); turn.avatar.prepare()
        from .chat_widgets import REPLY_AFTER   # c054f: the mark and the reply after your message has its place
        after = (M.FAST if first else 0) + REPLY_AFTER
        turn.avatar.pop(after); turn.intro_label.start_typing(); turn.intro.appear(after, kind='spring_out' if spring else None); self.to_bottom()   # c029: three dots in the reply's balloon

    def answered(self):
        self.state = 'answered'; self.composer.set_busy(False)
        if self.turn is not None: self.turn.think.vanish()

    def show_result(self):
        if self.turn is None or self.result is None: return
        self.turn.has_result = True
        if not self.turn.intro.shown: self.turn.intro.appear(0)
        self.result.appear(M.MICRO, kind='grow'); self.to_bottom()   # c029: the card a moment after the sentence opens

    def reset(self, blocks=()):
        if self.result is not None: self.result.vanish(); self.shelf_box.addWidget(self.result)
        for turn in self.turns: turn.hide(); self.col.removeWidget(turn); turn.deleteLater()
        self.turns = []; self.turn = None; self.state = 'hero'
        self.composer.set_busy(False); self.composer.field.clear()
        self.warn(''); self.hint.setText(self.hint_text); self.set_dock(False); self.composer.field.setFocus()
