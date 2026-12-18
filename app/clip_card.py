"""c035 (canvas "Correções do vídeo", option A approved 29/11): the transcription's Trecho card, without a title.

  - a strip of the whole media with the chosen interval marked in green; its two ends can be dragged;
  - the start and end times at the ends of the strip, the length in the middle;
  - one double button the full width of the card: Baixar | Adicionar à fila.

"Adicionar à fila" no longer writes a line under the buttons: a small green chip with the interval flies from the
button to "Fila" at the top of the window, which pulses when it lands.
"""
import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .theme import T
from . import motion as M   # c037: the motion rule


def dark():
    return T('window').lower() == '#111214'


def media_duration(p):
    project = getattr(p, 'project', None) or {}
    try: return float(((project.get('document') or {}).get('metadata') or {}).get('duration') or 0)
    except (TypeError, ValueError): return 0.0


class ClipStrip(QWidget):
    """The whole media as a thin strip of bars, the interval marked; drag an end to move it."""
    GRAB = 12

    def __init__(self, p):
        super().__init__(); self.p = p; self.setFixedHeight(34); self.setMouseTracking(True); self.dragging = None
        self.setToolTip(tr_('Arraste as pontas para ajustar o trecho'))
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def span(self):
        from .partial_download import seconds as parse
        try: start = parse(self.p.clip_start.text()); end = parse(self.p.clip_end.text())
        except (ValueError, TypeError): return None
        total = media_duration(self.p) or max(end, 1.0)
        return max(0.0, min(1.0, start / total)), max(0.0, min(1.0, end / total)), total

    def inner(self):
        return QRectF(self.rect()).adjusted(4, 0, -4, 0)

    def paintEvent(self, event):
        q = QPainter(self); q.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        q.setPen(QPen(QColor(255, 255, 255, 16) if dark() else QColor(T('border')), 1))
        q.setBrush(QColor('#0F1012') if dark() else QColor(T('surface'))); q.drawRoundedRect(r, 7, 7)
        box = self.inner(); mid = box.center().y(); q.setPen(Qt.PenStyle.NoPen)
        bars = QColor(255, 255, 255, 56) if dark() else QColor(T('text_ter'))
        x = box.left() + 2; n = 0
        while x < box.right() - 2:   # a steady, quiet texture (the real peaks of a whole film are not loaded here)
            h = 4 + 10 * abs(math.sin(n * 0.73) * math.sin(n * 0.19 + 1.3)); q.setBrush(bars)
            q.drawRoundedRect(QRectF(x, mid - h / 2, 2, h), 1, 1); x += 4; n += 1
        span = self.span()
        if span is None: return
        a, b, _ = span; left = box.left() + box.width() * a; right = max(left + 8, box.left() + box.width() * b)
        zone = QRectF(left, 1.5, right - left, self.height() - 3)
        fill = QColor(T('accent')); fill.setAlphaF(.16); q.setBrush(fill); q.setPen(QPen(QColor(T('accent')), 1.5)); q.drawRoundedRect(zone, 5, 5)
        q.setPen(Qt.PenStyle.NoPen); q.setBrush(QColor(T('accent')))
        for x in (zone.left() + 4, zone.right() - 7): q.drawRoundedRect(QRectF(x, 9, 3, self.height() - 18), 1.5, 1.5)

    def end_at(self, x):
        span = self.span()
        if span is None: return None
        box = self.inner(); a, b, _ = span; xa = box.left() + box.width() * a; xb = box.left() + box.width() * b
        if abs(x - xa) <= self.GRAB and abs(x - xa) <= abs(x - xb): return 'start'
        if abs(x - xb) <= self.GRAB: return 'end'
        return None

    def mousePressEvent(self, event):
        self.dragging = self.end_at(event.position().x())
        if self.dragging: event.accept(); return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        x = event.position().x()
        if self.dragging is None:
            self.setCursor(Qt.CursorShape.SizeHorCursor if self.end_at(x) else Qt.CursorShape.ArrowCursor); return
        span = self.span()
        if span is None: return
        box = self.inner(); a, b, total = span; value = max(0.0, min(1.0, (x - box.left()) / max(1.0, box.width()))) * total
        from .partial_download import timestamp as hms
        from . import transcript_clip_ui as ui
        p = self.p
        if self.dragging == 'start': p.clip_start.setText(hms(math.floor(min(value, b * total - 1))))
        else: p.clip_end.setText(hms(math.ceil(max(value, a * total + 1))))
        p.clip_exact = None; ui.refresh(p); self.update(); event.accept()

    def mouseReleaseEvent(self, event):
        if self.dragging: self.dragging = None; event.accept(); return
        super().mouseReleaseEvent(event)


