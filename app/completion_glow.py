"""v1.0.3 (option A, 10/11): ONE visual element for every task state - a thin line along the
bottom edge of the card (queue rows, transcription panel; the Companion popup mirrors it):
  analysing / preparing / cutting / no percentage -> a short green light glides along the line
  downloading (real percentage)                    -> the line fills with the real value
  completed                                        -> the full line flashes once and fades (CompletionGlow)
  failed                                           -> the line turns red and stays (static)
One colour for activity (the brand green), red only for failures; no orange, no outlines.

(History: until v1.0.3 a luminous outline crossed the row and an orange strip ran while processing.)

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

from .motion import EMPHASIS as _EMPHASIS, FAST as _FAST
DURATION_MS = _EMPHASIS     # completion flash (c037: the motion rule)
STATIC_MS = 900


def _smooth():   # c037: motion.smooth (imported late: motion -> chat_widgets -> completion_glow)
    from .motion import smooth
    return smooth()
LINE = 3              # height of the task line (px)
TRACK_ALPHA = 0.18    # neutral track under the line
RADIUS = 8
BAND = 0.32          # band width, as a fraction of the row width
SAMPLES = 32
INNER_FILL = 0.16     # inner glow following the band (over thumbnail and text)
INNER_EDGE = 0.22
STATIC_TINT = 0.09    # light red tint kept on a failed row
_reduce_motion = None
_user_reduce = False   # v1.0.6: Configurações › Geral › Reduzir animações


def set_user_reduce(value):
    global _user_reduce
    _user_reduce = bool(value)


def reduce_motion():
    """System preference, read once. macOS: Accessibility > Display > Reduce motion;
    Windows: 'Show animations in Windows' turned off. HORIZON_REDUCE_MOTION=1/0 overrides."""
    global _reduce_motion
    forced = os.environ.get('HORIZON_REDUCE_MOTION')
    if forced in ('0', '1'):
        return forced == '1'
    if _user_reduce:
        return True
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
            self.animation.setEasingCurve(_smooth())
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
        path = QPainterPath(); path.addRoundedRect(QRectF(0.5, 0.5, width - 1, height - 1), RADIUS, RADIUS)
        painter.setClipPath(path)
        line = QRectF(0, height - LINE, width, LINE)
        if self.persistent:                                   # failure: the red line grows in, then stays
            reach = 1.0 if (self.resting or self.still) else min(1.0, self._progress / 0.5)
            painter.fillRect(QRectF(0, height - LINE, width * reach, LINE), color)
        elif self.still:                                       # reduced motion: the full line, briefly
            painter.fillRect(line, color)
        else:                                                  # completion: full line flashes, then fades
            p = self._progress
            level = 1.0 - max(0.0, min(1.0, (p - 0.4) / 0.6))
            c = QColor(color); c.setAlphaF(level); painter.fillRect(line, c)
            flash = max(0.0, 1.0 - p / 0.6)
            if flash > 0:
                halo = QLinearGradient(0, height - 10, 0, height)
                h0 = QColor(color); h0.setAlphaF(0.0); h1 = QColor(color); h1.setAlphaF(0.22 * flash)
                halo.setColorAt(0, h0); halo.setColorAt(1, h1); painter.fillRect(QRectF(0, height - 10, width, 10 - LINE), halo)
        painter.end()


# ---------------------------------------------------------------------------
# r6 (revisão geral): the shared visual system for downloads and transcription.
#   progress   - translucent green fill inside the card, left to right, from a REAL fraction
#   processing - two yellow beams half a perimeter apart, orbiting the rounded outline
#   (complete / failed use CompletionGlow above; None clears everything, no timer left)
# ---------------------------------------------------------------------------
from PySide6.QtCore import QVariantAnimation

ORBIT_MS = 1400          # one pass of the gliding light (v1.0.3)
BEAM = 0.11              # beam length, as a fraction of the perimeter
FILL_ALPHA = 0.16


ORANGE = {'dark': '#FF9F43', 'light': '#C25E00'}
STRIP = 0.28             # gliding light length, as a fraction of the line


def beam_color(tone='accent'):
    """v1.0.3: the working light is the brand green in every state (orange retired)."""
    return glow_color()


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
        self.kind = None; self.fraction = None; self.shown_fraction = 0.0; self.phase = 0.0; self.base = None
        self.still = reduce_motion()
        self.orbit = QVariantAnimation(self); self.orbit.setStartValue(0.0); self.orbit.setEndValue(1.0)
        self.orbit.setDuration(ORBIT_MS); self.orbit.setLoopCount(-1)
        self.orbit.valueChanged.connect(self._turn)
        self.ease = QVariantAnimation(self); self.ease.setDuration(_FAST); self.ease.setEasingCurve(_smooth())   # c037
        self.ease.valueChanged.connect(self._ease)
        parent.installEventFilter(self)  # r6: re-fit when the card/viewport is resized or shown
        self.hide()

    def eventFilter(self, watched, event):
        if self.kind is not None and event.type() in (event.Type.Resize, event.Type.Show, event.Type.LayoutRequest):
            self.sync()
        return False

    # -- state -------------------------------------------------------------
    def set_state(self, kind, fraction=None):
        """kind: 'progress' (needs a real fraction 0..1), 'processing' or None.
        'processing' may carry the real fraction already reached (kept filled under the light)."""
        if kind == 'progress' and fraction is None:
            kind = 'processing'  # v1.0.3: no percentage = the gliding light (never an invented value)
        if kind == 'progress':
            fraction = max(0.0, min(1.0, float(fraction)))
            if self.kind != 'progress': self.shown_fraction = fraction
            elif fraction != self.fraction and not self.still:
                self.ease.stop(); self.ease.setStartValue(self.shown_fraction); self.ease.setEndValue(fraction); self.ease.start()
            else: self.shown_fraction = fraction
        self.kind = kind; self.fraction = fraction if kind == 'progress' else None
        self.base = None if kind != 'processing' or fraction is None else max(0.0, min(1.0, float(fraction)))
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
        path = QPainterPath(); path.addRoundedRect(QRectF(0.5, 0.5, width - 1, height - 1), self.radius, self.radius)
        painter.setClipPath(path)
        green = glow_color(); y = height - LINE
        from .theme import T
        track = QColor(T('text_ter')); track.setAlphaF(TRACK_ALPHA)
        painter.fillRect(QRectF(0, y, width, LINE), track)
        if self.kind == 'progress':
            painter.fillRect(QRectF(0, y, width * self.shown_fraction, LINE), green)
        else:
            if self.base: painter.fillRect(QRectF(0, y, width * self.base, LINE), green)
            self._glide(painter, width, y, green)
        painter.end()

    def _glide(self, painter, width, y, color):
        """v1.0.3: a short green light gliding left to right along the line (enters from the left,
        leaves on the right, constant speed). Reduced motion: a quiet static line instead."""
        if self.still:
            c = QColor(color); c.setAlphaF(0.45); painter.fillRect(QRectF(0, y, width, LINE), c); return
        band = width * STRIP
        x = self.phase * (width + band) - band
        clear = QColor(color); clear.setAlphaF(0)
        gradient = QLinearGradient(x, 0, x + band, 0)
        gradient.setColorAt(0, clear); gradient.setColorAt(0.5, color); gradient.setColorAt(1, clear)
        painter.fillRect(QRectF(x, y, band, LINE), gradient)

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
