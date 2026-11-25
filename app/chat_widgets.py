"""v1.0.6: building blocks of the conversation-style pages (canvas "Janela única").

Everything animated here stops or is skipped when the system asks for reduced motion
(completion_glow.reduce_motion) or the app option "Reduzir animações".
"""
import math
import time

from PySide6.QtCore import (QEasingCurve, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QMenu,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from .theme import T


def calm():
    from .completion_glow import reduce_motion
    return reduce_motion()


def bezier(x1, y1, x2, y2):
    curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
    curve.addCubicBezierSegment(QPointF(x1, y1), QPointF(x2, y2), QPointF(1.0, 1.0))
    return curve


EASE = lambda: bezier(.22, 1, .36, 1)        # soft glide
SPRING = lambda: bezier(.34, 1.4, .5, 1)     # small overshoot
DOCK = lambda: bezier(.32, .72, 0, 1)        # sheet move


def animate(owner, duration, setter, curve=None, start=0.0, end=1.0, delay=0, done=None):
    """Run setter(t) from start to end; immediate when motion is reduced. Returns the animation."""
    if calm() or not owner.isVisible():
        setter(end)
        if done: done()
        return None
    animation = QVariantAnimation(owner); animation.setDuration(duration)
    animation.setEasingCurve(curve or EASE()); animation.setStartValue(float(start)); animation.setEndValue(float(end))
    animation.valueChanged.connect(lambda value: setter(float(value)))
    if done: animation.finished.connect(done)
    if delay: QTimer.singleShot(delay, animation.start)
    else: animation.start()
    owner._animations = [a for a in getattr(owner, '_animations', []) if a.state() != a.State.Stopped][-8:] + [animation]
    return animation


class Block(QWidget):
    """A piece of the reply that appears with the cascade (fade + rise) and can fold away."""
    def __init__(self, child=None, spacing=0):
        super().__init__(); self.box = QVBoxLayout(self); self.box.setContentsMargins(0, 0, 0, 0); self.box.setSpacing(spacing)
        if child is not None: self.box.addWidget(child)
        self.effect = None; self.shown = False; self.hide()

    def appear(self, delay=0, rise=14):
        self.shown = True; self.show()
        if calm() or not self.window().isVisible(): self.set_state(1.0); return
        self.set_state(0.0, rise)
        animate(self, 520, lambda t: self.set_state(t, rise), EASE(), delay=delay)

    def set_state(self, t, rise=14):
        if t >= 1.0:
            self.setGraphicsEffect(None); self.effect = None; self.box.setContentsMargins(0, 0, 0, 0); return
        if self.effect is None:
            self.effect = QGraphicsOpacityEffect(self); self.setGraphicsEffect(self.effect)
        self.effect.setOpacity(max(0.0, t)); self.box.setContentsMargins(0, int(rise * (1 - t)), 0, 0)

    def vanish(self):
        self.shown = False; self.hide()


class ShimmerText(QWidget):
    """Text with a light passing over it (the "Analisando…" of the mockup)."""
    def __init__(self, text='', size=14, weight=QFont.Weight.Medium):
        super().__init__(); self._text = text; self.size = size; self.weight = weight; self.phase = 0.0
        self.timer = QTimer(self); self.timer.setInterval(33); self.timer.timeout.connect(self.tick)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed); self.setFixedHeight(int(size * 1.6))
        self.setAccessibleName(text)

    def setText(self, text): self._text = text; self.setAccessibleName(text); self.updateGeometry(); self.update()
    def text(self): return self._text
    def sizeHint(self):
        font = self.font(); font.setPixelSize(self.size); font.setWeight(self.weight)
        from PySide6.QtGui import QFontMetrics
        return QSize(QFontMetrics(font).horizontalAdvance(self._text) + 4, int(self.size * 1.6))
    def showEvent(self, event):
        if not calm(): self.timer.start()
        super().showEvent(event)
    def hideEvent(self, event): self.timer.stop(); super().hideEvent(event)
    def tick(self): self.phase = (self.phase + 33 / 1700.0) % 1.0; self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        font = self.font(); font.setPixelSize(self.size); font.setWeight(self.weight); p.setFont(font)
        width = max(1, self.width())
        if calm():
            p.setPen(QColor(T('text_sec')))
        else:
            centre = (1.2 - self.phase * 2.4) * width
            gradient = QLinearGradient(centre - width * .35, 0, centre + width * .35, 0)
            gradient.setColorAt(0, QColor(T('text_ter'))); gradient.setColorAt(.5, QColor(T('text'))); gradient.setColorAt(1, QColor(T('text_ter')))
            p.setPen(QPen(gradient, 1))
        p.drawText(QRectF(0, 0, width, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._text)


class Skeleton(QWidget):
    """Grey line placeholder with the same passing light."""
    def __init__(self, fraction=1.0, height=12):
        super().__init__(); self.fraction = fraction; self.setFixedHeight(height); self.phase = 0.0
        self.timer = QTimer(self); self.timer.setInterval(40); self.timer.timeout.connect(self.tick)
    def showEvent(self, event):
        if not calm(): self.timer.start()
        super().showEvent(event)
    def hideEvent(self, event): self.timer.stop(); super().hideEvent(event)
    def tick(self): self.phase = (self.phase + 40 / 1700.0) % 1.0; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        width = self.width() * self.fraction; rect = QRectF(0, 0, width, self.height())
        base = QColor(T('raised')); light = QColor(T('border_strong'))
        if calm(): p.setBrush(base)
        else:
            centre = (1.2 - self.phase * 2.4) * width
            gradient = QLinearGradient(centre - width * .3, 0, centre + width * .3, 0)
            gradient.setColorAt(0, base); gradient.setColorAt(.5, light); gradient.setColorAt(1, base); p.setBrush(gradient)
        p.drawRoundedRect(rect, self.height() / 2, self.height() / 2)


class BotAvatar(QWidget):
    """The Horizonte mark at the start of every reply; a green arc turns around it while working."""
    def __init__(self):
        super().__init__(); self.setFixedSize(32, 32); self.busy = False; self.angle = 0.0
        self.timer = QTimer(self); self.timer.setInterval(16); self.timer.timeout.connect(self.tick)
        from .visuals import BrandMark
        self.mark = BrandMark(20); self.mark.setParent(self); self.mark.move(6, 6)
        self.mark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    def set_busy(self, busy):
        self.busy = busy
        if busy and not calm(): self.timer.start()
        else: self.timer.stop()
        self.update()
    def tick(self): self.angle = (self.angle + 360 * 16 / 1000.0) % 360; self.update()
    def paintEvent(self, event):
        if not self.busy: return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(T('accent')), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(1.5, 1.5, 29, 29), int(-self.angle * 16), int(-115 * 16))