def tr_(text):
    from .i18n import tr
    return tr(text)


def arrange(p):
    """Rebuilds the inside of p.clip_box for the chat's Trecho card (the old title, separator and loose row go)."""
    box = p.clip_box; layout = box.layout()
    keep = (p.clip_start, p.clip_end, p.clip_action, p.clip_enqueue, p.clip_folder, p.clip_cancel, p.clip_progress, p.clip_status, p.clip_note, p.clip_title)
    for widget in keep: widget.setParent(box)
    while layout.count():
        item = layout.takeAt(0); widget = item.widget()
        if widget is not None and widget not in keep: widget.hide(); widget.setParent(None); widget.deleteLater()
    layout.setContentsMargins(0, 2, 0, 0); layout.setSpacing(10); p.clip_title.hide()
    p.clip_strip = ClipStrip(p); layout.addWidget(p.clip_strip)
    times = QHBoxLayout(); times.setContentsMargins(0, 0, 0, 0); times.setSpacing(6)
    p.clip_length = QLabel(''); p.clip_length.setObjectName('replyMuted'); p.clip_length.setAlignment(Qt.AlignmentFlag.AlignCenter)
    p.clip_length.setProperty('i18n_verbatim', True)
    times.addWidget(p.clip_start); times.addStretch(1); times.addWidget(p.clip_length); times.addStretch(1); times.addWidget(p.clip_end)
    layout.addLayout(times)
    layout.addWidget(p.clip_note)
    pair = QFrame(); pair.setObjectName('clipPair'); row = QHBoxLayout(pair); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(0)
    for button, name in ((p.clip_action, 'clipPairLeft'), (p.clip_enqueue, 'clipPairRight')):
        button.setObjectName(name); button.setFixedHeight(32); button.setProperty('compact', False)
        from PySide6.QtWidgets import QSizePolicy
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed); button.setMinimumWidth(0); button.setMaximumWidth(16777215)
        button.style().unpolish(button); button.style().polish(button); row.addWidget(button, 1)
    p.clip_enqueue.setText(tr_('Adicionar à fila')); p.clip_enqueue.setIcon(icon_('plus'))
    p.clip_pair = pair; layout.addWidget(pair)
    extra = QHBoxLayout(); extra.setSpacing(6); extra.addStretch(1); extra.addWidget(p.clip_folder); extra.addWidget(p.clip_cancel); extra.addStretch(1)
    layout.addLayout(extra)
    layout.addWidget(p.clip_progress); layout.addWidget(p.clip_status)
    for field in (p.clip_start, p.clip_end):
        field.textChanged.connect(lambda *_: update_length(p))
        field.installEventFilter(_select_all)   # c036: a click selects the whole time - type the new one at once
        field.setReadOnly(False)
    p.clip_fly = lambda text: fly_to_queue(p.window, p.clip_enqueue, text)
    from . import transcript_clip_ui as ui
    if not getattr(ui.refresh, 'pair_aware', False):   # c036: one button alone keeps both round corners
        original = ui.refresh
        def refresh(page, *args, **kwargs):
            result = original(page, *args, **kwargs); pair_shape(page); return result
        refresh.pair_aware = True; ui.refresh = refresh
    update_length(p); pair_shape(p)


def pair_shape(p):
    if not hasattr(p, 'clip_pair'): return
    alone = p.clip_enqueue.isHidden()
    name = 'clipPairSolo' if alone else 'clipPairLeft'
    if p.clip_action.objectName() != name:
        p.clip_action.setObjectName(name); p.clip_action.style().unpolish(p.clip_action); p.clip_action.style().polish(p.clip_action)


from PySide6.QtCore import QEvent, QObject


