"""v1.0.6: the conversation frame shared by the sections that work like a chat (Imagens; Transcrever
in 1.0.7): a headline and the link box in the centre that slides down to the bottom when a link is
sent, the link as a message on the right and Horizonte's reply on the left (avatar, "thinking" with
the passing light and the skeleton lines, then whatever the section puts in the reply).

Baixar (chat_download.py) has its own copy of this frame with its extra parts (chips, recent
downloads); the geometry and the motion are the same."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget, QGraphicsOpacityEffect

from .chat_widgets import Block, BotAvatar, Bubble, Composer, DOCK, ShimmerText, Skeleton, animate, calm
from .i18n import tr

COLUMN = 760


class ChatShell(QWidget):
    sent = Signal(str)

    def __init__(self, parent, headline, placeholder, hint, plus_tip=None, think_text=None):
        super().__init__(parent); self.setObjectName('mainPage'); self.dock = 0.0; self._moving = None; self.state = 'hero'
        self.thread = QScrollArea(self); self.thread.setWidgetResizable(True); self.thread.setFrameShape(QFrame.Shape.NoFrame)
        self.thread.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QWidget(); holder.setObjectName('mainPage'); self.thread.setWidget(holder)
        centre = QHBoxLayout(holder); centre.setContentsMargins(0, 0, 0, 0); centre.addStretch(1)
        self.column = QWidget(); self.column.setMaximumWidth(COLUMN); self.column.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        centre.addWidget(self.column, 100); centre.addStretch(1)
        col = self.col = QVBoxLayout(self.column); col.setContentsMargins(24, 32, 24, 24); col.setSpacing(22)

        row = QHBoxLayout(); row.addStretch(1); self.bubble = Bubble(); row.addWidget(self.bubble)
        holder = QWidget(); holder.setLayout(row); self.user_block = Block(holder); col.addWidget(self.user_block)
        bot = QWidget(); bot_row = QHBoxLayout(bot); bot_row.setContentsMargins(0, 0, 0, 0); bot_row.setSpacing(14)
        self.avatar = BotAvatar(); bot_row.addWidget(self.avatar, 0, Qt.AlignmentFlag.AlignTop)
        self.reply_widget = QWidget(); self.reply = QVBoxLayout(self.reply_widget); self.reply.setContentsMargins(0, 5, 0, 0); self.reply.setSpacing(14)
        bot_row.addWidget(self.reply_widget, 1); self.bot_block = Block(bot); col.addWidget(self.bot_block)
        think = QWidget(); box = QVBoxLayout(think); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(9)
        self.think_text = ShimmerText(think_text or tr('Analisando o link…')); box.addWidget(self.think_text)
        for fraction in (.92, .76, .54): box.addWidget(Skeleton(fraction))
        self.think = Block(think); self.reply.addWidget(self.think)
        col.addStretch(1)

        self.headline = QLabel(headline, self); self.headline.setObjectName('heroTitle'); self.headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.composer = Composer(placeholder, plus_tip or ''); self.composer.setParent(self); self.composer.sent.connect(self.send)
        if not plus_tip: self.composer.plus_button.hide()
        self.hint = QLabel(hint, self); self.hint.setObjectName('replyMuted'); self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter); self.hint.setWordWrap(True)
        self.hint_text = hint; self.place()

    # ------------------------------------------------------------------ geometry
    def resizeEvent(self, event): super().resizeEvent(event); self.place()

    def reply_width(self):
        return max(320, min(COLUMN, self.width()) - 48 - 46)

    def place(self):
        w, h = self.width(), self.height(); t = self.dock
        width = min(w - 48, int(680 + (COLUMN - 680) * t)); self.composer.setFixedHeight(max(self.composer.sizeHint().height(), 96))
        ch = self.composer.height(); hero_top = max(150, int(h * 0.36)); docked_top = h - ch - 22
        top = int(hero_top + (docked_top - hero_top) * t)
        self.composer.setGeometry(int((w - width) / 2), top, width, ch)
        self.headline.setGeometry(0, hero_top - 76 - int(20 * t), w, 44)
        self.hint.setGeometry(int((w - 680) / 2), top + ch + 16 + int(10 * t), 680, 40)
        self.thread.setGeometry(0, 0, w, max(0, docked_top - 8))
        for widget, value in ((self.headline, 1 - t), (self.hint, 1 - t), (self.thread, t)): self.fade(widget, value)
        self.composer.raise_()

    @staticmethod
    def fade(widget, value):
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
        self.composer.hero = not docked; self.composer.update()
        if not animate_it or calm() or not self.isVisible():
            self.dock = target; self.place(); return
        start = self.dock
        self._moving = animate(self, 750, lambda t: (setattr(self, 'dock', start + (target - start) * t), self.place()), DOCK(),
                               done=lambda: setattr(self, '_moving', None))

    # ------------------------------------------------------------------ exchange
    def send(self):
        text = self.composer.field.text().strip()
        if not text:
            from PySide6.QtWidgets import QApplication
            text = QApplication.clipboard().text().strip()
        if text: self.sent.emit(text)
        else: self.composer.field.setFocus()

    def warn(self, text):
        """A message under the box on the start screen (or as the reply once docked)."""
        self.hint.setText(text); self.hint.setProperty('error', bool(text)); self.hint.style().unpolish(self.hint); self.hint.style().polish(self.hint)

    def begin(self, source, link, blocks=()):
        self.warn(''); self.hint.setText(self.hint_text)
        for block in blocks: block.vanish()
        self.state = 'thinking'; self.bubble.set_link(source, link); self.composer.field.clear()
        self.set_dock(True); self.composer.set_busy(True); self.avatar.set_busy(True)
        self.user_block.appear(150, 40); self.bot_block.appear(300); self.think.appear(380)

    def answered(self):
        self.state = 'answered'; self.composer.set_busy(False); self.avatar.set_busy(False); self.think.vanish()

    def reset(self, blocks=()):
        for block in (self.think, *blocks): block.vanish()
        self.user_block.vanish(); self.bot_block.vanish(); self.state = 'hero'
        self.composer.set_busy(False); self.avatar.set_busy(False); self.composer.field.clear()
        self.warn(''); self.hint.setText(self.hint_text); self.set_dock(False); self.composer.field.setFocus()