class Bubble(QFrame):
    """The user's message (the link), right-aligned with the mockup's 20/20/6/20 corners."""
    def __init__(self):
        super().__init__(); self.setObjectName('userBubble')
        row = QHBoxLayout(self); row.setContentsMargins(14, 10, 14, 10); row.setSpacing(8)
        self.badge = QLabel(); self.badge.setObjectName('bubbleBadge'); row.addWidget(self.badge)
        self.text = QLabel(); self.text.setObjectName('bubbleText'); self.text.setProperty('i18n_verbatim', True)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); row.addWidget(self.text, 1)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    def set_link(self, source, link):
        self.badge.setText(source); self.badge.setVisible(bool(source))
        metrics = self.text.fontMetrics(); self.text.setText(metrics.elidedText(link, Qt.TextElideMode.ElideMiddle, 460)); self.text.setToolTip(link)
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(self.rect())
        path = QPainterPath(); radius = 20.0; small = 6.0
        path.moveTo(r.left() + radius, r.top()); path.lineTo(r.right() - radius, r.top())
        path.quadTo(r.right(), r.top(), r.right(), r.top() + radius); path.lineTo(r.right(), r.bottom() - small)
        path.quadTo(r.right(), r.bottom(), r.right() - small, r.bottom()); path.lineTo(r.left() + radius, r.bottom())
        path.quadTo(r.left(), r.bottom(), r.left(), r.bottom() - radius); path.lineTo(r.left(), r.top() + radius)
        path.quadTo(r.left(), r.top(), r.left() + radius, r.top())
        p.fillPath(path, QColor(T('raised')))


class Segments(QFrame):
    """Pill segmented control (Vídeo | Áudio, Inteiro | Só um trecho) bound to a QComboBox index."""
    changed = Signal(int)
    def __init__(self, labels, width=None):
        super().__init__(); self.setObjectName('segTrack'); row = QHBoxLayout(self); row.setContentsMargins(2, 2, 2, 2); row.setSpacing(0)
        self.buttons = []
        for index, text in enumerate(labels):
            item = QPushButton(text); item.setObjectName('segItem'); item.setCheckable(True); item.setFixedHeight(30)
            item.setCursor(Qt.CursorShape.PointingHandCursor); item.clicked.connect(lambda checked=False, i=index: self.pick(i))
            row.addWidget(item, 1); self.buttons.append(item)
        if width: self.setFixedWidth(width)
        self.set_index(0)
    def set_index(self, index):
        for i, item in enumerate(self.buttons): item.setChecked(i == index)
    def index(self): return next((i for i, b in enumerate(self.buttons) if b.isChecked()), 0)
    def pick(self, index): self.set_index(index); self.changed.emit(index)


