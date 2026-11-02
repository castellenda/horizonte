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
from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, Qt, QTimer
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
