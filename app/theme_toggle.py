"""r6: light/dark mode changed live by clicking the Horizonte logo.

The old screen is captured, the whole interface is re-themed, and the captured image is
drawn over the window with a growing circular hole centred on the logo, so the new mode
spreads out of the logo like a ball. The logo turns once. About 0.7 s; nothing keeps
running afterwards. With "reduce motion" the change is immediate.

Previously the choice in Settings was only read at start-up, and closing the window kept
the app running in the background (tray), so reopening showed the same dark instance:
that is why choosing "Clara" seemed to do nothing.
"""
import math
from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QApplication, QComboBox, QWidget

from .motion import SLOW as _SLOW
DURATION_MS = _SLOW   # c037: the motion rule


def _swap():
    from .motion import swap
    return swap()


def retheme(window, mode):
    """Apply `mode` ('light'/'dark') to the running interface."""
    from . import theme, visuals
    theme.set_mode(mode)
    app = QApplication.instance()
    if app is not None:
        app.setStyleSheet(theme.STYLE)
    theme.restyle_tracked()
    visuals.MINT = theme.C('#62e9ad')
    try:
        from . import transcription_review
        transcription_review.COLORS = tuple(theme.C(x) for x in ('#E98ACF', '#E6B65E', '#70D2B4', '#B9A1E8', '#F49B80'))
    except ImportError:
        pass
    widgets = [window] + window.findChildren(QWidget)
    for widget in widgets:
        if isinstance(widget, QAbstractButton):
            fresh = visuals.retheme_icon(widget.icon())
            if fresh is not None: widget.setIcon(fresh)
        elif isinstance(widget, QComboBox):
            for index in range(widget.count()):
                fresh = visuals.retheme_icon(widget.itemIcon(index))
                if fresh is not None: widget.setItemIcon(index, fresh)
    # Views that bake colours when they build rows/blocks are rebuilt.
    queue = getattr(window, 'download_queue', None)
    if queue is not None and hasattr(queue, 'refresh'):
        queue._row_cache = {}; queue.refresh()
    for name in ('chat_download', 'history_page'):   # v1.0.6: pages that paint with the theme colours
        target = getattr(window, name, None)
        if target is not None and hasattr(target, 'retheme'): target.retheme()
    page = {0: 'download', 1: 'history', 2: 'settings', 3: 'about', 4: 'transcribe'}.get(window.pages.currentIndex()) if hasattr(window, 'pages') else None
    if page and hasattr(window, '_navigate'):
        window._navigate(page)
    transcription = getattr(window, 'transcription_page', None)
    if transcription is not None and getattr(transcription, 'project', None) and hasattr(transcription, 'render_review'):
        try: transcription.render_review()   # timecode/speaker colours are baked into the text format
        except Exception: pass
    for widget in widgets:
        QWidget.update(widget)   # item views overload update(index); PySide6 6.9 rejects the bare call


class Reveal(QWidget):
    """Old screen image with a growing transparent circle: the new mode shows through it."""
    def __init__(self, window, old, center):
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.old = old; self.center = QPointF(center); self._radius = 0.0
        corners = (QPointF(0, 0), QPointF(window.width(), 0), QPointF(0, window.height()), QPointF(window.width(), window.height()))
        self.limit = max(math.hypot(c.x() - center.x(), c.y() - center.y()) for c in corners) + 4
        self.setGeometry(window.rect()); self.show(); self.raise_()
        self.animation = QVariantAnimation(self); self.animation.setStartValue(0.0); self.animation.setEndValue(self.limit)
        self.animation.setDuration(DURATION_MS); self.animation.setEasingCurve(_swap())
        self.animation.valueChanged.connect(self.set_radius); self.animation.finished.connect(self.done)
        self.animation.start()

    def set_radius(self, value):
        self._radius = float(value); self.update()

    def done(self):
        self.hide(); self.deleteLater()

    def paintEvent(self, event):
        painter = QPainter(self); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        hole = QPainterPath(); hole.addEllipse(self.center, self._radius, self._radius)
        area = QPainterPath(); area.addRect(QRectF(self.rect()))
        painter.setClipPath(area.subtracted(hole))
        painter.drawPixmap(0, 0, self.old)
        painter.setClipping(False)
        if self._radius > 1:  # thin soft edge of the "ball"
            from .theme import T
            edge = QColor(T('accent')); edge.setAlphaF(0.35 * (1 - self._radius / self.limit))
            painter.setPen(QPen(edge, 2)); painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(self.center, self._radius, self._radius)
        painter.end()


class Spin:
    """Turns a BrandMark once (its paintEvent reads `angle`)."""
    def __init__(self, mark):
        self.mark = mark
        self.animation = QVariantAnimation(mark); self.animation.setStartValue(0.0); self.animation.setEndValue(360.0)
        self.animation.setDuration(DURATION_MS); self.animation.setEasingCurve(_swap())
        self.animation.valueChanged.connect(lambda value: (setattr(mark, 'angle', float(value)), mark.update()))
        self.animation.finished.connect(lambda: (setattr(mark, 'angle', 0.0), mark.update()))
        self.animation.start()


def toggle(window, mode=None, animate=True):
    """Switch to `mode` (default: the other one) from the logo, save it and animate."""
    from . import theme
    from .completion_glow import reduce_motion
    target = mode or ('light' if theme.mode() == 'dark' else 'dark')
    if getattr(window, '_theme_reveal', None) is not None:
        try:
            if window._theme_reveal.isVisible(): return target  # one change at a time
        except RuntimeError:
            pass
    # v1.0.6: the logo of the top bar (the sidebar one is hidden)
    mark = getattr(getattr(window, 'topbar', None), 'brand_mark', None) or getattr(window, 'brand_mark', None)
    moving = animate and not reduce_motion() and window.isVisible()
    old = window.grab() if moving else None
    retheme(window, target)
    if moving:
        center = mark.mapTo(window, mark.rect().center()) if mark is not None else window.rect().topLeft()
        window._theme_reveal = Reveal(window, old, QPointF(center))
        if mark is not None: window._theme_spin = Spin(mark)
    return target