class ComboMenuButton(QPushButton):
    """A drop-down that mirrors an existing QComboBox (the combo stays the source of truth)."""
    def __init__(self, combo):
        super().__init__(); self.combo = combo; self.setObjectName('selectButton'); self.setFixedHeight(34)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.menu_ = QMenu(self); self.setMenu(self.menu_)
        self.menu_.aboutToShow.connect(self.fill); combo.currentIndexChanged.connect(self.sync); combo.model().rowsInserted.connect(self.sync)
        combo.model().modelReset.connect(self.sync); self.sync()
    def fill(self):
        self.menu_.clear()
        for index in range(self.combo.count()):
            action = self.menu_.addAction(self.combo.itemText(index)); action.setCheckable(True); action.setChecked(index == self.combo.currentIndex())
            action.setEnabled(bool(self.combo.model().flags(self.combo.model().index(index, 0)) & Qt.ItemFlag.ItemIsEnabled))
            action.triggered.connect(lambda checked=False, i=index: self.combo.setCurrentIndex(i))
    def sync(self, *unused):
        self.setText(self.combo.currentText() or '—'); self.setToolTip(self.combo.toolTip())


class GradientProgress(QWidget):
    """6 px track, mint → blue fill that eases to the real percent, a light gliding over it."""
    def __init__(self):
        super().__init__(); self.setFixedHeight(6); self.value = 0.0; self.target = 0.0; self.glide = 0.0; self.indeterminate = False
        self.timer = QTimer(self); self.timer.setInterval(16); self.timer.timeout.connect(self.tick); self.last = time.monotonic()
    def set_value(self, fraction, indeterminate=False):
        self.indeterminate = indeterminate
        if fraction is not None: self.target = max(0.0, min(1.0, fraction))
        if calm(): self.value = self.target; self.update(); self.timer.stop(); return
        if not self.timer.isActive(): self.last = time.monotonic(); self.timer.start()
    def tick(self):
        now = time.monotonic(); dt = now - self.last; self.last = now
        self.value += (self.target - self.value) * min(1.0, dt * 4.5)
        self.glide = (self.glide + dt / 1.3) % 1.0; self.update()
        if not self.isVisible(): self.timer.stop()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height()
        track = QColor(T('text')); track.setAlphaF(.12); p.setBrush(track); p.drawRoundedRect(QRectF(0, 0, w, h), 3, 3)
        fill = w * (0.32 if self.indeterminate and self.value < .02 else self.value)
        x0 = (self.glide * 1.4 - .4) * w * 0.68 if self.indeterminate and self.value < .02 else 0
        if fill <= 0: return
        gradient = QLinearGradient(x0, 0, x0 + fill, 0); gradient.setColorAt(0, QColor(T('accent'))); gradient.setColorAt(1, QColor(T('info')))
        p.setBrush(gradient); rect = QRectF(x0, 0, fill, h); p.drawRoundedRect(rect, 3, 3)
        if not calm():
            p.setClipRect(rect); gx = x0 + (self.glide * 1.4 - .4) * fill
            light = QLinearGradient(gx, 0, gx + fill * .4, 0); white = QColor(255, 255, 255, 0)
            light.setColorAt(0, white); light.setColorAt(.5, QColor(255, 255, 255, 140)); light.setColorAt(1, white)
            p.setBrush(light); p.drawRect(QRectF(gx, 0, fill * .4, h))


