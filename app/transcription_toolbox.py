"""v1.0.6.1: the transcription review as a toolbox (canvas "Transcrever — caixa de ferramentas").

The review lives in a recessed tray. Each tool is a card (Player, Busca e exibição, Texto, Fala selecionada,
Trecho do vídeo, Detalhes da operação, Locutores) placed in columns:
  - drag a card by its title to another fixed place (same column, the other column, or - in the wide
    view - a third column); a green line shows where it goes;
  - while dragged the card lifts towards the reader and leans with the movement (faster = more), and
    settles back flat when it is dropped;
  - the column divider changes the width of the side column; the divider under a card changes its height;
  - Personalizar adds or removes tools (Texto always stays); Restaurar layout returns to the default;
  - the arrangement (and the wide/normal width) is saved and used by the next transcription.
Everything is painted with QPainter (no QGraphicsEffect: Qt 6.9 crashes with them on macOS)."""
import json
import math
import time

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QCursor, QPainter, QPainterPath, QPen, QPolygonF, QTransform
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

from .chat_widgets import calm, picture
from .i18n import tr
from .theme import T
from . import motion as M   # c037: the motion rule

STORE_KEY = 'transcription_toolbox_v2'   # c036: new default (Locutor and Fala apart) - the old arrangement is not reused
ORDER = ('player', 'search', 'text', 'video', 'locutores', 'fala', 'trecho', 'detalhes')
TITLES = {'player': 'Player', 'search': 'Busca', 'text': 'Texto', 'fala': 'Fala selecionada', 'video': 'Vídeo',
          'trecho': 'Trecho do vídeo', 'detalhes': 'Detalhes da operação', 'locutores': 'Locutor'}
LABELS = {'player': 'Player', 'search': 'Busca', 'text': 'Texto', 'fala': 'Fala selecionada', 'video': 'Vídeo do arquivo',
          'trecho': 'Trecho do vídeo', 'detalhes': 'Detalhes da operação', 'locutores': 'Locutor'}
# c036 (canvas "Transcrição v2"): Locutor (who speaks + the names) and Fala (the text) are two cards
DEFAULT = {'cols': [['locutores', 'fala', 'trecho'], ['player', 'search', 'text']], 'widths': {}, 'heights': {}}
AUTO = {'video'}   # c036: the video card comes by itself with a local video file (not in Personalizar)
# c022: Detalhes da operação is switched off in the box (it will live elsewhere); its card and code stay.
OFF = {'detalhes'}
MENU = tuple(i for i in ORDER if i not in OFF and i not in AUTO and i != 'text')   # Personalizar lists only the tools you can switch
SIDE_W, MIN_SIDE, MAX_SIDE, MIN_TEXT = 330, 220, 520, 360
MIN_H, MAX_H = 44, 560   # c027: a tool opens at its content's height (the Player was stretched to 90)
LOOK_KEY = 'transcription_toolbox_look'
# Two looks (canvas "Cartões | Painéis"). cards: separate cards with a soft shadow, ~8 px between cards and
# ~14 px between columns; panels: one block, tools split by 1 px lines, no shadow.
# mx/mt/mb: room around a card's body for its shadow; vgap/gap: extra space between cards / columns.
LOOKS = {'cards': dict(mx=6, mt=1, mb=6, vgap=1, gap=2, inset=4, radius=14),
         'panels': dict(mx=0, mt=0, mb=0, vgap=1, gap=1, inset=8, radius=0)}
HEADER_H = 34
QUIET_CORNER = True   # c035: no ⋮⋮ button (hold the card anywhere to move it); a small × inside the top-right corner


def fit_heights(heights, budget, floors=None):
    """Cap the tallest cards so the column fits (water level), never below MIN_H - and (c046, user 03/12) never
    below each card's own minimum (`floors`): a tool is not squeezed into a scroll bar; the window stops shrinking
    first (Toolbox.need)."""
    floors = floors or {}
    floor = lambda k: max(MIN_H, floors.get(k, MIN_H))
    low, high = MIN_H, max(heights.values())
    for _ in range(30):
        mid = (low + high) / 2
        if sum(max(floor(k), min(h, mid)) for k, h in heights.items()) > budget: high = mid
        else: low = mid
    return {k: max(floor(k), int(min(h, low))) for k, h in heights.items()}


def default_layout():
    return json.loads(json.dumps(DEFAULT))


def clean(layout):
    """A saved arrangement, checked: known tools only, each once, Texto always present."""
    try:
        cols = [[str(x) for x in c if str(x) in ORDER and str(x) not in OFF] for c in layout.get('cols', [])][:3]
        seen = set(); out = []
        for c in cols:
            c2 = [x for x in c if not (x in seen or seen.add(x))]
            if c2: out.append(c2)
        if not any('text' in c for c in out): out.append(['text'])
        widths = {str(k): int(v) for k, v in (layout.get('widths') or {}).items() if str(k) in ORDER}
        heights = {str(k): int(v) for k, v in (layout.get('heights') or {}).items() if str(k) in ORDER}
        return {'cols': out, 'widths': widths, 'heights': heights}
    except Exception:
        return default_layout()


def _dark():
    return QColor(T('window')).lightnessF() < 0.5


class _Dimmer(QWidget):
    def __init__(self, parent):
        super().__init__(parent); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.hide()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = self.parentWidget().box.geo; path = QPainterPath(); path.addRoundedRect(QRectF(self.rect()).adjusted(g['mx'], g['mt'], -g['mx'], -g['mb']), g['radius'], g['radius'])
        p.fillPath(path, QColor(0, 0, 0, 70 if _dark() else 30))


TRAY = False   # c029: the dark tray behind the cards is off (kept, not removed)


