"""Luminous outline that crosses a queue row once when its download really completes
(and, in red, when it fails - the failed row then stays marked until it is removed).

A transparent, mouse-transparent overlay is laid over the row inside the table's
viewport, so the row's widgets, sizes and layout are untouched. One QPropertyAnimation
(about 1.2 s) moves a short mint band along the rounded outline from left to right and
fades it at the end, with a soft inner glow over the row; then the overlay deletes
itself - nothing keeps running. A failure uses the same sweep in red, and the outline
and a light red tint remain (static, no timer) while the row is failed.
With "reduce motion" turned on in the system, a static outline is shown briefly instead.
"""
import os
import subprocess
import sys
from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

DURATION_MS = 1200
STATIC_MS = 900
RADIUS = 8
BAND = 0.32          # band width, as a fraction of the row width
SAMPLES = 32
INNER_FILL = 0.16     # inner glow following the band (over thumbnail and text)
INNER_EDGE = 0.22
STATIC_TINT = 0.09    # light red tint kept on a failed row
_reduce_motion = None


def reduce_motion():
    """System preference, read once. macOS: Accessibility > Display > Reduce motion;
    Windows: 'Show animations in Windows' turned off. HORIZON_REDUCE_MOTION=1/0 overrides."""
    global _reduce_motion
    forced = os.environ.get('HORIZON_REDUCE_MOTION')
    if forced in ('0', '1'):
        return forced == '1'
    if _reduce_motion is None:
        _reduce_motion = False
        try:
            if sys.platform == 'darwin':
                out = subprocess.run(['defaults', 'read', 'com.apple.universalaccess', 'reduceMotion'],
                                     capture_output=True, text=True, timeout=2)
                _reduce_motion = out.stdout.strip() == '1'
            elif os.name == 'nt':
                import ctypes
                enabled = ctypes.c_bool(True)
                ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)  # SPI_GETCLIENTAREAANIMATION
                _reduce_motion = not enabled.value
        except Exception:
            _reduce_motion = False
    return _reduce_motion


def glow_color(kind='completed'):
    from .theme import T, mode
    if kind == 'failed':
        from .status_palette import COLORS
        return QColor(COLORS['failed'])
    return QColor(T('accent_hover') if mode() == 'dark' else T('accent'))