class StatusMark(QWidget):
    """22 px: a turning arc while working, then a green check that pops in (spring)."""
    def __init__(self):
        super().__init__(); self.setFixedSize(22, 22); self.state = 'busy'; self.angle = 0.0; self.pop = 0.0
        self.timer = QTimer(self); self.timer.setInterval(16); self.timer.timeout.connect(self.tick)
    def set_state(self, state):
        self.state = state
        if state == 'busy' and not calm(): self.timer.start()
        else: self.timer.stop()
        if state == 'done': animate(self, 550, lambda t: (setattr(self, 'pop', t), self.update()), SPRING(), start=.4)
        self.update()
    def showEvent(self, event):
        if self.state == 'busy' and not calm(): self.timer.start()
        super().showEvent(event)
    def tick(self): self.angle = (self.angle + 360 * 16 / 1000.0) % 360; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.state == 'busy':
            track = QColor(T('text')); track.setAlphaF(.12)
            p.setPen(QPen(track, 2.4)); p.drawEllipse(QRectF(2, 2, 18, 18))
            p.setPen(QPen(QColor(T('accent')), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(QRectF(2, 2, 18, 18), int(-self.angle * 16), int(-95 * 16)); return
        colour = QColor(T('accent') if self.state == 'done' else T('danger'))
        scale = max(.4, self.pop if self.state == 'done' else 1.0)
        p.translate(11, 11); p.scale(scale, scale); p.translate(-11, -11)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(colour); p.drawEllipse(QRectF(0, 0, 22, 22))
        p.setPen(QPen(QColor(T('on_accent')), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if self.state == 'done': p.drawPolyline([QPointF(6.5, 11.5), QPointF(9.8, 14.8), QPointF(15.8, 8)])
        else: p.drawLine(QPointF(7.5, 7.5), QPointF(14.5, 14.5)); p.drawLine(QPointF(14.5, 7.5), QPointF(7.5, 14.5))


class Composer(QFrame):
    """The rounded link box: field on top, "+" at the left and the round send button at the right.
    A soft shadow on the start screen; a flowing mint→blue border while something is working."""
    sent = Signal()
    plus = Signal()
    def __init__(self, placeholder, plus_tip):
        super().__init__(); self.setObjectName('composer'); self.busy = False; self.hero = True; self.flow = 0.0
        self.timer = QTimer(self); self.timer.setInterval(33); self.timer.timeout.connect(self.tick)
        box = QVBoxLayout(self); box.setContentsMargins(17, 13, 13, 11); box.setSpacing(8)
        from PySide6.QtWidgets import QLineEdit
        self.field = QLineEdit(); self.field.setObjectName('composerField'); self.field.setPlaceholderText(placeholder)
        self.field.setFrame(False); self.field.setMinimumHeight(26); self.field.returnPressed.connect(self.sent.emit)
        self.field.textChanged.connect(lambda *_: self.refresh_send()); box.addWidget(self.field)
        row = QHBoxLayout(); row.setSpacing(6)
        from .visuals import icon
        self.plus_button = QPushButton(); self.plus_button.setObjectName('composerPlus'); self.plus_button.setIcon(icon('plus'))
        self.plus_button.setFixedSize(34, 34); self.plus_button.setToolTip(plus_tip); self.plus_button.setAccessibleName(plus_tip)
        self.plus_button.setCursor(Qt.CursorShape.PointingHandCursor); self.plus_button.clicked.connect(self.plus.emit)
        row.addWidget(self.plus_button); row.addStretch(1)
        self.send_button = QPushButton(); self.send_button.setObjectName('composerSend'); self.send_button.setFixedSize(36, 36)
        self.send_button.setCursor(Qt.CursorShape.PointingHandCursor); self.send_button.clicked.connect(self.sent.emit)
        row.addWidget(self.send_button); box.addLayout(row); self.refresh_send()
    def refresh_send(self):
        from .visuals import icon
        ready = bool(self.field.text().strip())
        self.send_button.setProperty('ready', ready)
        self.send_button.setIcon(icon('send', color=T('on_accent') if ready else T('text_ter')))
        self.send_button.style().unpolish(self.send_button); self.send_button.style().polish(self.send_button)
    def set_busy(self, busy):
        self.busy = busy
        if busy and not calm(): self.timer.start()
        else: self.timer.stop()
        self.update()
    def tick(self): self.flow = (self.flow + 33 / 2600.0) % 1.0; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.hero:
            for spread, alpha in ((10, 16), (5, 22)):
                shadow = QColor(0, 0, 0, alpha); p.setPen(Qt.PenStyle.NoPen); p.setBrush(shadow)
                p.drawRoundedRect(rect.adjusted(-spread / 3, spread / 3, spread / 3, spread), 24, 24)
        if self.busy:
            w = rect.width(); shift = -self.flow * 3 * w
            gradient = QLinearGradient(rect.left() + shift, 0, rect.left() + shift + w * 1.5, 0)
            gradient.setSpread(QLinearGradient.Spread.RepeatSpread)
            gradient.setColorAt(0, QColor(T('accent'))); gradient.setColorAt(.5, QColor(T('info'))); gradient.setColorAt(1, QColor(T('accent')))
            p.setPen(QPen(gradient, 1.6))
        else:
            p.setPen(QPen(QColor(T('border')), 1))
        p.setBrush(QColor(T('surface'))); p.drawRoundedRect(rect, 22, 22)


class Chip(QPushButton):
    def __init__(self, text, callback):
        super().__init__(text); self.setObjectName('heroChip'); self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.clicked.connect(callback)
