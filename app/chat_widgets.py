"""v1.0.6: building blocks of the conversation-style pages (canvas "Janela única").

Everything animated here stops or is skipped when the system asks for reduced motion
(completion_glow.reduce_motion) or the app option "Reduzir animações".
"""
import math
import sys
import time

from PySide6.QtCore import (QEasingCurve, QObject, QPointF, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QMenu,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from .theme import T
from .i18n import tr


def fades():
    """v1.0.6.1: opacity effects (QGraphicsOpacityEffect) crash Qt 6.9 on macOS when they nest or the window repaints
    (QPainter::save inside QGraphicsOpacityEffect::draw). On the Mac the animations move/resize only, no fading."""
    import os, sys
    if os.environ.get('HORIZON_FADES') == '1': return True
    return sys.platform != 'darwin'


def calm():
    from .completion_glow import reduce_motion
    return reduce_motion()


def bezier(x1, y1, x2, y2):
    curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
    curve.addCubicBezierSegment(QPointF(x1, y1), QPointF(x2, y2), QPointF(1.0, 1.0))
    return curve


# v1.0.6.1 (review of the recordings): curves that start gently - the old ones put most of the movement in the
# first frames, which looked like a jump on the Mac
EASE = lambda: bezier(.2, 0, 0, 1)           # things appearing in place: gentle start, long soft landing
SPRING = lambda: bezier(.3, 1.35, .55, 1)    # small overshoot (the mark)
DOCK = lambda: bezier(.4, 0, .2, 1)          # things moving from one place to another: speeds up and slows down


class _Job:
    """One running animation on the FrameClock (same small API as QVariantAnimation: stop(), state())."""
    from PySide6.QtCore import QAbstractAnimation as _A
    State = _A.State

    def __init__(self, clock, owner, duration, setter, curve, start, end, done):
        self.clock = clock; self.owner = owner; self.duration = max(1.0, float(duration)); self.setter = setter
        self.curve = curve; self.start = start; self.end = end; self.done = done; self.elapsed = None; self.running = True

    def state(self):
        return self.State.Running if self.running else self.State.Stopped

    def stop(self):
        self.running = False; self.clock.remove(self)

    def tick(self, dt):
        if not self.running: return
        try:
            if self.owner is None or not _alive(self.owner): self.running = False; return
        except RuntimeError: self.running = False; return
        self.elapsed = 0.0 if self.elapsed is None else self.elapsed + dt
        progress = min(1.0, self.elapsed / self.duration)
        value = self.start + (self.end - self.start) * self.curve.valueForProgress(progress)
        self.setter(value)
        if progress >= 1.0:
            self.running = False
            if self.done: self.done()


def _alive(obj):
    from shiboken6 import isValid
    return isValid(obj)


def _clock_for(owner):
    from .frame_clock import clock_for
    return clock_for(owner)


def animate(owner, duration, setter, curve=None, start=0.0, end=1.0, delay=0, done=None):
    """Run setter(t) from start to end; immediate when motion is reduced. Returns the animation.
    v1.0.6.1: driven by the window's own frames (the screen's rhythm, 60/120 Hz) and by time that never jumps:
    after a busy moment the movement continues from where it was instead of skipping ahead."""
    if calm() or not owner.isVisible():
        setter(end)
        if done: done()
        return None
    clock = _clock_for(owner)
    if clock is None:   # no window frames (tests, offscreen): the classic timer animation
        animation = QVariantAnimation(owner); animation.setDuration(duration)
        animation.setEasingCurve(curve or EASE()); animation.setStartValue(float(start)); animation.setEndValue(float(end))
        animation.valueChanged.connect(lambda value: setter(float(value)))
        if done: animation.finished.connect(done)
        if delay: QTimer.singleShot(delay, animation.start)
        else: animation.start()
        owner._animations = [a for a in getattr(owner, '_animations', []) if a.state() != a.State.Stopped][-8:] + [animation]
        return animation
    job = _Job(clock, owner, duration, setter, curve or EASE(), float(start), float(end), done)
    if delay: QTimer.singleShot(int(delay), lambda: job.running and clock.add(job))
    else: clock.add(job)
    return job


def effect_nearby(widget):
    """True when a parent or a child already has a graphics effect: Qt cannot paint nested effects safely."""
    parent = widget.parentWidget()
    while parent is not None:
        if parent.graphicsEffect() is not None: return True
        parent = parent.parentWidget()
    return any(child.graphicsEffect() is not None for child in widget.findChildren(QWidget))


def picture(widget, size=None):
    """A transparent picture of `widget` at the screen's resolution: only what the widget and its children
    paint (rounded cards stay rounded - no rectangle of background around them)."""
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QRegion
    size = size or widget.size(); w, h = max(1, size.width()), max(1, size.height())
    dpr = max(1.0, widget.devicePixelRatioF())
    pm = QPixmap(int(math.ceil(w * dpr)), int(math.ceil(h * dpr))); pm.setDevicePixelRatio(dpr); pm.fill(Qt.GlobalColor.transparent)
    widget.render(pm, QPoint(0, 0), QRegion(0, 0, w, h), QWidget.RenderFlag.DrawChildren)
    return pm


def _layout_of(layout, widget):
    """(box layout, index) that holds `widget`, searching nested layouts."""
    if layout is None: return None
    for index in range(layout.count()):
        item = layout.itemAt(index)
        if item.widget() is widget: return layout, index
        found = _layout_of(item.layout(), widget) if item.layout() is not None else None
        if found: return found
    return None


def swing(widget, show, done=None):
    """c038 (canvas "Pulos parte 2"): show or hide a part of a card without jumping and without squashing it.
    The real widget steps out; an empty space of its height opens or closes in its place while a picture of it
    (always at its natural size) fades in going down 6 px, or fades out quickly before the space closes."""
    from PySide6.QtWidgets import QBoxLayout
    if show == (not widget.isHidden()) and getattr(widget, '_swing', None) is None:
        if done: done()
        return
    running = getattr(widget, '_swing', None)
    if running is not None: running()   # finish the one in progress at once
    parent = widget.parentWidget()
    found = _layout_of(parent.layout(), widget) if parent is not None else None
    if calm() or parent is None or not parent.isVisible() or found is None or not isinstance(found[0], QBoxLayout):
        widget.setMaximumHeight(16777215); widget.setVisible(show)
        if done: done()
        return
    lay, index = found
    width = widget.width() if (not widget.isHidden() and widget.width() > 0) else (widget.minimumWidth() if widget.minimumWidth() == widget.maximumWidth() and widget.minimumWidth() > 0 else parent.width())
    widget.setMaximumHeight(16777215)
    if show:
        widget.show(); hint = widget.heightForWidth(width) if widget.hasHeightForWidth() else -1
        height = max(1, widget.minimumHeight(), hint, widget.sizeHint().height()); widget.resize(width, height)
        if widget.layout() is not None: widget.layout().activate()   # the children get their places before the picture
    else:
        height = max(1, widget.height())
    pm = picture(widget, QSize(width, height))
    alignment = lay.itemAt(index).alignment()
    room = QWidget(); room.setFixedSize(width, 0 if show else height); lay.insertWidget(index, room, 0, alignment); widget.hide()
    ghost = Ghost(parent, pm); ghost.opacity = 0.0 if show else 1.0; ghost.show(); ghost.raise_()
    state = {'over': False}
    def step(t):
        if state['over']: return
        k = M.smooth().valueForProgress(t)
        room.setFixedHeight(max(0, int(round(height * (k if show else 1 - k)))))
        lay.activate(); ghost.setGeometry(room.x(), room.y(), width, height)
        if show: ghost.opacity = t * t * (3 - 2 * t); ghost.dy = -6 * (1 - k)
        else: ghost.opacity = max(0.0, 1 - t / .55); ghost.dy = -4 * k
        ghost.update()
    def end():
        if state['over']: return
        state['over'] = True; widget._swing = None
        lay.removeWidget(room); room.deleteLater(); ghost.hide(); ghost.deleteLater()
        widget.setVisible(show)
        if done: done()
    widget._swing = end
    step(0.0)
    animate(parent, M.MEDIUM if show else M.FAST, step, QEasingCurve(QEasingCurve.Type.Linear), done=end)


class PageSwap(QWidget):
    """c038: a page change without a dry swap and without two half see-through pages: the old page leaves
    (120 ms), then the new one comes up 6 px (220 ms) - both as pictures over an opaque floor, then the real page."""
    def __init__(self, host, rect, old, new):
        super().__init__(host); self.old = old; self.new = new; self.t = 0.0
        self.floor = QColor(old.toImage().pixel(2, 2)) if not old.isNull() else QColor('#101113')   # the page's own floor
        self.setGeometry(rect); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.show(); self.raise_()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), self.floor); out = 0.35
        if self.t < out:
            p.setOpacity(1 - self.t / out); p.translate(0, -4 * self.t / out); p.drawPixmap(QPointF(0, 0), self.old)
        else:
            if self.new is None: return   # c055: the new page is pictured one turn later
            u = (self.t - out) / (1 - out); k = M.smooth().valueForProgress(u)
            p.setOpacity(u * u * (3 - 2 * u)); p.translate(0, 6 * (1 - k)); p.drawPixmap(QPointF(0, 0), self.new)

    def run(self):
        def step(t): self.t = t; self.update()
        animate(self, M.QUICK + M.FAST - M.STAGGER, step, QEasingCurve(QEasingCurve.Type.Linear), done=lambda: (self.hide(), self.deleteLater()))