class CompletionGlow(QWidget):
    """Overlay for one row. `locate()` returns the row rectangle in viewport coordinates
    (or None when the row is out of view). `keep()` (persistent marks only) says whether
    the row still deserves the mark; when it returns False the mark is removed."""

    def __init__(self, viewport, locate, still=None, kind='completed', animate=True, keep=None):
        super().__init__(viewport)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.locate = locate
        self.kind = kind
        self.keep = keep
        self.persistent = kind == 'failed'
        self.still = reduce_motion() if still is None else still
        self.resting = False   # failed rows end in a static, permanent state
        self._progress = 0.0
        self.animation = None
        if self.persistent and (self.still or not animate):
            self.resting = True
        elif self.still:
            self._progress = 0.5
            QTimer.singleShot(STATIC_MS, self.finish)
        else:
            self.animation = QPropertyAnimation(self, b'progress', self)
            self.animation.setDuration(DURATION_MS); self.animation.setStartValue(0.0); self.animation.setEndValue(1.0)
            self.animation.setEasingCurve(QEasingCurve.Type.InOutSine)
            self.animation.finished.connect(self.done)
        if not self.follow():
            if self.persistent:
                self.hide(); return
            QTimer.singleShot(0, self.finish); return
        self.show(); self.raise_()
        if self.animation: self.animation.start()

    def follow(self):
        rect = self.locate()
        if rect is None or rect.isEmpty():
            return False
        if self.geometry() != rect:
            self.setGeometry(rect)
        return True

    def sync(self):
        """Persistent marks: called after the queue refreshes, scrolls or resizes."""
        if self.keep is not None and not self.keep():
            self.finish(); return
        if self.follow():
            self.show(); self.raise_()
        else:
            self.hide()

    def get_progress(self): return self._progress

    def set_progress(self, value):
        self._progress = value
        if not self.follow():  # row removed / filtered / window closing: stop at once
            if self.persistent:
                self.animation.stop(); self.resting = True; self.sync(); return
            self.finish(); return
        self.update()

    progress = Property(float, get_progress, set_progress)

    def done(self):
        if self.persistent:
            self.resting = True; self.animation = None; self.update()
        else:
            self.finish()

    def finish(self):
        if self.animation:
            self.animation.stop()
        self.hide(); self.deleteLater()

    def paintEvent(self, event):
        width, height = self.width(), self.height()
        if width < 4 or height < 4:
            return
        color = glow_color(self.kind)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath(); path.addRoundedRect(QRectF(1.5, 1.5, width - 3, height - 3), RADIUS, RADIUS)
        if self.resting or self.still:
            self._paint_static(painter, path, color, 1.0 if self.resting else 0.55)
            painter.end(); return
        p = self._progress
        appear = min(1.0, p / 0.12)                                  # emerges at the left end
        center = -BAND + p * (1 + 2 * BAND)                          # band travels across the whole row
        if self.persistent:                                          # failure: the red stays behind the band
            self._paint_static(painter, path, color, appear * min(1.0, max(0.0, center)), clip_to=center * width)
            strength = appear * (1.0 if p < 0.8 else max(0.35, (1.0 - p) / 0.2))
        else:
            fade = 1.0 if p < 0.72 else max(0.0, (1.0 - p) / 0.28)   # vanishes on reaching the right end
            strength = fade * appear
        gradient = QLinearGradient(0, 0, width, 0)
        for step in range(SAMPLES + 1):                              # soft tail behind, short fade ahead
            x = step / SAMPLES; d = x - center
            alpha = max(0.0, 1 - (-d / BAND if d < 0 else d / (BAND / 2)))
            c = QColor(color); c.setAlphaF(alpha * alpha * strength); gradient.setColorAt(x, c)
        # Inner glow: the same band lights the inside of the row, over the thumbnail and text.
        painter.save(); painter.setClipPath(path)
        from .theme import mode
        soft = 1.0 if mode() == 'dark' else 0.6                      # lighter wash on a white background
        painter.setOpacity(INNER_FILL * soft); painter.fillPath(path, gradient)
        painter.setOpacity(INNER_EDGE * soft); painter.setPen(QPen(gradient, 14)); painter.drawPath(path)
        painter.restore()
        for pen_width, alpha in ((6, 0.18), (3.5, 0.32), (1.5, 1.0)):   # soft outer glow, then the crisp line
            pen = QPen(gradient, pen_width); painter.setOpacity(alpha)
            painter.setPen(pen); painter.drawPath(path)
        painter.end()

    def _paint_static(self, painter, path, color, level, clip_to=None):
        if level <= 0:
            return
        painter.save()
        if clip_to is not None:
            painter.setClipRect(QRectF(0, 0, max(0.0, clip_to), self.height()))
        tint = QColor(color); tint.setAlphaF(STATIC_TINT * level); painter.fillPath(path, tint)
        line = QColor(color); line.setAlphaF(0.9 * level); painter.setPen(QPen(line, 1.5)); painter.drawPath(path)
        painter.restore()


# ---------------------------------------------------------------------------
# r6 (revisão geral): the shared visual system for downloads and transcription.
#   progress   - translucent green fill inside the card, left to right, from a REAL fraction
#   processing - two yellow beams half a perimeter apart, orbiting the rounded outline
#   (complete / failed use CompletionGlow above; None clears everything, no timer left)
# ---------------------------------------------------------------------------
from PySide6.QtCore import QVariantAnimation

ORBIT_MS = 1900          # one pass of the bottom strip
BEAM = 0.11              # beam length, as a fraction of the perimeter
FILL_ALPHA = 0.16