class Card(QWidget):
    """One tool: a title bar you can drag (⋮⋮ · TÍTULO · ×) over the tool's own widgets."""
    def __init__(self, ident, content, box):
        super().__init__(); self.ident = ident; self.box = box; self.lifted = False
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.outer = outer = QVBoxLayout(self); outer.setSpacing(0); self.apply_look()
        self.inner = QWidget(); outer.addWidget(self.inner)
        lay = QVBoxLayout(self.inner); lay.setContentsMargins(1, 1, 1, 1); lay.setSpacing(0)
        self.head = QWidget(); self.head.setFixedHeight(HEADER_H); self.head.setCursor(Qt.CursorShape.OpenHandCursor)
        hb = QHBoxLayout(self.head); hb.setContentsMargins(10, 0, 6, 0); hb.setSpacing(8)
        grip = QLabel('⋮⋮'); grip.setObjectName('toolGrip'); hb.addWidget(grip)
        self.title = QLabel(tr(TITLES[ident]).upper()); self.title.setObjectName('capsLabel'); self.title.setProperty('i18n_verbatim', True)
        hb.addWidget(self.title); hb.addStretch(1)
        self.close = QPushButton('×'); self.close.setObjectName('toolClose'); self.close.setFixedSize(24, 24)
        self.close.setCursor(Qt.CursorShape.PointingHandCursor); self.close.setToolTip(tr('Tirar da caixa')); self.close.setAccessibleName(tr('Tirar da caixa'))
        self.close.clicked.connect(lambda: box.remove(ident)); hb.addWidget(self.close)
        self.close.setVisible(ident != 'text')
        lay.addWidget(self.head); self.head.hide()   # c025 (approved option C): no title bar - only the content
        line = QFrame(); line.setObjectName('toolLine'); line.setFixedHeight(1); lay.addWidget(line); line.hide()
        # move (⋮⋮) and remove (×) live in a small corner pill that shows while the mouse is over the card
        self.corner = QFrame(box); self.corner.installEventFilter(self); self.corner.setObjectName('toolCorner'); cl = QHBoxLayout(self.corner); cl.setContentsMargins(2, 2, 2, 2); cl.setSpacing(0)
        self.handle = QLabel('⋮⋮'); self.handle.setObjectName('toolGrip'); self.handle.setFixedSize(24, 22); self.handle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.handle.setCursor(Qt.CursorShape.OpenHandCursor); self.handle.setToolTip(tr('Arraste para mudar de lugar')); cl.addWidget(self.handle)
        self.close.setParent(None); self.close.setFixedSize(24, 22); cl.addWidget(self.close)
        if QUIET_CORNER:
            self.handle.hide(); self.corner.setObjectName('toolCornerQuiet'); cl.setContentsMargins(0, 0, 0, 0); self.close.setFixedSize(20, 20)
        self.corner.adjustSize(); self.corner.hide()
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setObjectName('toolScroll')
        view = QWidget(); view.setAutoFillBackground(False); self.scroll.setViewport(view)   # c037: our own viewport (PySide sometimes handed back a stale wrapper - QSpacerItem - for viewport())
        body = QWidget(); body.setObjectName('toolBody'); bl = QVBoxLayout(body); bl.setSpacing(8)
        bl.setContentsMargins(12, 10, 28 if QUIET_CORNER and ident != 'text' else 12, 10)   # c035: room for the small ×
        if QUIET_CORNER: body.setCursor(Qt.CursorShape.OpenHandCursor)
        self.content = content; bl.addWidget(content, 1 if ident == 'text' else 0)
        if ident != 'text': bl.addStretch(1)
        self.scroll.setWidget(body); lay.addWidget(self.scroll, 1)
        self.body_widget = body; self.known_min = None; body.installEventFilter(self); self.scroll.installEventFilter(self)   # c046: content that grows (a speech picked) gets room
        if ident == 'text':   # the text scrolls by itself (the transcript editor)
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.dimmer = _Dimmer(self)
        self.setMouseTracking(True)

    def enterEvent(self, event):
        if not self.lifted and not (QUIET_CORNER and self.ident == 'text'): self.place_corner(); self.corner.show(); self.corner.raise_()
        super().enterEvent(event)

    def leaveEvent(self, event):
        QTimer.singleShot(120, self.maybe_hide_corner); super().leaveEvent(event)

    def maybe_hide_corner(self):
        if not (self.underMouse() or self.corner.underMouse()): self.corner.hide()

    def place_corner(self):
        """c027: the ⋮⋮ × pill sits on the card's top border (half above it), so it never covers the tool's own buttons."""
        g = self.box.geo; self.corner.adjustSize()
        if not self.box.isAncestorOf(self): return
        top_right = self.mapTo(self.box, QPoint(self.width(), 0))
        if QUIET_CORNER:   # inside the card, in its top-right corner
            self.corner.move(top_right.x() - g['mx'] - self.corner.width() - 4, top_right.y() + g['mt'] + 5); return
        self.corner.move(top_right.x() - g['mx'] - self.corner.width() - 12, top_right.y() + g['mt'] - self.corner.height() // 2)

    def eventFilter(self, obj, event):
        if obj is self.corner and event.type() == QEvent.Type.Leave: QTimer.singleShot(120, self.maybe_hide_corner)
        elif event.type() == QEvent.Type.LayoutRequest and self.ident != 'text' and obj in (getattr(self, 'body_widget', None), getattr(self, 'scroll', None)):
            # c046 (user, 03/12): the correction card got its editor and buttons after it was laid out empty and
            # showed a scroll bar - when what a tool needs changes, the box makes room for it again
            QTimer.singleShot(0, self.check_room)
        return False

    def check_room(self):
        need = self.min_height()
        if need == self.known_min: return
        self.known_min = need
        if not self.isHidden() and self.height() < need: self.box.relayout()

    def apply_look(self):
        g = self.box.geo; self.outer.setContentsMargins(g['mx'], g['mt'], g['mx'], g['mb']); self.update()

    def min_height(self, width=None):
        """The shortest the tool can be without cutting it (the text needs its editor and its buttons). c046: with
        wrapped text the body's height depends on its width - the scroll area asks heightForWidth, so do we (the
        correction card still scrolled by a few lines)."""
        g = self.box.geo; body = self.scroll.widget()
        need = body.minimumSizeHint().height()
        card_w = width if width else self.width()
        inner = card_w - 2 * g['mx'] - 2
        lay = body.layout()
        if inner > 40 and (lay.hasHeightForWidth() if lay is not None else body.sizePolicy().hasHeightForWidth()):
            need = max(need, body.heightForWidth(inner))
        return g['mt'] + g['mb'] + 2 + need

    def min_width(self):
        """The narrowest this tool can be without cutting its controls."""
        return self.content.minimumSizeHint().width() + 24 + 2 * self.box.geo['mx'] + 2

    def wheelEvent(self, event):
        # the end of a tool's own scrolling never passes the wheel on to the conversation behind the box
        event.accept()

    def natural_height(self):
        hint = self.scroll.widget().sizeHint().height()
        g = self.box.geo; return g['mt'] + g['mb'] + 2 + hint

    def resizeEvent(self, event):
        self.dimmer.setGeometry(self.rect()); self.place_corner(); super().resizeEvent(event)

    def set_lifted(self, lifted):
        self.lifted = lifted; self.inner.setVisible(not lifted); self.corner.hide(); self.update()

    def set_dim(self, dim):
        self.dimmer.setVisible(dim)
        if dim: self.dimmer.raise_()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = self.box.geo; body = QRectF(self.rect()).adjusted(g['mx'], g['mt'], -g['mx'], -g['mb'])
        if self.lifted:   # the empty place the card left
            if g['radius'] == 0: p.fillRect(body, QColor(T('window')).darker(130 if _dark() else 104)); return
            pen = QPen(QColor(T('border'))); pen.setStyle(Qt.PenStyle.DashLine); pen.setWidthF(1.2); p.setPen(pen)
            p.setBrush(QColor(0, 0, 0, 40 if _dark() else 12)); p.drawRoundedRect(body.adjusted(.5, .5, -.5, -.5), 14, 14)
            return
        if g['radius'] == 0: p.fillRect(body, QColor(T('surface'))); return   # panels: flat, the 1 px lines come from the block
        paint_card(p, body, 0.0, radius=min(12.0, g['radius']))


def paint_card(p, body, lift, radius=12.0):
    """A card with a soft shadow under it (lift 0..1 makes it deeper, as if raised towards the reader)."""
    dark = _dark()
    from . import theme
    if dark and theme.REFERO:   # c034 (canvas "Refero"): a flat panel one step above the window, no shadow at rest
        if lift > 0:   # only while it is carried
            for i in range(5):
                grow = 0.8 + i * 1.1; alpha = 22 * lift * (1 - i / 5.0)
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, int(alpha)))
                p.drawRoundedRect(body.adjusted(-grow, -grow + 2, grow, grow + 1.5), 12 + grow, 12 + grow)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#18191C')); p.drawRoundedRect(body.adjusted(.5, .5, -.5, -.5), radius, radius)
        return
    for i in range(5):   # the shadow, kept inside the card's small margin: rounded rects growing and fading
        grow = 0.8 + i * 1.1; alpha = (22 if dark else 9) * (1 - i / 5.0)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, int(alpha)))
        p.drawRoundedRect(body.adjusted(-grow, -grow + 2, grow, grow + 1.5), 14 + grow, 14 + grow)
    if dark:   # c028 (option A): the card's top is a little lit, a fine light border, the same soft shadow
        fill = QLinearGradient(0, body.top(), 0, body.bottom()); fill.setColorAt(0, QColor('#1B1C20')); fill.setColorAt(1, QColor('#16171A'))
        p.setBrush(fill); p.setPen(QPen(QColor(255, 255, 255, 20), 1))
    else:
        p.setBrush(QColor(T('surface'))); p.setPen(QPen(QColor(T('border')), 1))
    p.drawRoundedRect(body.adjusted(.5, .5, -.5, -.5), 14, 14)
    p.setPen(QPen(QColor(255, 255, 255, 20 if dark else 90), 1))   # the light on the top edge
    p.drawLine(QPointF(body.left() + 14, body.top() + 1.5), QPointF(body.right() - 14, body.top() + 1.5))