class Ghost(QWidget):
    """v1.0.6.1: a picture of a widget, painted with its own opacity/scale/offset.
    The animations move and fade this picture instead of the real widget: QGraphicsOpacityEffect (the old way)
    crashed Qt 6.9 on macOS while painting (QPainter::save inside QGraphicsOpacityEffect::draw). Painting a pixmap
    with QPainter.setOpacity is plain drawing and is safe everywhere."""
    def __init__(self, parent=None, pixmap=None):
        super().__init__(parent); self.pixmap = pixmap
        self.opacity = 1.0; self.scale = 1.0; self.dy = 0.0; self.dx = 0.0; self.sweep = 1.0
        self.blur = 0.0; self._soft = None; self._soft_key = None   # c037 (canvas "Movimento"): out of focus -> sharp
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        if pixmap is not None: self.resize(pixmap.deviceIndependentSize().toSize())

    def paintEvent(self, event):
        if self.pixmap is None or self.pixmap.isNull() or self.opacity <= 0.001: return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setOpacity(max(0.0, min(1.0, self.opacity)))
        p.translate(self.dx, self.dy)
        if self.scale != 1.0: p.scale(self.scale, self.scale)   # from the top-left corner (cards grow towards the reader)
        if self.sweep < 1.0:   # c035: revealed from the top down with a soft edge (the parts arrive one after the other)
            size = self.pixmap.deviceIndependentSize(); h = size.height(); edge = 110.0
            canvas = QPixmap(self.pixmap.size()); canvas.setDevicePixelRatio(self.pixmap.devicePixelRatio()); canvas.fill(Qt.GlobalColor.transparent)
            q = QPainter(canvas); q.drawPixmap(QPointF(0, 0), self.pixmap)
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            line = -edge + (h + edge) * max(0.0, self.sweep)
            g = QLinearGradient(0, line, 0, line + edge); g.setColorAt(0, QColor(0, 0, 0, 255)); g.setColorAt(1, QColor(0, 0, 0, 0))
            q.fillRect(QRectF(0, 0, size.width(), h), g); q.end(); p.drawPixmap(QPointF(0, 0), canvas); return
        if self.blur > 0.01:
            soft = self.soft()
            if soft is not None:
                base = p.opacity(); p.setOpacity(base * (1.0 - self.blur)); p.drawPixmap(QPointF(0, 0), self.pixmap)
                p.setOpacity(base * self.blur); size = self.pixmap.deviceIndependentSize()
                p.drawPixmap(QRectF(0, 0, size.width(), size.height()), soft, QRectF(soft.rect())); return
        p.drawPixmap(QPointF(0, 0), self.pixmap)

    def soft(self):
        """A slightly blurred copy of the picture (scaled down and up: about the 2-3 px of the canvas), made once."""
        key = self.pixmap.cacheKey()
        if self._soft_key != key:
            w, h = self.pixmap.width(), self.pixmap.height()
            if w < 8 or h < 8: return None
            small = self.pixmap.scaled(max(1, w // 6), max(1, h // 6), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self._soft = small; self._soft_key = key
        return self._soft


from . import motion as M
# c037 (canvas "Movimento - todas as animações", approved 30/11): one rule for every movement (app/motion.py)
DEPTH_FROM, DEPTH_MS = 0.06, 900   # c054d: the first message comes from 106% and settles in ~0.9 s
# c054f (user, 05/12): Horizonte's mark and reply wait until your message has opened its space (the block grows in
# the first 55% of the spring) - they came first and were pushed down by it
REPLY_AFTER = int(M.MESSAGE * 0.55) + M.STAGGER
MOTIONS = {'rise': M.SLOW, 'grow': M.SLOW, 'cascade': M.SLOW, 'spring_in': M.MESSAGE, 'spring_out': M.MESSAGE}
SPRING_ENTRY = True   # c034 (canvas "Chat-mola" / "Refero"): your message comes in from the right, Horizon's reply from the left


def glide_to_bottom(bar, owner, duration=M.SLOW):
    """c035: the conversation scrolls down smoothly (it used to jump to the end - the "pulinho")."""
    if calm() or not owner.isVisible(): bar.setValue(bar.maximum()); return
    start = bar.value()
    def step(t): bar.setValue(int(round(start + (bar.maximum() - start) * t)))
    old = getattr(owner, '_glide', None)
    if old is not None: old.stop()
    owner._glide = animate(owner, duration, step, M.smooth())


def spring_offset(u, start):
    """The side spring of the canvas (keyframes 0: start px, 70 %: a 2 px overshoot the other way, 100 %: in place)."""
    over = -2.0 if start > 0 else 2.0
    if u < .7:
        k = u / .7; k = 1 - (1 - k) ** 3
        return start + (over - start) * k
    k = (u - .7) / .3; k = k * k * (3 - 2 * k)
    return over * (1 - k)


class Block(QWidget):
    """A piece of the reply that appears and can fold away (mockup Conversa v7).
    Entrance: the space opens from 0 to the block's height while a transparent picture of it fades in
    (rise: 8 px up; grow: from 96 % and 10 px lower); at the end the real block takes the picture's place,
    same pixels, so the swap is invisible. Nothing is painted over the page (no rectangles)."""
    def __init__(self, child=None, spacing=0):
        super().__init__(); self.box = QVBoxLayout(self); self.box.setContentsMargins(0, 0, 0, 0); self.box.setSpacing(spacing)
        if child is not None: self.box.addWidget(child)
        self.effect = None; self.shown = False; self.ghost = None; self.lift = None; self.run = None; self._token = None; self.hide()

    @property
    def veil(self):   # (tests / older code)
        return self.ghost if self.ghost is not None else _Hidden

    def content(self):
        item = self.box.itemAt(0)
        return item.widget() if item is not None else None

    def target_height(self):
        width = self.width()
        if self.box.hasHeightForWidth(): return max(0, self.box.heightForWidth(width))
        return max(0, self.box.sizeHint().height())

    def settle(self):
        if self.run is not None: self.run.stop(); self.run = None
        if self.ghost is not None: self.ghost.hide(); self.ghost.pixmap = None
        lift = getattr(self, 'lift', None)
        if lift is not None: lift.hide(); lift.pixmap = None
        content = self.content()
        if content is not None and not content.isVisible() and self.shown: content.show()
        self.setMinimumHeight(0); self.setMaximumHeight(16777215); self.unlock_width()

    def lock_width(self, width):
        # while the content is hidden the block keeps its width (a left-aligned block would shrink to nothing)
        self.setFixedWidth(width); self._locked = True

    def unlock_width(self):
        if getattr(self, '_locked', False): self.setMinimumWidth(0); self.setMaximumWidth(16777215); self._locked = False

    def snapshot(self, height):
        """The content at its final size, as a transparent picture."""
        content = self.content(); width = self.width()
        content.setGeometry(0, 0, width, height)
        layout = content.layout()
        if layout is not None: layout.activate()
        return picture(content, QSize(width, height))

    def appear(self, delay=0, rise=8, kind=None, duration=None, depth=False):
        """c037 (canvas "Movimento", approved 30/11): the space opens and the block, WHOLE, rises into it with a fade
        and comes into focus - never revealed through the opening space ("entrando cortado"). The picture is taken
        before the movement starts (no slow first frame). Messages keep their side spring, only shorter.
        c054d (canvas "Fundo e mensagens com profundidade", option A, 05/12): `depth` - the first message of a
        conversation also comes from a little nearer (DEPTH_FROM) and settles at its size at the background's pace
        (backdrop.SETTLE_S), anchored on its right side, so the text and the dots move as one camera."""
        kind = kind or 'rise'
        self.shown = True
        if calm() or not self.window().isVisible():
            self.show(); self.settle(); return
        if self.run is not None: self.run.stop(); self.run = None
        self.setMaximumHeight(0); self.show()   # takes no space and shows nothing until it starts
        token = object(); self._token = token
        early = self.prepare()   # rule 7: the photo now, while nothing is moving

        def go():
            if self._token is not token or not self.shown: return
            if not self.isVisible() or self.width() <= 0: self.settle(); return
            height = self.target_height()
            if height <= 0: self.settle(); return
            width = self.width()
            pm = early[2] if early is not None and early[0] == width and early[1] == height else self.snapshot(height)
            content = self.content(); self.lock_width(width); self.setFixedHeight(0); content.hide()
            spring = kind in ('spring_in', 'spring_out')
            if spring:   # inside the block, as before (the user: "a sensação de enviar uma mensagem")
                if self.ghost is None: self.ghost = Ghost(self)
                ghost = self.ghost; ghost.setGeometry(0, 0, width, height)
            else:        # over the block's parent: nothing clips it while the space opens
                host = self.parentWidget() or self
                if self.lift is None or self.lift.parentWidget() is not host: self.lift = Ghost(host)
                ghost = self.lift
            ghost.pixmap = pm; ghost.dx = 0.0; ghost.dy = 0.0; ghost.sweep = 1.0; ghost.scale = 1.0; ghost.opacity = 0.0
            ghost.blur = 1.0 if (M.BLUR and not spring) else 0.0; ghost.show(); ghost.raise_()
            base = duration or MOTIONS.get(kind, M.SLOW)
            backdrop = getattr(self.window(), 'backdrop', None) if (spring and depth) else None
            left0, left_ms = backdrop.glide_left() if backdrop is not None else (0.0, 0)
            total = max(base, left_ms + 16) if left_ms else base   # c054e: ends on the background's last frame
            def step(t):
                if spring:
                    ms = t * total; t = min(1.0, ms / base)   # the spring keeps its own time; the depth may run longer
                    self.setFixedHeight(max(0, int(round(height * min(1.0, t / 0.55)))))
                    u = max(0.0, min(1.0, (t - 0.15) / 0.85))
                    ghost.opacity = min(1.0, u / .6); ghost.dx = spring_offset(u, 36.0 if kind == 'spring_in' else -24.0)
                    if kind == 'spring_in': ghost.dx = 0.0   # c055 (user, 05/12): your message no longer goes right and back
                    if left_ms:   # c054f: the first message only settles - no side spring on top of it ("muita animação")
                        ghost.dx = 0.0; ghost.opacity = min(1.0, ms / (base * 0.35))
                        # from 106% on its first frame to 100% on the dots' last one, along the dots' own curve
                        near = DEPTH_FROM * backdrop.glide_left()[0] / max(1e-6, left0) if ms < total else 0.0
                        ghost.scale = 1.0 + near; right = ghost.dx + width   # anchored on the bubble's right side, mid-height
                        ghost.dx = right - width * ghost.scale; ghost.dy = height * (1 - ghost.scale) / 2
                else:
                    k = M.smooth().valueForProgress(t)
                    self.setFixedHeight(max(0, int(round(height * k))))
                    ghost.setGeometry(self.x(), self.y(), width, height); ghost.raise_()
                    shown = t * t * (3 - 2 * t)   # in-out: still faint while it is low, whole when it lands
                    ghost.opacity = shown; ghost.dy = M.SHIFT_MEDIUM * (1 - k)
                    ghost.scale = M.SCALE_SMALL + (1 - M.SCALE_SMALL) * k; ghost.dx = width * (1 - ghost.scale) / 2
                    ghost.blur = (1.0 - min(1.0, t / 0.8)) if M.BLUR else 0.0
                ghost.update()
            step(0.0)
            curve = QEasingCurve(QEasingCurve.Type.Linear)   # each part above has its own timing
            self.run = animate(self, total, step, curve, done=self.settle)
        QTimer.singleShot(max(0, int(delay)), go)

    def prepare(self):
        """(width, height, picture) taken right away, when the block can already be measured."""
        try:
            width = self.width()
            if width <= 0: return None
            height = self.target_height()
            if height <= 0: return None
            return (width, height, self.snapshot(height))
        except Exception:
            return None

    def set_state(self, t, rise=14):
        """Compatibility: 0 = not visible yet (takes no space), 1 = shown as it is."""
        self._token = None
        if t >= 1.0: self.shown = True; self.show(); self.settle(); return
        self.setMaximumHeight(0)

    def vanish(self):
        self._token = None; self.shown = False; self.settle(); self.hide()

    def morph_into(self, other, duration=None, done=None):
        """c038 (canvas "Fim da transcrição"): this card turns into `other` in place - the space goes from this
        card's height to the other's while one picture dissolves into the other (no fold, then a new card)."""
        if calm() or not self.isVisible() or not self.window().isVisible() or self.parentWidget() is not other.parentWidget():
            self.vanish(); other.appear(0); return
        if self.run is not None: self.run.stop(); self.run = None
        start = max(1, self.height()); width = self.width(); old = picture(self.content(), QSize(width, start))
        self.vanish(); other.shown = True; other._token = None; other.setMaximumHeight(0); other.show()
        if other.run is not None: other.run.stop(); other.run = None
        end = other.target_height()
        if end <= 0: other.settle(); return
        new = other.snapshot(end); content = other.content(); other.lock_width(width); other.setFixedHeight(start); content.hide()
        host = other.parentWidget()
        a = Ghost(host, old); b = Ghost(host, new); other.lift = b; self._morph = a
        for g in (a, b): g.opacity = 0.0; g.show(); g.raise_()
        def step(t):
            k = M.smooth().valueForProgress(t)
            other.setFixedHeight(int(round(start + (end - start) * k)))
            a.setGeometry(other.x(), other.y(), width, start); b.setGeometry(other.x(), other.y(), width, end)
            a.opacity = max(0.0, 1 - t / .6); b.opacity = max(0.0, min(1.0, (t - .25) / .75)); a.update(); b.update()
        def end_():
            a.hide(); a.deleteLater(); self._morph = None; other.settle()
            if done: done()
        step(0.0)
        other.run = animate(other, duration or M.MEDIUM, step, QEasingCurve(QEasingCurve.Type.Linear), done=end_)

    def fold(self, done=None):
        """Fades and closes upward (the options after "Baixar"), then hides."""
        self.shown = False; self._token = None
        if calm() or not self.isVisible():
            self.settle(); self.hide()
            if done: done()
            return
        height = max(1, self.height()); content = self.content()
        pm = picture(content, QSize(self.width(), height)); self.lock_width(self.width()); self.setFixedHeight(height); content.hide()
        if self.ghost is None: self.ghost = Ghost(self)
        ghost = self.ghost; ghost.pixmap = pm; ghost.scale = 1.0; ghost.dx = 0.0; ghost.setGeometry(0, 0, self.width(), height); ghost.show(); ghost.raise_()
        def step(t):   # c038: the picture fades out before the closing space could cut it (no "faixa")
            self.setFixedHeight(int(round(height * (1 - t)))); ghost.opacity = max(0.0, 1 - t / .55); ghost.dy = -4 * t; ghost.update()
        def end():
            self.run = None
            if self.ghost is not None: self.ghost.hide(); self.ghost.pixmap = None
            self.setMinimumHeight(0); self.setMaximumHeight(16777215); self.unlock_width(); self.hide(); content.show()
            if done: done()
        step(0.0)
        self.run = animate(self, M.FAST, step, M.smooth(), done=end)   # c037: closing is quicker than opening


class _HiddenVeil:
    def isHidden(self): return True
    def isVisible(self): return False


_Hidden = _HiddenVeil()


def snapshot_fade(host, widget, value):
    """Fades `widget` (a direct child of `host`) through a transparent picture of it: no graphics effect."""
    ghosts = host.__dict__.setdefault('_snapshot_ghosts', {})
    ghost = ghosts.get(widget)
    if value >= 0.999 or value <= 0.01:
        if ghost is not None: ghost.hide(); ghost.deleteLater(); ghosts.pop(widget, None)
        widget.setVisible(value > 0.01); return
    if ghost is None:
        if widget.graphicsEffect() is not None: widget.setGraphicsEffect(None)
        if widget.width() <= 0 or widget.height() <= 0: widget.setVisible(True); return
        ghost = Ghost(host, picture(widget)); ghosts[widget] = ghost; ghost.show()
    widget.hide()
    ghost.setGeometry(widget.geometry()); ghost.opacity = value; ghost.update()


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
    """The Horizonte mark at the start of every reply (v1.0.6.1: 24 px box, closer to the text; it grows in)."""
    def __init__(self):
        super().__init__(); self.setFixedSize(24, 24); self.busy = False; self.angle = 0.0; self.picture = None; self.grow = 1.0
        from .visuals import BrandMark
        self.mark = BrandMark(20); self.mark.setParent(self); self.mark.move(2, 2)
        self.mark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    def set_busy(self, busy):
        self.busy = False   # v1.0.6 review: the mark stays still (the progress is shown in the reply)
    def prepare(self):
        """Hidden until pop() (the reply waits for the message to land)."""
        if not calm(): self.mark.hide()

    def pop(self, delay=0):
        """Grows from 60 % with a small overshoot (painted picture, no graphics effect)."""
        if calm() or not self.window().isVisible(): self.mark.show(); return
        self.picture = picture(self.mark); self.mark.hide(); self.grow = 0.0; self.update()
        curve = SPRING()
        def step(t): self.grow = t; self.update()
        def done(): self.picture = None; self.mark.show(); self.update()
        QTimer.singleShot(max(0, int(delay)), lambda: animate(self, M.FAST, step, M.bounce(), done=done))
    def paintEvent(self, event):
        if self.picture is None: return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        t = self.grow; p.setOpacity(max(0.0, min(1.0, t * 1.7))); scale = .6 + .4 * t
        p.translate(12, 12); p.scale(scale, scale); p.translate(-10, -10); p.drawPixmap(QPointF(0, 0), self.picture)


class Bubble(QFrame):
    """The user's message (the link), right-aligned. c028 (canvas "Tecla-A"): Horizonte green, with a small tail at
    the bottom right like a chat balloon."""
    TAIL = 7
    def __init__(self):
        super().__init__(); self.setObjectName('userBubble')
        row = QHBoxLayout(self); row.setSpacing(8)
        if REFERO(): row.setContentsMargins(12, 8, 16 + self.TAIL, 8)   # c034; c043: room for the tail at the bottom right
        else: row.setContentsMargins(14, 9, 14 + self.TAIL, 9)
        self.badge = QLabel(); self.badge.setObjectName('bubbleBadge'); row.addWidget(self.badge)
        self.text = QLabel(); self.text.setObjectName('bubbleText'); self.text.setProperty('i18n_verbatim', True)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); row.addWidget(self.text, 1)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed); self.held = False
        for label in (self.badge, self.text):
            policy = label.sizePolicy(); policy.setRetainSizeWhenHidden(True); label.setSizePolicy(policy)
    def hold(self, on):
        """v1.0.6.1: invisible but in its place (its picture is flying from the box to here)."""
        self.held = on; self.text.setVisible(not on); self.badge.setVisible(not on and bool(self.badge.text())); self.update()
    def set_link(self, source, link):
        self.badge.setText(source); self.badge.setVisible(bool(source))
        metrics = self.text.fontMetrics()
        if REFERO():   # c034: "youtube.com/watch?v=dAHV…Zg4" - the start of the link and its last characters
            shown = short_link(link); head, tail = shown, ''
            if metrics.horizontalAdvance(shown) > 230 and len(shown) > 8:
                head, tail = shown[:-3], shown[-3:]
                while head and metrics.horizontalAdvance(head + '…' + tail) > 230: head = head[:-1]
                self.text.setText(head + '…' + tail)
            else: self.text.setText(shown)
        else: self.text.setText(metrics.elidedText(link, Qt.TextElideMode.ElideMiddle, 460))
        self.text.setToolTip(link)
    def paintEvent(self, event):
        if self.held: return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if REFERO():   # c034 (canvas "Refero"): a grey balloon, round, with the thin green crescent on its left edge
            # c043 (canvas "Figurinha — ajustes finais", 02/12): and a tail at the bottom right - the line comes from you
            full = QRectF(self.rect()); r = full.adjusted(0, 0, -self.TAIL, 0); radius = min(16.0, r.height() / 2); small = 4.0   # c045: the cards' corner (16)
            body = QPainterPath()
            body.moveTo(r.left() + radius, r.top()); body.lineTo(r.right() - radius, r.top())
            body.quadTo(r.right(), r.top(), r.right(), r.top() + radius); body.lineTo(r.right(), r.bottom() - small)
            body.quadTo(r.right(), r.bottom(), r.right() - small, r.bottom()); body.lineTo(r.left() + radius, r.bottom())
            body.quadTo(r.left(), r.bottom(), r.left(), r.bottom() - radius); body.lineTo(r.left(), r.top() + radius)
            body.quadTo(r.left(), r.top(), r.left() + radius, r.top()); body.closeSubpath()
            tail = QPainterPath(); tail.moveTo(r.right() - 1, r.bottom() - 12); tail.lineTo(full.right(), full.bottom()); tail.lineTo(r.right() - small, r.bottom()); tail.closeSubpath()
            body = body.united(tail)
            p.fillPath(body, QColor('#2A2B2F') if T('window').lower() == '#111214' else QColor(T('raised')))
            inner = QPainterPath(); inner.addRoundedRect(r.translated(2, 0), radius, radius)
            outer = QPainterPath(); outer.addRoundedRect(r, radius, radius)   # the green crescent follows the corner
            crescent = QColor(T('accent')); crescent.setAlphaF(.7); p.fillPath(outer.subtracted(inner), crescent)
            return
        full = QRectF(self.rect()); r = full.adjusted(0, 0, -self.TAIL, 0)
        radius = min(16.0, r.height() / 2); small = 4.0
        path = QPainterPath()
        path.moveTo(r.left() + radius, r.top()); path.lineTo(r.right() - radius, r.top())
        path.quadTo(r.right(), r.top(), r.right(), r.top() + radius); path.lineTo(r.right(), r.bottom() - small)
        path.quadTo(r.right(), r.bottom(), r.right() - small, r.bottom()); path.lineTo(r.left() + radius, r.bottom())
        path.quadTo(r.left(), r.bottom(), r.left(), r.bottom() - radius); path.lineTo(r.left(), r.top() + radius)
        path.quadTo(r.left(), r.top(), r.left() + radius, r.top())
        tail = QPainterPath(); tail.moveTo(r.right() - 1, r.bottom() - 12); tail.lineTo(full.right(), full.bottom()); tail.lineTo(r.right() - small, r.bottom()); tail.closeSubpath()
        path = path.united(tail)
        p.fillPath(path, QColor(T('accent')))
        p.setPen(QPen(QColor(255, 255, 255, 70), 1)); p.drawLine(QPointF(r.left() + radius, r.top() + .5), QPointF(r.right() - radius, r.top() + .5))