ORANGE = {'dark': '#FF9F43', 'light': '#C25E00'}
STRIP = 0.32             # strip length, as a fraction of the bottom edge


def beam_color(tone='warning'):
    """Processing light: orange (r6, 03/11); 'accent' = green."""
    from .theme import mode
    return glow_color() if tone == 'accent' else QColor(ORANGE['light' if mode() == 'light' else 'dark'])


class ActivityOverlay(QWidget):
    """Mouse-transparent layer over a card. `locate()` gives the card rectangle in the
    parent's coordinates (None = out of view). Only 'processing' runs a timer, and only
    while visible; 'progress' repaints when the real value changes."""

    def __init__(self, parent, locate, radius=RADIUS, tone='warning'):
        super().__init__(parent)
        self.tone = tone
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.locate = locate; self.radius = radius
        self.kind = None; self.fraction = None; self.shown_fraction = 0.0; self.phase = 0.0
        self.still = reduce_motion()
        self.orbit = QVariantAnimation(self); self.orbit.setStartValue(0.0); self.orbit.setEndValue(1.0)
        self.orbit.setDuration(ORBIT_MS); self.orbit.setLoopCount(-1)
        self.orbit.valueChanged.connect(self._turn)
        self.ease = QVariantAnimation(self); self.ease.setDuration(280); self.ease.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.ease.valueChanged.connect(self._ease)
        parent.installEventFilter(self)  # r6: re-fit when the card/viewport is resized or shown
        self.hide()

    def eventFilter(self, watched, event):
        if self.kind is not None and event.type() in (event.Type.Resize, event.Type.Show, event.Type.LayoutRequest):
            self.sync()
        return False

    # -- state -------------------------------------------------------------
    def set_state(self, kind, fraction=None):
        """kind: 'progress' (needs a real fraction 0..1), 'processing' or None."""
        if kind == 'progress' and fraction is None:
            kind = None  # never invent a percentage
        if kind == 'progress':
            fraction = max(0.0, min(1.0, float(fraction)))
            if self.kind != 'progress': self.shown_fraction = fraction
            elif fraction != self.fraction and not self.still:
                self.ease.stop(); self.ease.setStartValue(self.shown_fraction); self.ease.setEndValue(fraction); self.ease.start()
            else: self.shown_fraction = fraction
        self.kind = kind; self.fraction = fraction if kind == 'progress' else None
        if kind != 'processing': self.orbit.stop()
        if kind is None:
            self.ease.stop(); self.hide(); return
        self.sync()
        if kind == 'processing' and not self.still and self.isVisible() and self.orbit.state() != QVariantAnimation.State.Running:
            self.orbit.start()
        self.update()

    def clear(self):
        self.set_state(None)

    def running(self):
        return self.orbit.state() == QVariantAnimation.State.Running or self.ease.state() == QVariantAnimation.State.Running

    def sync(self):
        if self.kind is None: self.hide(); return
        try: rect = self.locate()
        except RuntimeError: rect = None
        if rect is None or rect.isEmpty():
            self.orbit.stop(); self.hide(); return
        if self.geometry() != rect: self.setGeometry(rect)
        self.show(); self.raise_()
        if self.kind == 'processing' and not self.still and self.orbit.state() != QVariantAnimation.State.Running: self.orbit.start()

    def hideEvent(self, event):
        self.orbit.stop(); super().hideEvent(event)

    def _turn(self, value):
        # r6: follow the card every frame - a card resized after the animation started (e.g. the
        # transcription panel growing on the first analysis) never leaves the light misplaced.
        try: rect = self.locate()
        except RuntimeError: rect = None
        if rect is not None and not rect.isEmpty() and self.geometry() != rect: self.setGeometry(rect)
        self.phase = float(value); self.update()

    def _ease(self, value):
        self.shown_fraction = float(value); self.update()

    # -- painting ----------------------------------------------------------
    def paintEvent(self, event):
        width, height = self.width(), self.height()
        if width < 6 or height < 6 or self.kind is None: return
        painter = QPainter(self); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath(); path.addRoundedRect(QRectF(1.5, 1.5, width - 3, height - 3), self.radius, self.radius)
        if self.kind == 'progress':
            from .theme import mode
            green = glow_color(); edge = width * self.shown_fraction
            gradient = QLinearGradient(0, 0, max(1.0, edge), 0)
            base = QColor(green); base.setAlphaF(FILL_ALPHA * (1.0 if mode() == 'dark' else 0.8))
            front = QColor(green); front.setAlphaF(min(1.0, base.alphaF() * 1.8))
            gradient.setColorAt(0, base); gradient.setColorAt(max(0.0, 1 - 10 / max(10.0, edge)), base); gradient.setColorAt(1, front)
            painter.setClipPath(path); painter.fillRect(QRectF(0, 0, edge, height), gradient)
        else:
            self._bottom_strip(painter, width, height, beam_color(self.tone))
        painter.end()

    def _bottom_strip(self, painter, width, height, color):
        """r6 (03/11): processing = an orange light running along the BOTTOM edge only, left
        to right, wrapping around like a conveyor: what leaves on the right comes back in on the
        left (no fade, no bounce). Sides/top untouched; size unchanged."""
        left = self.radius; right = width - self.radius; span = max(1.0, right - left)
        y = height - 1.5
        if self.still:  # reduced motion: a quiet static line
            c = QColor(color); c.setAlphaF(0.55); painter.setPen(QPen(c, 1.5)); painter.drawLine(QPointF(left, y), QPointF(right, y)); return
        band = span * STRIP
        head = left + self.phase * span                                   # linear: constant speed
        clear = QColor(color); clear.setAlphaF(0)
        mid = QColor(color); mid.setAlphaF(0.55); full = QColor(color)
        painter.save(); painter.setClipRect(QRectF(left, 0, span, height))
        for tip in (head, head + span):                                   # the part past the right edge re-enters on the left
            gradient = QLinearGradient(tip - band, 0, tip, 0)
            gradient.setColorAt(0, clear); gradient.setColorAt(0.7, mid); gradient.setColorAt(1, full)
            for pen_width, alpha in ((6, 0.18), (3, 0.35), (1.8, 1.0)):     # discreet glow, then the line
                pen = QPen(gradient, pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap); painter.setOpacity(alpha)
                painter.setPen(pen); painter.drawLine(QPointF(tip - band, y), QPointF(tip, y))
        painter.restore()

    def _beam(self, painter, path, head, color):
        """One light running along the rounded outline (r6: smooth - short ~2 px steps that
        follow the curve of the corners, flat joints so no dots/steps appear, soft tail)."""
        length = max(1.0, path.length() * BEAM)
        steps = max(24, int(length / 2))
        points = [path.pointAtPercent((head - BEAM * i / steps) % 1.0) for i in range(steps + 1)]
        bands = 12   # the tail fades in a few continuous strokes (no per-segment joints = no dots)
        size = max(1, steps // bands)
        for pen_width, alpha in ((6, 0.14), (3.2, 0.3), (1.6, 1.0)):   # glow, halo, core
            for band in range(0, steps, size):
                chunk = points[band:min(steps, band + size) + 1]
                stroke = QPainterPath(chunk[0])
                for a, b in zip(chunk, chunk[1:]):
                    if (a - b).manhattanLength() > 12: stroke.moveTo(b)   # crossing the path's start point
                    else: stroke.lineTo(b)
                strength = max(0.0, 1 - (band + size / 2) / steps) ** 1.4
                c = QColor(color); c.setAlphaF(max(0.0, alpha * strength))
                painter.setPen(QPen(c, pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.RoundJoin))
                painter.drawPath(stroke)
            if self.width() > 0:  # rounded head only once, on top
                c = QColor(color); c.setAlphaF(alpha); painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(c)
                painter.drawEllipse(points[0], pen_width / 2, pen_width / 2); painter.setBrush(Qt.BrushStyle.NoBrush)