class Divider(QWidget):
    """The handle between columns (vertical) or under a card (horizontal). It stays the same widget while it is
    dragged (the layout only moves it), so the drag never loses the mouse; the pill only shows on hover."""
    def __init__(self, parent, vertical):
        super().__init__(parent); self.vertical = vertical; self.hot = False; self.origin = None; self.start = 0
        self.begin = lambda: 0; self.drag = lambda start, delta: None; self.done = lambda: None
        self.setCursor(Qt.CursorShape.SplitHCursor if vertical else Qt.CursorShape.SplitVCursor)
        self.setToolTip(tr('Arraste para mudar a largura') if vertical else tr('Arraste para mudar a altura'))
    def enterEvent(self, e): self.hot = True; self.update()
    def leaveEvent(self, e): self.hot = False; self.update()
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.origin = e.globalPosition().toPoint(); self.start = self.begin(); self.update(); e.accept()
    def mouseMoveEvent(self, e):
        if self.origin is not None:
            d = e.globalPosition().toPoint() - self.origin; self.drag(self.start, d.x() if self.vertical else d.y()); e.accept()
    def mouseReleaseEvent(self, e):
        if self.origin is not None: self.origin = None; self.update(); self.done()
    def paintEvent(self, e):
        if not (self.hot or self.origin is not None): return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T('accent'))); r = self.rect()
        if self.vertical: p.drawRoundedRect(QRectF(r.center().x() - 1.5, r.center().y() - 22, 3, 44), 1.5, 1.5)
        else: p.drawRoundedRect(QRectF(r.center().x() - 18, r.center().y() - 1.5, 36, 3), 1.5, 1.5)