class SelectAll(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.FocusIn: QTimer.singleShot(0, obj.selectAll)
        elif event.type() == QEvent.Type.MouseButtonRelease and not obj.hasSelectedText() and getattr(obj, '_fresh', True):
            obj._fresh = False; QTimer.singleShot(0, obj.selectAll)
        elif event.type() == QEvent.Type.FocusOut: obj._fresh = True
        return False


_select_all = SelectAll()


def icon_(name):
    try:
        from .visuals import icon
        return icon(name)
    except Exception:
        from PySide6.QtGui import QIcon
        return QIcon()


def update_length(p):
    from .partial_download import seconds as parse
    try: length = max(0, parse(p.clip_end.text()) - parse(p.clip_start.text()))
    except (ValueError, TypeError): length = None
    if length is None: p.clip_length.setText('')
    elif length < 60: p.clip_length.setText(f'{int(length)} s')
    else: p.clip_length.setText(f'{int(length // 60)} min {int(length % 60):02d} s')
    if getattr(p, 'clip_strip', None) is not None: p.clip_strip.update()


# ---------------------------------------------------------------------------------------------- flight to the queue
class FlyChip(QWidget):
    """A small green chip that flies along an arc; drawn on top of the whole window."""
    def __init__(self, host, text):
        super().__init__(host); self.text = text; self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        font = QFont(self.font()); font.setPixelSize(12); font.setWeight(QFont.Weight.DemiBold); self.font_ = font
        width = QFontMetrics(font).horizontalAdvance(text) + 22; self.base = QSize(width, 26); self.scale = 1.0; self.opacity = 1.0
        self.resize(self.base)

    def paintEvent(self, event):
        q = QPainter(self); q.setRenderHint(QPainter.RenderHint.Antialiasing); q.setOpacity(self.opacity)
        q.scale(self.scale, self.scale); r = QRectF(0, 0, self.base.width(), self.base.height())
        q.setPen(Qt.PenStyle.NoPen); q.setBrush(QColor(T('accent'))); q.drawRoundedRect(r, 13, 13)
        q.setFont(self.font_); q.setPen(QColor(T('on_accent'))); q.drawText(r, Qt.AlignmentFlag.AlignCenter, self.text)


class Pulse(QWidget):
    """A ring that grows and fades around the Fila pill when the chip lands."""
    def __init__(self, host, rect):
        super().__init__(host); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setGeometry(rect.adjusted(-14, -14, 14, 14)); self.t = 0.0
    def paintEvent(self, event):
        q = QPainter(self); q.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(T('accent')); c.setAlphaF(max(0.0, .55 * (1 - self.t))); grow = 14 * self.t
        q.setPen(QPen(c, 2)); q.setBrush(Qt.BrushStyle.NoBrush)
        r = QRectF(self.rect()).adjusted(14 - grow, 14 - grow, -14 + grow, -14 + grow); q.drawRoundedRect(r, r.height() / 2, r.height() / 2)


def fly_to_queue(window, source, text):
    """From the button to "Fila · N" at the top (an arc: up first, then across), then a pulse on the pill."""
    from .chat_widgets import animate, calm
    bar = getattr(window, 'topbar', None); target = getattr(bar, 'queue_pill', None) if bar is not None else None
    host = window.centralWidget() if hasattr(window, 'centralWidget') and window.centralWidget() is not None else window
    if target is None or source is None or calm() or not source.isVisible() or not target.isVisible(): return
    start = source.mapTo(host, QPointF(source.width() / 2, source.height() / 2).toPoint())
    end = target.mapTo(host, QPointF(target.width() / 2, target.height() / 2).toPoint())
    chip = FlyChip(host, text); chip.show(); chip.raise_()
    sx, sy, ex, ey = start.x(), start.y(), end.x(), end.y()
    def step(t):
        x = sx + (ex - sx) * (1 - (1 - t) ** 2)            # across: fast, then easing
        lift = -60 * math.sin(math.pi * min(1.0, t * 1.1))  # up first: a small arc
        y = sy + (ey - sy) * (t ** 1.6) + lift * (1 - t)
        chip.scale = 1.0 - .6 * t; chip.opacity = 1.0 if t < .75 else max(0.0, 1 - (t - .75) / .25)
        chip.move(int(x - chip.base.width() * chip.scale / 2), int(y - chip.base.height() * chip.scale / 2)); chip.update()
    def landed():
        chip.hide(); chip.deleteLater()
        ring = Pulse(host, target.geometry().translated(target.parentWidget().mapTo(host, QPointF(0, 0).toPoint())))
        ring.show(); ring.raise_()
        def grow(t): ring.t = t; ring.update()
        animate(ring, M.EMPHASIS, grow, M.smooth(), done=lambda: (ring.hide(), ring.deleteLater()))
    from PySide6.QtCore import QEasingCurve
    step(0.0); animate(chip, M.SLOW, step, M.smooth(), done=landed)