def REFERO():
    from . import theme
    return getattr(theme, 'REFERO', False)


def short_link(link):
    """c034: the link as people read it - no https://, no www., the middle shortened by the label."""
    text = (link or '').strip()
    for head in ('https://', 'http://'):
        if text.lower().startswith(head): text = text[len(head):]; break
    if text.lower().startswith('www.'): text = text[4:]
    return text


class ReplyText(QLabel):
    """c028 (canvas "Tecla-A"): Horizonte's line inside a dark balloon whose tail points at the logo beside it.
    The balloon is only as wide as the text; the label itself keeps the reply's width (layouts unchanged).
    c029 (canvas "Digitando", approved 28/11): while Horizon really waits (analysing a link, saving photos) the balloon
    shows three dots; when the answer comes the balloon opens to the sentence's width and the text is revealed a
    little behind it by a soft edge. A changed sentence opens from the balloon's current width. A part of the
    sentence can be a link (the folder's name) - say(text, link, after, on_link)."""
    TAIL = 7; DOTS_W = 66; LINE_H = 34   # c045: the link balloon's height
    def __init__(self, text=''):
        super().__init__(''); self.setObjectName('replyText'); self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setContentsMargins(self.TAIL + 12, 7, 16, 7); self.setMouseTracking(True)   # c045 (02/12): the same room as the link balloon
        self.typing = False; self.parts = ('', '', ''); self.on_link = None
        self.width_now = None; self.reveal = 1.0; self._runs = []; self._doc = None
        self._dots = QTimer(self); self._dots.setInterval(33); self._dots.timeout.connect(self.update); self._born = 0
        if text: self.say(text)

    # ------------------------------------------------------------------ what it says
    def setText(self, text):
        self.say(text or '')

    def start_typing(self):
        """Three dots in a small balloon - only while something is really being waited for."""
        import time
        self.stop_runs(); self.typing = True; self.width_now = None; self.reveal = 0.0
        QLabel.setText(self, ' ')   # keeps one line of height
        self._born = time.monotonic(); self._dots.start(); self.update()

    def say(self, text, link='', after='', on_link=None):
        was = self.typing or bool(''.join(self.parts).strip())
        start_width = self.balloon_width()
        self.typing = False; self._dots.stop()
        self.parts = (text or '', link or '', after or ''); self.on_link = on_link; self._doc = None
        QLabel.setText(self, ''.join(self.parts))
        self.stop_runs()
        if not ''.join(self.parts) or calm() or not self.isVisible() or not was:
            self.width_now = None; self.reveal = 1.0; self.update(); return
        target = self.natural_width()
        self.width_now = start_width; self.reveal = 0.0
        def grow(t): self.width_now = start_width + (target - start_width) * t; self.update()
        def shown(t): self.reveal = t; self.update()
        def done(): self.width_now = None; self.update()
        self._runs = [animate(self, M.SLOW, grow, M.smooth(), done=done), animate(self, M.SLOW, shown, M.smooth(), delay=M.STAGGER)]

    def stop_runs(self):
        for run in self._runs:
            try:
                if run is not None: run.stop()
            except Exception: pass
        self._runs = []

    # ------------------------------------------------------------------ measuring
    def document(self):
        from PySide6.QtGui import QTextDocument
        import html
        if self._doc is None:
            doc = QTextDocument(); doc.setDocumentMargin(0); doc.setDefaultFont(self.font())
            colour = T('text'); accent = T('accent')
            pre, link, after = (html.escape(part).replace('\n', '<br>') for part in self.parts)
            anchor = (f'<a href="link" style="color:{accent}; font-weight:600; text-decoration: underline;">{link}</a>' if link else '')
            doc.setHtml(f'<span style="color:{colour}">{pre}{anchor}{after}</span>')
            self._doc = doc
        self._doc.setTextWidth(max(10, self.contentsRect().width()))
        return self._doc

    def natural_width(self):
        if self.typing: return self.DOTS_W
        if not ''.join(self.parts): return 0
        doc = self.document(); area = self.contentsRect().width()
        return int(min(area, math.ceil(doc.idealWidth())) + 28 + 2)

    def balloon_width(self):
        if self.typing: return self.DOTS_W
        return self.width_now if self.width_now is not None else self.natural_width()

    def resizeEvent(self, event):
        self._doc = None; super().resizeEvent(event)

    # ------------------------------------------------------------------ painting
    def balloon_color(self):
        if T('window').lower() == '#111214': return QColor('#1C1D21' if REFERO() else '#212226')   # c034: the Limpa balloon
        return QColor(T('raised'))

    def paintEvent(self, event):
        if not self.typing and not ''.join(self.parts): return
        import time
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.balloon_width(); h = self.LINE_H if self.typing else self.height()
        body = QRectF(self.TAIL, 0, max(30.0, w), h); radius = min(16.0, h / 2); small = 4.0
        path = QPainterPath()
        path.moveTo(body.left() + small, body.top()); path.lineTo(body.right() - radius, body.top())
        path.quadTo(body.right(), body.top(), body.right(), body.top() + radius); path.lineTo(body.right(), body.bottom() - radius)
        path.quadTo(body.right(), body.bottom(), body.right() - radius, body.bottom()); path.lineTo(body.left() + radius, body.bottom())
        path.quadTo(body.left(), body.bottom(), body.left(), body.bottom() - radius); path.lineTo(body.left(), body.top() + small)
        path.quadTo(body.left(), body.top(), body.left() + small, body.top())
        tail = QPainterPath(); tail.moveTo(0, 0); tail.lineTo(body.left() + small, 0); tail.lineTo(body.left() + 1, 12); tail.closeSubpath()
        p.fillPath(path.united(tail), self.balloon_color())
        if self.typing:   # three dots bouncing one after the other
            elapsed = (time.monotonic() - self._born) * 1000.0; dot = QColor(T('text_ter'))
            for i in range(3):
                phase = ((elapsed - i * 150) % 1100) / 1100.0
                bump = math.sin(min(1.0, phase / 0.6) * math.pi) if phase < 0.6 else 0.0
                c = QColor(dot); c.setAlphaF(0.35 + 0.65 * bump); p.setPen(Qt.PenStyle.NoPen); p.setBrush(c)
                p.drawEllipse(QRectF(body.left() + 16 + i * 12, h / 2 - 3.5 - 4 * bump, 7, 7))
            p.end(); return
        area = self.contentsRect(); doc = self.document()
        dpr = max(1.0, self.devicePixelRatioF())
        pm = QPixmap(int(math.ceil(area.width() * dpr)), int(math.ceil(area.height() * dpr))); pm.setDevicePixelRatio(dpr); pm.fill(Qt.GlobalColor.transparent)
        q = QPainter(pm); q.setRenderHint(QPainter.RenderHint.Antialiasing); doc.drawContents(q)
        if self.reveal < 1.0:   # the soft edge that sweeps left to right
            soft = 44.0; span = area.width() + soft; edge = -soft + span * self.reveal
            from PySide6.QtGui import QLinearGradient
            g = QLinearGradient(edge, 0, edge + soft, 0); g.setColorAt(0, QColor(0, 0, 0, 255)); g.setColorAt(1, QColor(0, 0, 0, 0))
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn); q.fillRect(QRectF(0, 0, area.width(), area.height()), g)
        q.end()
        p.setClipRect(body.adjusted(0, 0, -6, 0)); p.drawPixmap(area.topLeft(), pm); p.end()

    # ------------------------------------------------------------------ the link
    def link_at(self, pos):
        if not self.parts[1] or self.typing: return False
        area = self.contentsRect(); doc = self.document()
        return bool(doc.documentLayout().anchorAt(QPointF(pos.x() - area.left(), pos.y() - area.top())))

    def mouseMoveEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor if self.link_at(event.position()) else Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.link_at(event.position()) and self.on_link is not None:
            self.on_link(); event.accept(); return
        super().mousePressEvent(event)


