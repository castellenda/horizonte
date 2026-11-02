"""Luminous outline that crosses a queue row once when its download really completes.

A transparent, mouse-transparent overlay is laid over the row inside the table's
viewport, so the row's widgets, sizes and layout are untouched. One QPropertyAnimation
(about 1.2 s) moves a short mint band along the rounded outline from left to right and
fades it at the end; then the overlay deletes itself - nothing keeps running.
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


def glow_color():
    from .theme import T, mode
    return QColor(T('accent_hover') if mode() == 'dark' else T('accent'))


class CompletionGlow(QWidget):
    """Overlay for one row. `locate()` returns the row rectangle in viewport coordinates
    (or None when the row is gone, filtered out or the table is hidden)."""

    def __init__(self, viewport, locate, still=None):
        super().__init__(viewport)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.locate = locate
        self.still = reduce_motion() if still is None else still
        self._progress = 0.0
        self.animation = None
        if self.still:
            self._progress = 0.5
            QTimer.singleShot(STATIC_MS, self.finish)
        else:
            self.animation = QPropertyAnimation(self, b'progress', self)
            self.animation.setDuration(DURATION_MS); self.animation.setStartValue(0.0); self.animation.setEndValue(1.0)
            self.animation.setEasingCurve(QEasingCurve.Type.InOutSine)
            self.animation.finished.connect(self.finish)
        if not self.follow():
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

    def get_progress(self): return self._progress

    def set_progress(self, value):
        self._progress = value
        if not self.follow():  # row removed / filtered / window closing: stop at once
            self.finish(); return
        self.update()

    progress = Property(float, get_progress, set_progress)

    def finish(self):
        if self.animation:
            self.animation.stop()
        self.hide(); self.deleteLater()

    def paintEvent(self, event):
        width, height = self.width(), self.height()
        if width < 4 or height < 4:
            return
        color = glow_color()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath(); path.addRoundedRect(QRectF(1.5, 1.5, width - 3, height - 3), RADIUS, RADIUS)
        if self.still:
            static = QColor(color); static.setAlphaF(0.55)
            painter.setPen(QPen(static, 1.5)); painter.drawPath(path); painter.end(); return
        p = self._progress
        fade = 1.0 if p < 0.72 else max(0.0, (1.0 - p) / 0.28)       # vanishes on reaching the right end
        appear = min(1.0, p / 0.12)                                  # emerges at the left end
        strength = fade * appear
        center = -BAND + p * (1 + 2 * BAND)                          # band travels across the whole row
        gradient = QLinearGradient(0, 0, width, 0)
        for step in range(SAMPLES + 1):                              # soft tail behind, short fade ahead
            x = step / SAMPLES; d = x - center
            alpha = max(0.0, 1 - (-d / BAND if d < 0 else d / (BAND / 2)))
            c = QColor(color); c.setAlphaF(alpha * alpha * strength); gradient.setColorAt(x, c)
        for pen_width, alpha in ((6, 0.18), (3.5, 0.32), (1.5, 1.0)):   # soft glow, then the crisp line
            pen = QPen(gradient, pen_width); painter.setOpacity(alpha)
            painter.setPen(pen); painter.drawPath(path)
        painter.end()