class DragLayer(QWidget):
    """Over the whole window while a card is moved: the lifted card (tilted picture) and the green line."""
    def __init__(self, parent):
        super().__init__(parent); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.pixmap = None; self.pos = QPointF(); self.size = QRectF(); self.rx = self.ry = 0.0; self.lift = 0.0
        self.line = None; self.zone = None; self.geo = LOOKS['cards']; self.painted = QRect(); self.background = None
        self.next_pixmap = None; self.mix = 0.0
        self.setGeometry(parent.rect()); self.raise_(); self.show()

    def transform(self):
        w, h = self.size.width(), self.size.height()
        t = QTransform(); t.translate(self.pos.x() + w / 2, self.pos.y() + h * 0.3)
        t.rotate(self.ry, Qt.Axis.YAxis); t.rotate(self.rx, Qt.Axis.XAxis); t.rotate(self.ry * 0.12)
        s = 1 + 0.045 * self.lift; t.scale(s, s); t.translate(-w / 2, -h * 0.3)
        return t

    def refresh(self, extra=None):
        """Repaint only where the card was and is now (a whole-window repaint every frame made the drag stutter)."""
        area = QRect()
        if self.pixmap is not None:
            w, h = self.size.width(), self.size.height()
            if self.next_pixmap is not None:
                ratio = self.next_pixmap.devicePixelRatio() or 1.0
                w, h = max(w, self.next_pixmap.width() / ratio), max(h, self.next_pixmap.height() / ratio)
            area = self.transform().mapRect(QRectF(0, 0, w, h)).toAlignedRect().adjusted(-36, -30, 36, 60)
        dirty = area.united(self.painted)
        if extra is not None: dirty = dirty.united(extra)
        self.painted = area
        if not dirty.isEmpty(): self.update(dirty)

    def shadow(self, body):
        """The raised card's shadow (as it looks fully lifted), made once per card size."""
        key = (round(body.width()), round(body.height()), self.geo.get('radius'))
        if getattr(self, '_shadow_key', None) == key: return self._shadow, self._shadow_pad
        from PySide6.QtGui import QPixmap
        pad = 40; g = self.geo; dpr = 1.0   # soft by nature: one pixel per point is plenty
        pm = QPixmap(int(body.width() + 2 * pad), int(body.height() + 2 * pad + 24)); pm.setDevicePixelRatio(dpr); pm.fill(Qt.GlobalColor.transparent)
        q = QPainter(pm); q.setRenderHint(QPainter.RenderHint.Antialiasing); q.setPen(Qt.PenStyle.NoPen)
        base = QRectF(pad, pad, body.width(), body.height())
        for i in range(8):
            grow = 2 + i * 3.5; alpha = 20 * (1 - i / 8.0)
            q.setBrush(QColor(0, 0, 0, int(alpha)))
            q.drawRoundedRect(base.adjusted(-grow, -grow + 18, grow, grow + 22), max(g['radius'], 8) + grow, max(g['radius'], 8) + grow)
        q.end(); self._shadow, self._shadow_pad, self._shadow_key = pm, pad, key
        return pm, pad

    def carried(self):
        """c045 (120 Hz): a large card is carried as a lighter picture (one pixel per point) - turning a full Retina
        picture in 3D every frame held the drag near 80 frames a second. Small cards keep their full picture;
        the landing uses the full picture again."""
        pm = self.pixmap
        ratio = pm.devicePixelRatio() or 1.0
        logical = pm.width() / ratio * pm.height() / ratio
        if ratio <= 1.0 or logical < 160000: return pm
        if getattr(self, '_light_of', None) is not pm:
            light = pm.scaled(int(pm.width() / ratio), int(pm.height() / ratio), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
            light.setDevicePixelRatio(1.0); self._light, self._light_of = light, pm
        return self._light

    def freeze(self, background):
        """While the card is carried nothing under it changes: the layer paints a still picture of the window
        (opaque), so each frame repaints only that picture and the card - not the text, the cards and the
        conversation underneath (that work is what held the movement near 30 fps)."""
        self.background = background
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, background is not None)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        if self.background is not None:
            ratio = self.background.devicePixelRatio() or 1.0; r = event.rect()
            p.drawPixmap(r, self.background, QRect(int(r.x() * ratio), int(r.y() * ratio), int(r.width() * ratio), int(r.height() * ratio)))
        p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        accent = QColor(T('accent'))
        if self.zone is not None:
            hot = getattr(self, 'zone_hot', False)
            if not hot:
                c = QColor(accent); c.setAlpha(150); p.setPen(Qt.PenStyle.NoPen); p.setBrush(c)
                p.drawRoundedRect(QRectF(self.zone).adjusted(0, 12, 0, -12), 2, 2)
                z = None
            else: z = QRectF(self.zone).adjusted(4, 4, -4, -8)
        if self.zone is not None and z is not None:
            c = QColor(accent); c.setAlpha(200)
            pen = QPen(c, 1.5); pen.setStyle(Qt.PenStyle.DashLine); p.setPen(pen)
            back = QColor(T('window')).darker(140); back.setAlpha(225); p.setBrush(back); p.drawRoundedRect(z, 14, 14)
            c2 = QColor(accent); c2.setAlpha(40 if hot else 14); p.setBrush(c2)
            p.drawRoundedRect(z, 14, 14); p.setPen(accent)
            p.drawText(z, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, tr('Solte aqui para criar uma coluna'))
        if self.line is not None:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(accent); p.drawRoundedRect(QRectF(self.line), 1.5, 1.5)
        if self.pixmap is None: return
        w, h = self.size.width(), self.size.height()
        p.setTransform(self.transform()); g = self.geo
        body = QRectF(0, 0, w, h).adjusted(g['mx'], g['mt'], -g['mx'], -g['mb'])
        # c045 (120 Hz): the shadow is drawn once into a picture and then only placed (eight soft rectangles per
        # frame, transformed, were most of the frame); it fades in with the lift
        shadow, pad = self.shadow(body)
        if shadow is not None and self.lift > 0.01:
            p.setOpacity(min(1.0, self.lift)); p.drawPixmap(QPointF(body.left() - pad, body.top() - pad + 18 * self.lift - 18), shadow); p.setOpacity(1.0)
        if self.next_pixmap is None or self.mix <= 0:
            source = self.carried()
            p.drawPixmap(QRectF(0, 0, w, h), source, QRectF(source.rect())); return
        # landing: the card as it was fades into the card as it will be, each at its own size (never stretched)
        ratio = self.next_pixmap.devicePixelRatio() or 1.0
        p.setOpacity(1 - self.mix); p.drawPixmap(QRectF(0, 0, w, h), self.pixmap, QRectF(self.pixmap.rect()))
        p.setOpacity(self.mix)
        p.drawPixmap(QRectF(0, 0, self.next_pixmap.width() / ratio, self.next_pixmap.height() / ratio), self.next_pixmap, QRectF(self.next_pixmap.rect()))


class _DragFrames:
    """The carried card moves on the window's own frames (60 or 120 Hz, as the screen refreshes - ProMotion
    included), with time-based springs, so the tilt feels the same at any refresh rate."""
    def __init__(self, box, clock):
        self.box = box; self.clock = clock; self.owner = box; self.running = True
        clock.add(self)
    def state(self): return None
    def stop(self): self.running = False; self.clock.remove(self)
    def tick(self, dt):
        if not self.running: return
        self.box.tick(dt)
        if self.box.drag is None: self.running = False


class Personalize(QFrame):
    """The list of tools in the box (Texto always stays)."""
    def __init__(self, box):
        super().__init__(box, Qt.WindowType.Popup); self.box = box; self.setObjectName('toolMenu')
        lay = QVBoxLayout(self); lay.setContentsMargins(10, 10, 10, 10); lay.setSpacing(2)
        caption = QLabel(tr('Ferramentas na caixa').upper()); caption.setObjectName('capsLabel'); caption.setProperty('i18n_verbatim', True); lay.addWidget(caption)
        self.checks = {}
        for ident in MENU:
            check = QCheckBox(tr(LABELS[ident])); check.setCursor(Qt.CursorShape.PointingHandCursor); check.setFixedHeight(30)
            check.toggled.connect(lambda on, i=ident: self.box.set_tool(i, on)); lay.addWidget(check); self.checks[ident] = check

    def refresh(self):
        active = self.box.active()
        for ident, check in self.checks.items():
            check.blockSignals(True); check.setChecked(ident in active); check.blockSignals(False)