def OPEN_CURVE():
    """The balloon opening: quick at first, settling softly (cubic-bezier .22, 1, .36, 1)."""
    curve = QEasingCurve(QEasingCurve.Type.BezierSpline); curve.addCubicBezierSegment(QPointF(.22, 1), QPointF(.36, 1), QPointF(1, 1)); return curve


def REVEAL_CURVE():
    curve = QEasingCurve(QEasingCurve.Type.BezierSpline); curve.addCubicBezierSegment(QPointF(.3, .7), QPointF(.3, 1), QPointF(1, 1)); return curve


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
        combo.model().dataChanged.connect(self.sync)   # c035: the best quality's own name ("1080p") reaches the button too
        combo.model().modelReset.connect(self.sync); self.sync()
    def fill(self):
        self.menu_.clear()
        for index in range(self.combo.count()):
            action = self.menu_.addAction(self.combo.itemText(index)); action.setCheckable(True); action.setChecked(index == self.combo.currentIndex())
            action.setEnabled(bool(self.combo.model().flags(self.combo.model().index(index, 0)) & Qt.ItemFlag.ItemIsEnabled))
            action.triggered.connect(lambda checked=False, i=index: self.combo.setCurrentIndex(i))
    def sync(self, *unused):
        self.setText(self.combo.currentText() or '—'); self.setToolTip(self.combo.toolTip())

    def enterEvent(self, event): self._hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self._hover = False; self.update(); super().leaveEvent(event)

    def paintEvent(self, event):
        """v1.0.6.1: drawn here so the text keeps its 12 px from the edge on every system (the macOS style
        ignored the stylesheet padding and the text touched the left side)."""
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); w, h = self.width(), self.height()
        back = QColor(T('window'))
        if getattr(self, '_hover', False) or self.isDown(): back = QColor(T('raised'))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(back); p.drawRoundedRect(QRectF(0, 0, w, h), 8, 8)
        font = self.font(); font.setPixelSize(13); font.setWeight(QFont.Weight.DemiBold); p.setFont(font)
        p.setPen(QColor(T('text') if self.isEnabled() else T('text_disabled')))
        room = max(10, w - 12 - 28)
        p.drawText(QRectF(12, 0, room, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, int(room)))
        arrow = QPainterPath(); cx, cy = w - 16, h / 2 + 1
        arrow.moveTo(cx - 4.5, cy - 2.5); arrow.lineTo(cx + 4.5, cy - 2.5); arrow.lineTo(cx, cy + 2.5); arrow.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('text_sec'))); p.drawPath(arrow)


class MenuPill(QPushButton):
    """c035: a button that opens a menu, drawn like the quality picker: 14 px of room on each side of the text and the
    small arrow at the right (the macOS style let "Máxima · 1280×720" touch the edges)."""
    SIDE = 14; ARROW = 30
    def sizeHint(self):
        font = self.font(); font.setPixelSize(13); font.setWeight(QFont.Weight.DemiBold)
        from PySide6.QtGui import QFontMetrics
        return QSize(QFontMetrics(font).horizontalAdvance(self.text()) + self.SIDE + self.ARROW + 4, max(32, self.minimumHeight()))
    def minimumSizeHint(self): return self.sizeHint()
    def setText(self, text): super().setText(text); self.updateGeometry()
    def enterEvent(self, event): self._hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self._hover = False; self.update(); super().leaveEvent(event)
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); w, h = self.width(), self.height()
        from . import theme
        dark = T('window').lower() == '#111214'
        back = QColor(('#303136' if getattr(self, '_hover', False) else '#26272B') if dark and getattr(theme, 'REFERO', False) else
                      (T('raised') if getattr(self, '_hover', False) else T('window')))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(back); p.drawRoundedRect(QRectF(0, 0, w, h), 8, 8)
        font = self.font(); font.setPixelSize(13); font.setWeight(QFont.Weight.DemiBold); p.setFont(font)
        p.setPen(QColor(T('text') if self.isEnabled() else T('text_disabled'))); room = max(10, w - self.SIDE - self.ARROW)
        p.drawText(QRectF(self.SIDE, 0, room, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, int(room)))
        arrow = QPainterPath(); cx, cy = w - 16, h / 2 + 1
        arrow.moveTo(cx - 4.5, cy - 2.5); arrow.lineTo(cx + 4.5, cy - 2.5); arrow.lineTo(cx, cy + 2.5); arrow.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('text_sec'))); p.drawPath(arrow)