class Toolbox(QWidget):
    changed = Signal()

    def __init__(self, store, contents, wide_button=None):
        super().__init__(); self.store = store; self.contents = contents; self.setObjectName('toolbox')
        self.layout_ = self.load(); self.cards = {}; self.drag = None; self.zone = None; self.view = []
        # c046 (user, 03/12): a tool whose content grew while it was out of sight (the correction card filled in for a
        # picked speech) gets its room back - a light check a few times a second while the box is on screen
        self.watch = QTimer(self); self.watch.setInterval(300); self.watch.timeout.connect(self.check_rooms)
        self.look = store.get(LOOK_KEY, 'cards') if store is not None else 'cards'
        if self.look not in LOOKS: self.look = 'cards'
        self.geo = LOOKS[self.look]
        top = QHBoxLayout(); top.setContentsMargins(16, 12, 14, 0); top.setSpacing(8)
        self.back_button = QPushButton('←  ' + tr('Voltar à conversa')); self.back_button.setObjectName('toolPillAccent');   # c038: green, with an arrow (the user: "fiquei meio perdido") self.back_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_button.hide(); top.addWidget(self.back_button)   # c036: shown when the box is a layer over the conversation
        caption = QLabel(tr('Transcrição').upper()); caption.setObjectName('capsLabel'); caption.setProperty('i18n_verbatim', True); top.addWidget(caption)
        self.meta = QLabel(''); self.meta.setObjectName('replyMuted'); self.meta.setProperty('i18n_verbatim', True); top.addWidget(self.meta, 1)
        self.restore = QPushButton(tr('Restaurar layout')); self.restore.setObjectName('linkMuted'); self.restore.setCursor(Qt.CursorShape.PointingHandCursor)
        self.restore.clicked.connect(self.reset); top.addWidget(self.restore)
        seg = QFrame(); seg.setObjectName('toolSeg'); sl = QHBoxLayout(seg); sl.setContentsMargins(3, 3, 3, 3); sl.setSpacing(0)
        self.look_buttons = {}
        for key, label in (('cards', 'Cartões'), ('panels', 'Painéis')):
            b = QPushButton(tr(label)); b.setObjectName('toolSegButton'); b.setCheckable(True); b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.set_look(k)); sl.addWidget(b); self.look_buttons[key] = b
        top.addWidget(seg)
        self.custom = QPushButton(tr('Personalizar')); self.custom.setObjectName('toolPill')
        self.custom.setCursor(Qt.CursorShape.PointingHandCursor); self.custom.clicked.connect(self.open_menu); top.addWidget(self.custom)
        if wide_button is not None: wide_button.setObjectName('toolPill'); wide_button.setMinimumHeight(0); wide_button.setMaximumHeight(16777215); top.addWidget(wide_button)
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(12); outer.addLayout(top)   # room between the header and the cards
        self.board = QWidget(); outer.addWidget(self.board, 1); self.board.installEventFilter(self)
        self.menu = Personalize(self)
        for ident in ORDER:
            card = Card(ident, contents[ident], self); card.setParent(self.board); card.hide(); self.cards[ident] = card
            self.heads = getattr(self, 'heads', {})
            for grip in (card.handle, card.scroll.widget()):   # the corner ⋮⋮, or any empty area of the card
                grip.installEventFilter(self); self.heads[grip] = card
        self.timer = QTimer(self); self.timer.setInterval(16); self.timer.setTimerType(Qt.TimerType.PreciseTimer); self.timer.timeout.connect(self.tick)
        self.set_look(self.look, save=False)

    def set_look(self, look, save=True):
        old = dict(self.geo) if getattr(self, 'geo', None) else None
        self.look = look if look in LOOKS else 'cards'; self.geo = LOOKS[self.look]
        for key, b in self.look_buttons.items(): b.setChecked(key == self.look)
        if save and old is not None and old != self.geo and self.isVisible():
            # c035: Cartões ⇄ Painéis moves - the gaps close (or open) and the corners round, instead of a hard switch
            from .chat_widgets import animate
            target = dict(self.geo)
            def step(t):
                self.geo = {k: (round(old[k] + (target[k] - old[k]) * t) if k != 'radius' else max(0.01, old[k] + (target[k] - old[k]) * t)) for k in target}
                for card in self.cards.values(): card.apply_look()
                self.sync(); self.update()
            def done():
                self.geo = LOOKS[self.look]
                for card in self.cards.values(): card.apply_look()
                self.sync(); self.update()
            if getattr(self, '_look_run', None) is not None: self._look_run.stop()
            self._look_run = animate(self, M.FAST, step, M.swap(), done=done)   # c037
            try: self.store.set(LOOK_KEY, self.look)
            except Exception: pass
            return
        for card in self.cards.values(): card.apply_look()
        if save:
            try: self.store.set(LOOK_KEY, self.look)
            except Exception: pass
        self.sync(); self.update()

    # ------------------------------------------------------------------ the arrangement
    def load(self):
        try: return clean(json.loads(self.store.get(STORE_KEY, '') or '{}')) if self.store.get(STORE_KEY, '') else default_layout()
        except (TypeError, ValueError): return default_layout()

    def stored(self):
        cols = [[x for x in c if x not in AUTO] for c in self.layout_['cols']]
        return dict(self.layout_, cols=[c for c in cols if c])

    def save(self):
        try: self.store.set(STORE_KEY, json.dumps(self.stored(), ensure_ascii=False))
        except Exception: pass
        self.changed.emit()

    def active(self):
        return [x for c in self.layout_['cols'] for x in c]

    def is_default(self):
        return clean(self.stored()) == clean(default_layout())

    def reset(self):
        self.layout_ = default_layout(); self.save(); self.sync()

    def set_tool(self, ident, on):
        cols = self.layout_['cols']
        if ident == 'text' or ident in OFF: return
        if on and ident not in self.active():
            side = next((c for c in cols if 'text' not in c), None)
            if side is None: side = []; cols.insert(0, side)
            side.append(ident)
        elif not on:
            self.layout_['cols'] = [[x for x in c if x != ident] for c in cols]
            self.layout_['cols'] = [c for c in self.layout_['cols'] if c]
        self.save(); self.sync()

    def remove(self, ident): self.set_tool(ident, False); self.menu.refresh()

    def show_video(self, on):
        """c036: the Vídeo card on top of the side column for a local video file; gone otherwise (not saved)."""
        cols = [[x for x in c if x != 'video'] for c in self.layout_['cols']]; cols = [c for c in cols if c]
        if on:
            side = next((c for c in cols if 'text' not in c), None)
            if side is None: side = []; cols.insert(0, side)
            side.insert(0, 'video')
        self.layout_['cols'] = cols; self.sync()

    def move(self, ident, col, index):
        cols = [[x for x in c if x != ident] for c in self.layout_['cols']]
        while len(cols) <= col: cols.append([])
        cols[col].insert(min(index, len(cols[col])), ident)
        self.layout_['cols'] = [c for c in cols if c][:3]
        self.save(); self.sync(); self.settle()   # natural heights change with the new width (the text was cut until the next move)

    def open_menu(self):
        self.menu.refresh(); self.menu.adjustSize()
        point = self.custom.mapToGlobal(QPoint(self.custom.width() - self.menu.width(), self.custom.height() + 6))
        self.menu.move(point); self.menu.show()

    def sync(self):
        active = self.active()
        for ident, card in self.cards.items(): card.setVisible(ident in active)
        self.restore.setVisible(not self.is_default())
        self.relayout()

    # ------------------------------------------------------------------ geometry
    def col_min_height(self, col, extra=None):
        """c046: the shortest a column can be with every tool whole (no scroll bar inside a tool)."""
        g = self.geo; idents = [i for i in col if i in self.cards] + ([extra] if extra else [])
        return sum(self.cards[i].min_height() for i in idents) + g['vgap'] * max(0, len(idents) - 1)

    def need(self):
        """c046 (user, 03/12): the board size under which some tool would have to scroll - the window stops shrinking
        there. Worst case of the arrangements the box can show (its saved columns, or the third column folded under
        the side column when narrow)."""
        g = self.geo; inset = g['inset']; cols = [c for c in self.layout_['cols'] if c]
        def size(columns):
            width = sum(self.col_min(c) if 'text' not in c else max(MIN_TEXT, self.col_min(c)) for c in columns) + g['gap'] * (len(columns) - 1) + 2 * inset
            height = max(self.col_min_height(c) for c in columns) + inset
            return width, height
        full = size(cols); folded = full
        side = [i for i, c in enumerate(cols) if 'text' not in c]
        if len(cols) > 2 and len(side) >= 2:
            merged = [list(c) for c in cols]; merged[side[0]] = merged[side[0]] + merged[side[-1]]; del merged[side[-1]]
            folded = size(merged)
        return min(full[0], folded[0]), max(full[1], folded[1])

    def fits(self, col_index, ident):
        """c046: whether a tool dropped into this display column keeps every tool whole at the current height."""
        if not (0 <= col_index < len(self.plan)): return True
        col = [i for i, _ in self.plan[col_index][2] if i != ident]
        return self.col_min_height(col, ident) <= self.board.height() - self.geo['inset']

    def col_min(self, col):
        return max([MIN_SIDE] + [self.cards[i].min_width() for i in col if i in self.cards])

    def display_columns(self, W):
        """The saved columns as they fit now. A third column that has no room (normal width) is shown under the
        side column instead - the saved arrangement is kept for when there is room again. Returns (columns, map)
        where map[k] is the saved column of display column k."""
        cols = [list(c) for c in self.layout_['cols']]; index = list(range(len(cols)))
        g = self.geo
        while len(cols) > 2 and sum(self.col_min(c) for c in cols) + g['gap'] * (len(cols) - 1) > W:
            last = max(i for i, c in enumerate(cols) if 'text' not in c)
            first = min(i for i, c in enumerate(cols) if 'text' not in c)
            if first == last: break
            cols[first] = cols[first] + cols[last]; del cols[last]; del index[last]
        return cols, index

    def column_widths(self, cols, W):
        """The text column takes what is left; side columns keep their saved width, never below what their
        tools need; if the text would be cut, the side columns give room first."""
        g = self.geo; free = W - g['gap'] * (len(cols) - 1)
        mins = [self.col_min(c) for c in cols]
        side = [i for i, c in enumerate(cols) if 'text' not in c]
        want = {i: max(mins[i], min(MAX_SIDE, int(self.layout_['widths'].get(cols[i][0], SIDE_W)))) for i in side}
        text = [i for i in range(len(cols)) if i not in want]
        text_min = max([MIN_TEXT] + [mins[i] for i in text])
        over = sum(want.values()) + text_min - free
        for i in sorted(want, key=lambda k: -want[k]):
            if over <= 0: break
            give = min(over, want[i] - mins[i]); want[i] -= give; over -= give
        rest = max(mins[text[0]] if text else 200, free - sum(want.values()))
        return [want.get(i, rest) for i in range(len(cols))]

    def geometry_plan(self):
        g = self.geo; inset = g['inset']
        W, H = self.board.width() - 2 * inset, self.board.height() - inset
        cols, self.view = self.display_columns(W)
        widths = self.column_widths(cols, W)
        plan = []; x = inset
        for ci, c in enumerate(cols):
            w = widths[ci]; items = []; fixed = {}; floors = {}
            for ident in c:
                if ident == 'text': continue
                stored = self.layout_['heights'].get(ident)
                natural = self.cards[ident].natural_height()
                fixed[ident] = max(MIN_H, min(MAX_H, int(stored))) if stored else max(MIN_H, min(MAX_H, natural))
                floors[ident] = self.cards[ident].min_height(w)
                fixed[ident] = max(fixed[ident], floors[ident])   # c046: never shorter than its content needs
            room = H - g['vgap'] * max(0, len(c) - 1)
            text_need = self.cards['text'].min_height() if 'text' in c else 0
            budget = room - text_need
            if fixed and sum(fixed.values()) > budget:   # too tall: the tallest cards give room first (they scroll inside)
                fixed = fit_heights(fixed, budget, floors)
            rest = max(text_need, room - sum(fixed.values())) if 'text' in c else 0
            y = 0
            for ident in c:
                h = rest if ident == 'text' else fixed[ident]
                items.append((ident, QRect(x, y, w, h))); y += h + g['vgap']
            plan.append((ci, QRect(x, 0, w, H), items))
            x += w + g['gap']
        self.update_mask()
        return plan

    def settle(self):
        """Lay the cards out until nothing moves any more (a tool's height depends on its new width), so the card
        lands on its final place and nothing shifts after it (the little jump after the drop)."""
        from PySide6.QtWidgets import QApplication
        for _ in range(4):
            QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
            before = {i: c.geometry() for i, c in self.cards.items() if c.isVisible()}
            self.relayout()
            if before == {i: c.geometry() for i, c in self.cards.items() if c.isVisible()}: break

    def update_mask(self):
        """Panels: the block has round corners (the cards inside are square)."""
        if self.geo['radius'] != 0: self.board.clearMask(); return
        from PySide6.QtGui import QBitmap, QRegion
        inset = self.geo['inset']; r = QRectF(self.board.rect()).adjusted(inset, 0, -inset, -inset)
        bitmap = QBitmap(self.board.size()); bitmap.fill(Qt.GlobalColor.color0)
        painter = QPainter(bitmap); painter.setRenderHint(QPainter.RenderHint.Antialiasing); painter.setBrush(Qt.GlobalColor.color1); painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(r, 14, 14); painter.end()
        self.board.setMask(QRegion(bitmap))

    def divider(self, key, vertical):
        pool = self.__dict__.setdefault('pool', {})
        if key not in pool: pool[key] = Divider(self.board, vertical)
        d = pool[key]; self.used.add(key); return d

    def relayout(self):
        if self.board.width() < 50: return
        self.used = set()
        self.plan = self.geometry_plan()
        g = self.geo; cols = [[i for i, _ in items] for _, _, items in self.plan]
        for ci, rect, items in self.plan:
            for k, (ident, r) in enumerate(items):
                card = self.cards[ident]; card.setGeometry(r)
                if ident != 'text':   # every tool but the text has its height handle under it
                    d = self.divider(('h', ident), False)
                    d.begin = lambda c=card: c.height(); d.drag = lambda start, dy, i=ident: self.drag_height(i, start, dy); d.done = self.save
                    d.setGeometry(r.x() + g['mx'] + 12, r.bottom() - g['mb'] - 3, max(40, r.width() - 2 * g['mx'] - 24), g['mb'] + g['vgap'] + 8); d.show()
            if ci < len(self.plan) - 1 and ci < len(cols) and (ci + 1) < len(cols):
                side = ci if 'text' not in cols[ci] else ci + 1
                sign = 1 if side == ci else -1
                d = self.divider(('v', ci), True)
                d.begin = lambda s=side: self.plan[s][1].width(); d.drag = lambda start, dx, s=side, sg=sign: self.drag_width(s, start, sg, dx); d.done = self.save
                d.setGeometry(rect.right() + 1 + g['gap'] // 2 - 5, 0, 10, rect.height()); d.show()
        for card in self.cards.values():
            if card.isVisible(): card.raise_()
        for key, d in self.pool.items() if hasattr(self, 'pool') else ():
            if key in self.used: d.raise_()
            elif d.origin is None: d.hide()
        if getattr(self, 'on_need', None): self.on_need()   # c046: the window's minimum follows what the tools need

    def check_rooms(self):
        if not self.isVisible(): self.watch.stop(); return
        if self.drag is not None: return
        if any(not c.isHidden() and c.ident != 'text' and c.height() < c.min_height() - 1 for c in self.cards.values()):
            self.relayout()

    def showEvent(self, event):
        super().showEvent(event); self.watch.start()

    def hideEvent(self, event):
        self.watch.stop(); super().hideEvent(event)

    def drag_width(self, side, start, sign, dx):
        cols = [[i for i, _ in items] for _, _, items in self.plan]
        if side >= len(cols) or not cols[side]: return
        value = max(self.col_min(cols[side]), min(MAX_SIDE, int(start + sign * dx)))
        for ident in cols[side]: self.layout_['widths'][ident] = value
        self.restore.setVisible(not self.is_default()); self.relayout()

    def drag_height(self, ident, start, dy):
        # c046 (user, 03/12): a tool stops shrinking where its content would start to scroll
        floor = max(MIN_H, self.cards[ident].min_height())
        self.layout_['heights'][ident] = max(floor, min(max(MAX_H, floor), int(start + dy)))
        self.restore.setVisible(not self.is_default()); self.relayout()

    def eventFilter(self, obj, event):
        if obj is self.board and event.type() == QEvent.Type.Resize: QTimer.singleShot(0, self.relayout)
        elif obj in getattr(self, 'heads', {}): return self.head_event(self.heads[obj], event)
        return False

    # ------------------------------------------------------------------ painting the tray
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dark = _dark(); r = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        path = QPainterPath(); path.addRoundedRect(r, 22, 22)
        base = QColor(T('window')); deep = base.darker(160 if dark else 107); edge = base.darker(210 if dark else 112)
        from PySide6.QtGui import QRadialGradient
        g = QRadialGradient(QPointF(r.center().x(), r.top()), max(r.width(), r.height()) * 0.9)
        g.setColorAt(0, base.darker(125 if dark else 103)); g.setColorAt(0.55, deep); g.setColorAt(1, edge)
        if TRAY: p.fillPath(path, g)
        if TRAY:   # c029: the cards sit right on the conversation - no dark tray behind them (canvas "Tecla-A")
            p.save(); p.setClipPath(path)
            dot = QColor(255, 255, 255, 9) if dark else QColor(0, 0, 0, 10); p.setPen(Qt.PenStyle.NoPen); p.setBrush(dot)
            for yy in range(int(r.top()) + 7, int(r.bottom()), 14):
                for xx in range(int(r.left()) + 7, int(r.right()), 14): p.drawEllipse(QPointF(xx, yy), 0.7, 0.7)
            strength = 1.35 if self.drag else 1.0
            for i in range(14):   # the inner shadow along the top edge: the tray is sunk into the page
                a = int((70 if dark else 22) * strength * (1 - i / 14.0) ** 2)
                p.setPen(QPen(QColor(0, 0, 0, a), 1)); p.drawLine(QPointF(r.left(), r.top() + i), QPointF(r.right(), r.top() + i))
            for i in range(6):
                a = int((40 if dark else 12) * (1 - i / 6.0))
                p.setPen(QPen(QColor(0, 0, 0, a), 1))
                p.drawLine(QPointF(r.left() + i, r.top()), QPointF(r.left() + i, r.bottom())); p.drawLine(QPointF(r.right() - i, r.top()), QPointF(r.right() - i, r.bottom()))
            p.restore()
        if self.geo['radius'] == 0 and getattr(self, 'plan', None):   # panels: one block, lines between the tools
            origin = self.board.mapTo(self, QPoint(0, 0)); inset = self.geo['inset']
            block = QRectF(self.board.rect()).adjusted(inset, 0, -inset, -inset).translated(origin.x(), origin.y())
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('border'))); p.drawRoundedRect(block, 14, 14)
            p.setBrush(QColor(T('surface')))
            for _, rect, items in self.plan:
                bottom = items[-1][1].bottom() + 1 + self.geo['vgap'] if items else 0
                if bottom < rect.bottom(): p.drawRect(QRectF(rect.x(), bottom, rect.width(), rect.bottom() - bottom + 1).translated(origin.x(), origin.y()))
        if TRAY:
            p.setPen(QPen(QColor(T('border')).darker(115 if dark else 100), 1)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
            p.setPen(QPen(QColor(255, 255, 255, 10 if dark else 120), 1))
            p.drawLine(QPointF(r.left() + 22, r.bottom() + .5), QPointF(r.right() - 22, r.bottom() + .5))

    # ------------------------------------------------------------------ moving a card
    def head_event(self, card, event):
        kind = event.type()
        if kind == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self.press = (card, event.globalPosition()); return True
        if kind == QEvent.Type.MouseMove:
            if self.drag is None and getattr(self, 'press', None) and self.press[0] is card:
                if (event.globalPosition() - self.press[1]).manhattanLength() > 5: self.pick(card, self.press[1])
            if self.drag is not None: self.follow(event.globalPosition()); return True
        if kind == QEvent.Type.MouseButtonRelease:
            self.press = None
            if self.drag is not None: self.drop(); return True
        return False

    def pick(self, card, global_pos):
        window = self.window(); layer = DragLayer(window)
        layer.pixmap = picture(card); top_left = card.mapTo(window, QPoint(0, 0))
        layer.size = QRectF(0, 0, card.width(), card.height()); layer.pos = QPointF(top_left)
        local = window.mapFromGlobal(global_pos.toPoint())
        self.drag = {'card': card, 'layer': layer, 'grab': QPointF(local) - QPointF(top_left), 'last': QPointF(global_pos),
                     'vx': 0.0, 'vy': 0.0, 'wx': 0.0, 'wy': 0.0, 'target': None, 'done': False}
        card.set_lifted(True); card.handle.setCursor(Qt.CursorShape.ClosedHandCursor)
        for other in self.cards.values():
            if other is not card and other.isVisible(): other.set_dim(True)
        layer.geo = self.geo; self.zone = self.zone_rect(card)
        self.menu.hide()
        layer.hide()
        try: still = window.grab()   # the window as it is now (card lifted, others dimmed), without the layer
        except Exception: still = None
        layer.show(); layer.raise_(); layer.freeze(still)
        d = self.drag; d['time'] = time.monotonic()
        from .chat_widgets import _clock_for
        clock = _clock_for(self)
        if clock is not None: d['frames'] = _DragFrames(self, clock)
        else: self.timer.start()

    def zone_rect(self, card):
        """In the wide view, a place at the right edge to start a third column - drawn over the text, without
        moving anything (moving the cards in the middle of the drag made it stutter). Only when it would fit."""
        if not getattr(self, 'wide', True) or len(self.layout_['cols']) >= 3: return None
        need = max(MIN_SIDE, card.min_width())
        cols = [[i for i in c if i != card.ident] for c in self.layout_['cols']]; cols = [c for c in cols if c]
        if sum(self.col_min(c) for c in cols) + need + self.geo['gap'] * len(cols) > self.board.width() - 2 * self.geo['inset']: return None
        last = self.plan[-1][1]
        return QRect(last.right() - need + 1, 0, need, last.height())

    def follow(self, global_pos):
        d = self.drag; window = self.window()
        now = time.monotonic(); ms = max(1.0, (now - d.get('time', now)) * 1000); d['time'] = now
        delta = global_pos - d['last']; d['last'] = QPointF(global_pos)
        k = min(1.0, ms / 16.667)   # velocity in px per 60 Hz frame, whatever the mouse's event rate
        d['vx'] = d['vx'] * (1 - .4 * k) + delta.x() * 16.667 / ms * .64 * k
        d['vy'] = d['vy'] * (1 - .4 * k) + delta.y() * 16.667 / ms * .64 * k
        d['layer'].pos = QPointF(window.mapFromGlobal(global_pos.toPoint())) - d['grab']
        self.find_target(global_pos.toPoint())
        if calm(): self.paint_layer()

    def find_target(self, global_point):
        d = self.drag; layer = d['layer']; window = self.window()
        point = self.board.mapFromGlobal(global_point); found = None
        old = QRect(layer.line.toAlignedRect()) if layer.line is not None else QRect()
        if layer.zone is not None: old = old.united(layer.zone.toAlignedRect().adjusted(-3, -3, 3, 3))
        edge = self.zone is not None and point.x() >= self.board.width() - self.geo['inset'] - 72 and 0 <= point.y() <= self.board.height()
        if edge:
            d['target'] = ('new', 0); layer.line = None
            z = self.board.mapTo(window, self.zone.topLeft()); layer.zone = QRectF(z.x(), z.y(), self.zone.width(), self.zone.height()); layer.zone_hot = True
            layer.refresh(old.united(layer.zone.toAlignedRect().adjusted(-2, -2, 2, 2))); return
        for ci, rect, items in self.plan:
            if point.x() < rect.left() - self.geo['gap'] // 2 - 4 or point.x() > rect.right() + self.geo['gap'] // 2 + 4: continue
            others = [(i, r) for i, r in items if i != d['card'].ident]
            index = sum(1 for i, r in others if point.y() > r.center().y())
            found = (ci, index, rect, others); break
        if found is None: return
        ci, index, rect, others = found
        if not self.fits(ci, d['card'].ident):   # c046: no room for it whole there - no line, the card goes back home
            d['target'] = None; layer.line = None; layer.zone = None; layer.refresh(old); return
        d['target'] = (self.view[ci] if ci < len(self.view) else ci, index)
        g = self.geo; layer.line = None; layer.zone = None; layer.zone_hot = False
        if self.zone is not None:   # a thin hint at the right edge; it opens only when the card is brought there
            hint = QRect(self.board.width() - self.geo['inset'] - 6, 0, 4, self.zone.height())
            z = self.board.mapTo(window, hint.topLeft()); layer.zone = QRectF(z.x(), z.y(), hint.width(), hint.height())
        if others:
            if index < len(others): y = others[index][1].top() + g['mt'] - (g['mt'] + g['vgap'] + g['mb']) // 2 - 1
            else: y = others[-1][1].bottom() - g['mb'] + (g['mt'] + g['vgap'] + g['mb']) // 2 + 1
            a = self.board.mapTo(window, QPoint(rect.left() + g['mx'] + 6, y))
            layer.line = QRectF(a.x(), a.y() - 1.5, rect.width() - 2 * g['mx'] - 12, 3)
        dirty = old.united(layer.line.toAlignedRect().adjusted(-2, -2, 2, 2) if layer.line is not None else QRect())
        if layer.zone is not None: dirty = dirty.united(layer.zone.toAlignedRect().adjusted(-2, -2, 2, 2))
        layer.refresh(dirty)

    def tick(self, dt=16.667):
        d = self.drag
        if d is None: self.timer.stop(); return
        f = max(0.05, min(3.0, dt / 16.667))   # the springs below were tuned per 60 Hz frame
        layer = d['layer']
        if calm():
            layer.rx = layer.ry = 0; layer.lift = 0 if d['done'] else 1; layer.refresh(); return
        # a spring towards a tilt that follows the movement; the movement fades so it straightens when you stop
        ty = max(-14.0, min(14.0, d['vx'] * 1.1)); tx = max(-10.0, min(10.0, -d['vy'] * 0.8)) + 5 * layer.lift
        d['wy'] = (d['wy'] + (ty - layer.ry) * .18 * f) * (.72 ** f); layer.ry += d['wy'] * f
        d['wx'] = (d['wx'] + (tx - layer.rx) * .18 * f) * (.72 ** f); layer.rx += d['wx'] * f
        d['vx'] *= .86 ** f; d['vy'] *= .86 ** f
        layer.lift += ((0.0 if d['done'] else 1.0) - layer.lift) * (1 - .8 ** f)
        layer.refresh()

    def paint_layer(self):
        if self.drag: self.drag['layer'].refresh()

    def drop(self):
        """The card lands where the green line was. The cards are rearranged once, a new still picture of the window is
        taken, and the landing runs on that picture (the live repaint of the whole box was the stutter at the end);
        the carried card fades into its new shape instead of being stretched to it."""
        d = self.drag; card = d['card']; layer = d['layer']
        layer.line = None; layer.zone = None
        target = d['target']; self.zone = None
        if target is not None:
            ci, index = target
            if ci == 'new': ci = len(self.layout_['cols'])
            self.move(card.ident, ci, index)
        self.settle()
        for other in self.cards.values(): other.set_dim(False)
        card.handle.setCursor(Qt.CursorShape.OpenHandCursor)
        d['done'] = True; d['vx'] = d['vy'] = 0.0
        window = self.window(); home = QPointF(card.mapTo(window, QPoint(0, 0)))
        card.inner.show(); QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        layer.next_pixmap = picture(card); card.inner.hide()
        layer.hide()
        try: still = window.grab()
        except Exception: still = None
        layer.show(); layer.raise_(); layer.freeze(still)
        start_pos = QPointF(layer.pos)
        def finish():
            card.set_lifted(False); layer.freeze(None); layer.hide(); layer.deleteLater(); self.drag = None; self.timer.stop(); self.update()
            frames = d.get('frames')
            if frames is not None: frames.stop()
        if calm(): finish(); return
        from .chat_widgets import animate
        def step(t):
            q = 1 - (1 - t) ** 3
            layer.pos = start_pos + (home - start_pos) * q
            layer.mix = max(0.0, min(1.0, (t - 0.15) / 0.6))
            layer.refresh()
        from PySide6.QtCore import QEasingCurve
        animate(self, M.MEDIUM, step, QEasingCurve(QEasingCurve.Type.Linear), done=finish)   # c037: its own ease inside step