class GradientProgress(QWidget):
    """6 px track, mint → blue fill that eases to the real percent, a light gliding over it."""
    def __init__(self):
        super().__init__(); self.setFixedHeight(6); self.value = 0.0; self.target = 0.0; self.glide = 0.0; self.indeterminate = False; self.drawn = 1.0
        self.timer = QTimer(self); self.timer.setInterval(16); self.timer.timeout.connect(self.tick); self.last = time.monotonic()
    def set_value(self, fraction, indeterminate=False):
        self.indeterminate = indeterminate
        if fraction is not None: self.target = max(0.0, min(1.0, fraction))
        if calm(): self.value = self.target; self.update(); self.timer.stop(); return
        if not self.timer.isActive(): self.last = time.monotonic(); self.timer.start()
    def draw_in(self, delay=0):
        """The track draws itself from the left (0,5 s), like the mockup."""
        if calm() or not self.window().isVisible(): self.drawn = 1.0; self.update(); return
        self.drawn = 0.0; self.update()
        QTimer.singleShot(max(0, int(delay)), lambda: animate(self, M.SLOW, lambda t: (setattr(self, 'drawn', t), self.update()), M.smooth()))

    def tick(self):
        now = time.monotonic(); dt = now - self.last; self.last = now
        if not self.isVisible():
            # c048b (user, 05/12): while another screen is on, the bar keeps up with the download instead of freezing
            # where it was and jumping when you come back
            self.value = self.target; self.timer.stop(); return
        self.value += (self.target - self.value) * min(1.0, dt * 4.5)
        self.glide = (now / 1.3) % 1.0; self.update()   # from the clock: the light is where it would be, never restarts

    def showEvent(self, event):
        super().showEvent(event)
        self.value = self.target; self.last = time.monotonic()
        if not calm() and not self.timer.isActive(): self.timer.start()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height(); shown = w * self.drawn
        if shown <= 0.5: return
        p.setClipRect(QRectF(0, 0, shown, h))
        track = QColor(T('text')); track.setAlphaF(.12); p.setBrush(track); p.drawRoundedRect(QRectF(0, 0, shown, h), 3, 3)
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
        if state == 'done': animate(self, M.EMPHASIS, lambda t: (setattr(self, 'pop', t), self.update()), M.bounce(), start=.4)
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


# v1.0.6.1 review: the flowing border around the box while working is off (kept for another use)
FLOW_BORDER = False
LINE_REST = True   # c034: the resting box is a short grey line (False: the "Colar um link" pill of c027)
FLOOR = True   # c034: a soft floor behind the docked box instead of the heavy shadow (canvas "Limpa"/"Refero")


class Composer(QFrame):
    """The rounded link box: the field and the round send button on one line.
    A soft shadow on the start screen; a flowing mint→blue border while something is working.
    v1.0.6 review: no "+" (kept hidden for compatibility), the send button beside the field."""
    sent = Signal()
    plus = Signal()
    def __init__(self, placeholder, plus_tip):
        super().__init__(); self.setObjectName('composer'); self.busy = False; self.hero = True; self.flow = 0.0; self.rest = 0.0
        self.timer = QTimer(self); self.timer.setInterval(33); self.timer.timeout.connect(self.tick)
        row = QHBoxLayout(self); row.setContentsMargins(22, 9, 9, 9); row.setSpacing(10)
        from PySide6.QtWidgets import QLineEdit
        self.field = QLineEdit(); self.field.setObjectName('composerField'); self.field.setPlaceholderText(placeholder)
        self.field.setFrame(False); self.field.setMinimumHeight(30); self.field.returnPressed.connect(self.sent.emit)
        self.field.textChanged.connect(lambda *_: self.refresh_send()); row.addWidget(self.field, 1)
        from .visuals import icon
        self.plus_button = QPushButton(self); self.plus_button.setObjectName('composerPlus'); self.plus_button.setIcon(icon('plus'))
        self.plus_button.setToolTip(plus_tip); self.plus_button.clicked.connect(self.plus.emit); self.plus_button.hide()
        self.send_button = SendKey(); self.send_button.setObjectName('composerSend'); self.send_button.setFixedSize(38, 38)
        self.send_button.setCursor(Qt.CursorShape.PointingHandCursor); self.send_button.clicked.connect(self.sent.emit)
        self.send_button.setAccessibleName(tr('Enviar')); row.addWidget(self.send_button, 0, Qt.AlignmentFlag.AlignVCenter); self.refresh_send()
    def refresh_send(self):
        from .visuals import icon
        ready = bool(self.field.text().strip())
        self.send_button.setProperty('ready', ready)
        green = self.hero or ready   # c032: green at the start or with a link typed; grey in the conversation
        self.send_button.setIcon(icon('send', color=T('on_accent') if green else T('text_sec')))
        self.send_button.style().unpolish(self.send_button); self.send_button.style().polish(self.send_button)
    def set_busy(self, busy):
        self.busy = busy
        if busy and FLOW_BORDER and not calm(): self.timer.start()
        else: self.timer.stop()
        self.update()
    def tick(self): self.flow = (self.flow + 33 / 2600.0) % 1.0; self.update()
    wake = Signal()
    def set_rest(self, value):
        """c025 (canvas "Barra do chat que recolhe", option B): 0 = the open box, 1 = a small line at the bottom."""
        self.rest = max(0.0, min(1.0, value)); open_ = self.rest < 0.2
        if self.field.isHidden() == open_:
            if not open_: self.plus_was_shown = not self.plus_button.isHidden()
            self.field.setVisible(open_); self.send_button.setVisible(open_)
            self.plus_button.setVisible(open_ and getattr(self, 'plus_was_shown', False))   # the Transcrever "+" rests with the box
        self.setCursor(Qt.CursorShape.ArrowCursor if open_ else Qt.CursorShape.PointingHandCursor)
        self.setToolTip('' if open_ else tr('Colar um link'))
        self.update()
    def paint_glow(self, p, rect, radius):
        """c027: the light around the border (mint → blue) fades in while the box grows under the mouse and fades
        out when it is open or when the mouse goes away - never switched on or off at once."""
        glow = getattr(self, 'glow', 0.0)
        if glow <= 0.01: return
        w = max(1.0, rect.width()); shift = -(time.monotonic() % 1.6) / 1.6 * w * 1.2
        gradient = QLinearGradient(rect.left() + shift, 0, rect.left() + shift + w * 1.2, 0); gradient.setSpread(QLinearGradient.Spread.RepeatSpread)
        for at, name in ((0, 'accent'), (.5, 'info'), (1, 'accent')):
            color = QColor(T(name)); color.setAlphaF(glow); gradient.setColorAt(at, color)
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(gradient, 1.6)); p.drawRoundedRect(rect, radius, radius)

    def set_glow(self, target, duration):
        start = getattr(self, 'glow', 0.0)
        run = getattr(self, 'glow_run', None)
        if run is not None: run.stop()
        if calm(): self.glow = 0.0; self.update(); return
        def step(t): self.glow = start + (target - start) * t; self.update()
        self.glow_run = animate(self, M.clamp(duration), step, M.smooth(), done=lambda: setattr(self, 'glow_run', None))

    def mousePressEvent(self, event):
        if self.rest > 0.3: self.wake.emit(); event.accept(); return
        super().mousePressEvent(event)
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.rest > 0:
            # c026 (option A): the resting box is a small pill "Colar um link ⌘L"; while it grows back a light runs
            # around its border (mint → blue) and stops once it is open
            k = self.rest; radius = min(22.0, rect.height() / 2)
            if LINE_REST:   # c034 (canvas "Chat-mola", barrinha): the box goes straight to a short grey line, its colour turning on the way
                self.paint_surface(p, rect, radius)
                tint = max(0.0, min(1.0, (k - 0.35) / 0.65)); tint = tint * tint * (3 - 2 * tint)
                if tint > 0:
                    hover = self.underMouse()
                    grey = QColor('#8A8B90' if hover else '#6A6B70') if T('window').lower() == '#111214' else QColor(T('border_strong'))
                    grey.setAlphaF(tint); p.setPen(Qt.PenStyle.NoPen); p.setBrush(grey); p.drawRoundedRect(rect, radius, radius)
                return
            self.paint_surface(p, rect, radius)
            shown = max(0.0, min(1.0, (k - 0.55) / 0.45))
            if shown > 0:   # c027: only "Colar um link", centred
                font = self.font(); font.setPixelSize(13); p.setFont(font)
                ink = QColor(T('text_sec')); ink.setAlphaF(shown); p.setPen(ink)
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, tr('Colar um link'))
            self.paint_glow(p, rect, radius); return
        if self.busy and FLOW_BORDER:
            w = rect.width(); shift = -self.flow * 3 * w
            gradient = QLinearGradient(rect.left() + shift, 0, rect.left() + shift + w * 1.5, 0)
            gradient.setSpread(QLinearGradient.Spread.RepeatSpread)
            gradient.setColorAt(0, QColor(T('accent'))); gradient.setColorAt(.5, QColor(T('info'))); gradient.setColorAt(1, QColor(T('accent')))
            p.setPen(QPen(gradient, 1.6))
            p.setBrush(QColor(T('surface'))); p.drawRoundedRect(rect, 22, 22)
        else:
            self.paint_surface(p, rect, 22)
        if not self.hero: self.paint_glow(p, rect, 22)

    def paint_surface(self, p, rect, radius):
        """c030 (canvas "Tecla-A"): the box is a lit surface - a little lighter at the top, a fine light ring and a
        light line along the top edge (its soft shadow below is ComposerShadow, behind it)."""
        dark = T('window').lower() == '#111214'
        if dark and REFERO():   # c034 (canvas "Refero"): flat, with a fine ring - no lit top, no gradient
            p.setPen(QPen(QColor(255, 255, 255, 20), 1)); p.setBrush(QColor('#1E1F23')); p.drawRoundedRect(rect, radius, radius); return
        if dark:
            fill = QLinearGradient(0, rect.top(), 0, rect.bottom()); fill.setColorAt(0, QColor('#1B1C20')); fill.setColorAt(1, QColor('#16171A'))
            p.setPen(QPen(QColor(255, 255, 255, 20), 1)); p.setBrush(fill)
        else:
            p.setPen(QPen(QColor(T('border')), 1)); p.setBrush(QColor(T('surface')))
        p.drawRoundedRect(rect, radius, radius)
        p.setPen(QPen(QColor(255, 255, 255, 16 if dark else 120), 1))
        inset = min(radius, rect.width() / 2)
        p.drawLine(QPointF(rect.left() + inset, rect.top() + 1.5), QPointF(rect.right() - inset, rect.top() + 1.5))

    # the soft shadow below the box lives on a layer behind it (the box cannot paint outside itself)
    def follow_shadow(self):
        host = self.parentWidget()
        if host is None: return
        shadow = getattr(self, 'shadow', None)
        if shadow is None or shadow.parentWidget() is not host:
            shadow = ComposerShadow(host); self.shadow = shadow
        shadow.place(self); shadow.stackUnder(self)
    def moveEvent(self, event): super().moveEvent(event); self.follow_shadow()
    def resizeEvent(self, event): super().resizeEvent(event); self.follow_shadow()
    def showEvent(self, event): super().showEvent(event); self.follow_shadow()
    def hideEvent(self, event):
        super().hideEvent(event)
        if getattr(self, 'shadow', None) is not None: self.shadow.hide()


class ComposerShadow(QWidget):
    """c030: the box's shadow (canvas: 0 10px 28px rgba(0,0,0,.38) and 0 1px 2px rgba(0,0,0,.4)), painted as soft
    layers on a transparent widget just behind the box."""
    PAD = 30
    def __init__(self, host):
        super().__init__(host); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True); self.box = QRect()
    FLOOR_H = 120
    def place(self, composer):
        if FLOOR:   # c034: the floor - the conversation fades into the window's colour behind the docked box
            host = composer.parentWidget(); self.box = QRect()
            if host is None or composer.hero or not composer.isVisible(): self.hide(); return
            self.setGeometry(0, host.height() - self.FLOOR_H, host.width(), self.FLOOR_H); self.show(); self.update(); return
        r = composer.geometry(); self.box = QRect(self.PAD, self.PAD, r.width(), r.height())
        self.setGeometry(r.adjusted(-self.PAD, -self.PAD, self.PAD, self.PAD))
        self.setVisible(composer.isVisible() and r.width() > 4); self.radius = min(22.0, r.height() / 2); self.update()
    def paintEvent(self, event):
        if FLOOR:
            p = QPainter(self); g = QLinearGradient(0, 0, 0, self.height())
            edge = QColor(T('window')); clear = QColor(edge); clear.setAlpha(0)
            g.setColorAt(0, clear); g.setColorAt(.72, edge); g.setColorAt(1, edge); p.fillRect(self.rect(), g); p.end(); return
        if self.box.isEmpty(): return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        dark = T('window').lower() == '#111214'
        base = QRectF(self.box).translated(0, 10); layers = 14
        for i in range(layers, 0, -1):   # a wide, soft shadow 10 px down
            spread = i * 2.0; alpha = int((12 if dark else 4) * (1 - (i - 1) / layers))
            p.setBrush(QColor(0, 0, 0, alpha)); r = base.adjusted(-spread, -spread, spread, spread)
            p.drawRoundedRect(r, self.radius + spread, self.radius + spread)
        p.setBrush(QColor(0, 0, 0, 70 if dark else 24)); r = QRectF(self.box).translated(0, 1).adjusted(-.5, 0, .5, .5)
        p.drawRoundedRect(r, self.radius, self.radius)   # the close, crisp shadow
        p.end()


GROW_GLOW = False   # c028: the user turned the light around the growing box off (kept, not removed)


class ComposerRest(QObject):
    """c025 (approved option B): after the first link the box rests as a small line at the bottom and grows back when
    the mouse comes near (or on a click on it, or ⌘L). It grows and shrinks inside its own fixed band at the bottom,
    so nothing above it moves. On the start screen (nothing sent yet) it stays the big box."""
    def __init__(self, host):
        super().__init__(host); self.host = host; self.rest = 0.0; self.target = 0.0; self.run = None; self.hold_until = 0.0; self.away_since = None
        self.timer = QTimer(self); self.timer.setInterval(60); self.timer.timeout.connect(self.poll); self.timer.start()
        host.composer.wake.connect(self.wake)
        host.composer.sent.connect(self.sent)
        host.installEventFilter(self)
        from PySide6.QtGui import QKeySequence, QShortcut
        shortcut = QShortcut(QKeySequence('Ctrl+L'), host); shortcut.setContext(Qt.ShortcutContext.WindowShortcut);   # c027: works wherever the focus is (only the visible screen's)
        shortcut.activated.connect(self.wake)
        self.open_rect = QRect()

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self.host and event.type() == QEvent.Type.Show: self.poll()   # before the first paint of the screen
        elif obj is self.host and event.type() == QEvent.Type.Hide: self.was_visible = False
        return False

    OPEN_W = 684   # c028: open after a link, the box is as wide as the video card (canvas "Composer-onda", approved)

    def open_base(self, open_rect):
        """The open box: on the start screen the big box as placed; afterwards the card's width, centred."""
        if self.host.composer.hero: return QRect(open_rect)
        width = min(open_rect.width(), self.OPEN_W)
        return QRect(open_rect.center().x() - width // 2, open_rect.y(), width, open_rect.height())

    def pill(self, base):
        """c028: the resting pill shares the open box's centre - it only grows to the sides (and a little up and
        down), it never slides."""
        centre = base.center()
        if LINE_REST: return QRect(centre.x() - 60, centre.y() - 2, 120, 5)
        return QRect(centre.x() - 98, centre.y() - 17, 196, 34)

    def shape_at(self, open_rect, k):
        base = self.open_base(open_rect)
        return self.pill(base) if k >= 1 else base

    def shape(self, open_rect):
        """The box's rectangle for the current rest: the open box, the small pill, or between (same centre)."""
        self.open_rect = QRect(open_rect)
        base = self.open_base(open_rect)
        if self.rest <= 0: return base
        k = self.rest; k = k * k * (3 - 2 * k)
        line = self.pill(base)
        lerp = lambda a, b: int(round(a + (b - a) * k))
        return QRect(lerp(base.x(), line.x()), lerp(base.y(), line.y()), lerp(base.width(), line.width()), lerp(base.height(), line.height()))

    def wanted(self):
        import time
        host = self.host; composer = host.composer
        if composer.hero or not host.isVisible(): return 0.0   # start screen: the big box
        if composer.field.hasFocus() or composer.field.text().strip() or time.monotonic() < self.hold_until: return 0.0
        from PySide6.QtGui import QCursor
        point = host.mapFromGlobal(QCursor.pos()); r = self.open_base(self.open_rect)
        # c027: resting, the mouse has to come to the pill itself; open, it stays open while over the box
        if self.target >= 1.0 and self.rest > 0.5:
            pill = self.shape_at(r, 1.0).adjusted(-18, -22 if LINE_REST else -14, 18, 22 if LINE_REST else 14)
            near = pill.contains(point)
        else:
            near = r.left() - 24 <= point.x() <= r.right() + 24 and r.top() - 10 <= point.y() <= host.height() + 4
        return 0.0 if near else 1.0

    def poll(self):
        import time
        visible = self.host.isVisible()
        if visible and not getattr(self, 'was_visible', False):   # a screen that opens shows its box as it should be, at once
            self.was_visible = True; self.away_since = None
            if self.run is not None: self.run.stop(); self.run = None
            self.target = self.wanted(); self.host.composer.opening = False; self.set(self.target); return
        self.was_visible = visible
        if time.monotonic() < getattr(self, 'forced_until', 0): return
        want = self.wanted()
        if want == 1.0 and self.target == 0.0:   # closing waits a little, so it does not flicker when the mouse passes by
            if self.away_since is None: self.away_since = time.monotonic(); return
            if time.monotonic() - self.away_since < 0.45: return
        self.away_since = None
        if want != self.target: self.go(want)

    def go(self, target, duration=M.MEDIUM, curve=None):
        self.target = target
        if self.run is not None: self.run.stop(); self.run = None
        start = self.rest; composer = self.host.composer
        composer.opening = target < start
        if GROW_GLOW and target < start: composer.set_glow(1.0, M.FAST)   # c028: the light is off (GROW_GLOW)
        elif getattr(composer, 'glow', 0) > 0: composer.set_glow(0.0, M.FAST)
        def done():
            self.run = None; composer.opening = False; composer.update()
            if GROW_GLOW and target == 0.0: composer.set_glow(0.0, M.FAST)
        if calm() or not self.host.isVisible(): self.set(target); done(); return
        self.run = animate(self.host, M.clamp(duration), lambda t: self.set(start + (target - start) * t), curve or M.smooth(), done=done)

    def dock_with(self, duration, curve):
        """c026: after a link is sent the box goes down and narrows into the pill in the same movement."""
        import time
        field = self.host.composer.field
        if not self.host.isVisible(): return
        field.clearFocus(); self.forced_until = time.monotonic() + duration / 1000.0 + 0.1
        self.go(1.0, duration, curve)

    def set(self, value):
        self.rest = value; self.host.composer.set_rest(value); self.host.place()

    def sent(self):
        field = self.host.composer.field
        if field.text().strip(): QTimer.singleShot(60, field.clearFocus)   # after a link goes, the box may rest

    def wake(self):
        import time
        self.hold_until = time.monotonic() + 1.5; self.go(0.0)
        QTimer.singleShot(60, self.host.composer.field.setFocus)


class SendKey(QPushButton):
    """c030 (canvas "Tecla-A"): the send key is a green ball with a soft green glow around it - painted here, no
    border (the stylesheet's lit top edge drew a white arc on a round key). c032: grey in the conversation."""
    def green(self):
        box = self.parentWidget()
        while box is not None and not hasattr(box, 'hero'): box = box.parentWidget()
        if box is None: return True
        return bool(box.hero or box.field.text().strip())
    def __init__(self):
        super().__init__(); self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
    def paintEvent(self, event):
        from PySide6.QtGui import QRadialGradient
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2); r = 16.0
        hover = self.underMouse() and self.isEnabled()
        if not self.green():   # c032: in the conversation the key is grey again (green only at the start or with a link typed)
            body = QColor(T('raised')).lighter(118 if hover else 100)
            p.setPen(QPen(QColor(255, 255, 255, 26), 1)); p.setBrush(body); p.drawEllipse(c, r, r)
            icon = self.icon()
            if not icon.isNull(): pm = icon.pixmap(16, 16); p.drawPixmap(int(c.x() - 8), int(c.y() - 8), pm)
            p.end(); return
        accent = QColor(T('accent'))
        body = QColor(T('accent_hover')) if hover else accent
        if self.isDown(): body = QColor(T('accent_pressed'))
        glow = QRadialGradient(c, r + 3); g = QColor(accent); g.setAlpha(70 if hover else 46)
        glow.setColorAt(r / (r + 3) * .96, g); g2 = QColor(accent); g2.setAlpha(0); glow.setColorAt(1, g2)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(glow); p.drawEllipse(c, r + 3, r + 3)
        p.setBrush(body); p.drawEllipse(c, r, r)
        icon = self.icon()
        if not icon.isNull():
            size = 16; pm = icon.pixmap(size, size)
            p.drawPixmap(int(c.x() - size / 2), int(c.y() - size / 2), pm)
        p.end()


class Chip(QPushButton):
    def __init__(self, text, callback):
        super().__init__(text); self.setObjectName('heroChip'); self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.clicked.connect(callback)
