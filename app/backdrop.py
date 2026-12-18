"""v1.0.6.1 c032 - the window's background texture (canvas "Chat-mola", Fundo; asked for 28/11).

One picture, painted once per size on the window's base layer (the central "shell" widget) and kept: Liso (the plain
colour, nothing changes), Grão de filme, Pontilhado, Grade de edição, Luz de estúdio. While a texture is on, the
screens let it show through (theme.BACKDROP makes "shell" and "mainPage" transparent; the window keeps its colour).
c033: the dots (and the editing grid) cover the whole window and move with the page being scrolled, a little slower
than the content (PARALLAX), so the background reads as a wide plane that goes on - only the corners are a little darker."""
import random

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QRadialGradient

from . import theme
from .i18n import tr

PARALLAX = 0.6   # the pattern moves at 60% of the scrolling (depth)
# c054 (canvas "Fundo com profundidade", option A "Sutil", approved 05/12): the camera steps back with the work.
# Sending a link (the box goes down): the dots shrink 9% and rise 1/4 of the box's way; the transcription box open:
# one more step (85%) and the dots lose a third of their strength. Same time and curve as the movement that drives it.
# c054b (user, 05/12): in a real window the box travels 300-500 px, so 1/4 of it made the dots climb like a scrolled
# page. Now it is a zoom: 6% smaller, at most 8 px higher; the box open, 4% more.
SEND_SCALE, LIFT_SHARE, LIFT_MAX = 0.06, 0.25, 8.0
BOX_SCALE, BOX_FADE = 0.04, 0.35
# c054c (user's recording, 05/12): the zoom was there (measured 94%) but it was over in ~0.2 s - the box's own curve is
# fast at the start - so nobody saw it. The dots now follow at their own, slower pace (a camera settling: ~0.9 s),
# a little further (92% / 88%).
SEND_SCALE, BOX_SCALE = 0.08, 0.04
SETTLE_S = 0.28   # (c054c, replaced by GLIDE_MS)
GLIDE_MS = 900    # c054e (user, 05/12): one fixed glide, shared with the first message, so they end together
DEFAULT = 'pontos'   # the app's own background: dotted (asked 28/11)
KINDS = (('pontos', 'Pontilhado'), ('liso', 'Liso'), ('grao', 'Grão de filme'), ('grade', 'Grade de edição'), ('estudio', 'Luz de estúdio'))   # c035: Pontilhado first (the default)


def current(store):
    value = store.get('backdrop', DEFAULT) if store is not None else DEFAULT
    return value if value in dict(KINDS) else DEFAULT


def dark():
    return theme.mode() == 'dark'


def grain_tile(size=180, seed=7):
    """A fine film grain: white (black in the light themes) specks of random strength, tileable."""
    rng = random.Random(seed); image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied); image.fill(0)
    ink = 255 if dark() else 0; top = (5 if dark() else 6) if theme.REFERO else (11 if dark() else 10)   # c035: darker grain ("muito clara")
    for y in range(size):
        for x in range(size):
            a = rng.randrange(top)
            if a: image.setPixelColor(x, y, QColor(ink, ink, ink, a))
    return QPixmap.fromImage(image)


class Backdrop(QObject):
    def __init__(self, shell, store):
        super().__init__(shell); self.shell = shell; self.store = store; self.cache = {}; self.tile = None
        self.offset = 0.0; self.bars = {}; self.depths = {}; self.shown = {}; self.goal = {}; self.tween = {}
        self.settle = QTimer(self); self.settle.setInterval(16); self.settle.timeout.connect(self.settle_step)
        self.kind = current(store); shell.installEventFilter(self)
        if (self.kind != 'liso') != theme.BACKDROP: self.restyle()   # the whole style is reapplied only when it changes

    def set_kind(self, kind):
        self.kind = kind if kind in dict(KINDS) else 'liso'
        if self.store is not None: self.store.set('backdrop', self.kind)
        self.cache = {}; self.tile = None; self.restyle(); self.follow_visible(); self.shell.update()

    def restyle(self):
        from PySide6.QtWidgets import QApplication
        theme.BACKDROP = self.kind != 'liso'; theme.STYLE = theme.build_style()
        app = QApplication.instance()
        if app is not None: app.setStyleSheet(theme.STYLE)

    def eventFilter(self, obj, event):
        if obj is self.shell and event.type() == QEvent.Type.Paint and self.kind != 'liso':
            # only the part being repainted (the screens are see-through: small updates must stay cheap)
            pm = self.picture(); r = event.rect(); dpr = pm.devicePixelRatio()
            src = lambda: QRectF(r.x() * dpr, r.y() * dpr, r.width() * dpr, r.height() * dpr).toRect()
            p = QPainter(self.shell)
            p.drawPixmap(r, pm, src())
            if self.kind in ('pontos', 'grade'):   # the pattern, shifted with the scrolling, then the darker corners
                tile = self.pattern(dpr); th = tile.height() / dpr
                p.setClipRect(r); scale, lift, fade = self.depth()
                if scale == 1.0 and not lift and not fade:
                    p.drawTiledPixmap(QRectF(self.shell.rect()), tile, QPointF(0, self.offset % th))
                else:   # c054: the plane further away - smaller around the centre, a little higher, fainter in the box
                    w, h = self.shell.width(), self.shell.height(); p.save()
                    p.translate(w / 2, h / 2 - lift); p.scale(scale, scale); p.translate(-w / 2, -h / 2)
                    p.setOpacity(1.0 - fade)
                    extra = (1 / scale - 1) * max(w, h) / 2 + lift / scale + th
                    area = QRectF(-extra, -extra, w + 2 * extra, h + 2 * extra)
                    tw = tile.width() / dpr   # the same phase as the flat drawing (no jump when the depth starts)
                    p.drawTiledPixmap(area, tile, QPointF((-extra) % tw, (self.offset - extra) % th)); p.restore()
                p.drawPixmap(r, self.corners(), src())
            p.end()
        elif obj is self.shell and event.type() == QEvent.Type.Show:
            QTimer.singleShot(0, self.track)
        return False

    # ------------------------------------------------------------------ c054: depth
    def follow(self, page, sent=None, box=None, travel=None):
        """A screen tells how far its work went: `sent` 0..1 follows its box going down (travel = the box's way in px),
        `box` 0..1 follows the transcription box opening. c054e: the dots do not copy those values frame by frame -
        the direction starts one glide of fixed length (GLIDE_MS, ease-out) that the first message shares, so both
        end on the same frame."""
        import time
        key = id(page); old = self.depths.get(key, (page, 0.0, 0.0, 0.0))
        now = (page, old[1] if sent is None else float(sent), old[2] if box is None else float(box), old[3] if travel is None else float(travel))
        if now[1:] == old[1:]: return
        self.depths[key] = now
        gs, gb = self.goal.get(key, (now[1], now[2]))
        if now[1] > old[1]: gs = 1.0
        elif now[1] < old[1]: gs = 0.0
        if now[2] > old[2]: gb = 1.0
        elif now[2] < old[2]: gb = 0.0
        if key not in self.shown: self.shown[key] = (old[1], old[2])
        if (gs, gb) != self.goal.get(key):
            self.goal[key] = (gs, gb); s0, b0 = self.shown[key]
            self.tween[key] = (time.monotonic(), s0, b0, gs, gb)
            if self.kind == 'pontos' and not self.settle.isActive(): self.settle.start()
            self.settle_step()

    @staticmethod
    def eased(p):
        p = max(0.0, min(1.0, p)); return 1 - (1 - p) ** 3   # ease-out cubic: fast away, slow to rest

    def settle_step(self):
        """The dots glide to where the screen's work is: one glide of GLIDE_MS, ease-out."""
        import time
        from .chat_widgets import calm
        now = time.monotonic(); busy = False
        for key, (t0, s0, b0, s1, b1) in list(self.tween.items()):
            p = 1.0 if calm() else (now - t0) * 1000.0 / GLIDE_MS
            k = self.eased(p); self.shown[key] = (s0 + (s1 - s0) * k, b0 + (b1 - b0) * k)
            if p >= 1.0: del self.tween[key]
            else: busy = True
        self.shell.update()
        if not busy: self.settle.stop()

    def glide_left(self):
        """(fraction of the visible screen's glide still to go 0..1, ms left) - the first message settles with it."""
        import time
        if self.kind != 'pontos': return 0.0, 0
        for key, (t0, s0, b0, s1, b1) in list(self.tween.items()):
            page = self.depths.get(key, (None,))[0]
            try:
                if page is None or not page.isVisible(): continue
            except RuntimeError:
                continue
            p = (time.monotonic() - t0) * 1000.0 / GLIDE_MS
            return 1.0 - self.eased(p), max(0, int(GLIDE_MS * (1 - p)))
        return 0.0, 0

    def depth(self):
        from .chat_widgets import calm
        if self.kind != 'pontos' or calm(): return 1.0, 0.0, 0.0
        for key, (page, sent, box, travel) in list(self.depths.items()):
            try:
                if not page.isVisible(): continue
            except RuntimeError:
                continue
            sent, box = self.shown.get(key, (sent, box))
            return 1.0 - SEND_SCALE * sent - BOX_SCALE * box, min(LIFT_MAX, LIFT_SHARE * travel) * sent, BOX_FADE * box
        return 1.0, 0.0, 0.0

    # ------------------------------------------------------------------ following the scrolling
    def track(self):
        """Listen to the big scroll areas (the conversations, Histórico, Imagens, the settings)."""
        from PySide6.QtWidgets import QScrollArea
        for area in self.shell.findChildren(QScrollArea):
            bar = area.verticalScrollBar()
            if id(bar) in self.bars: continue
            self.bars[id(bar)] = area
            bar.valueChanged.connect(lambda value, a=area: self.scrolled(a, value))
        pages = getattr(self.shell.window(), 'pages', None)
        if pages is not None and not getattr(self, '_pages_hooked', False):
            self._pages_hooked = True; pages.currentChanged.connect(lambda *_: QTimer.singleShot(0, self.follow_visible))

    def main_area(self, area):
        try: return area.isVisible() and area.width() >= self.shell.width() * 0.55
        except RuntimeError: return False

    def scrolled(self, area, value):
        if self.kind in ('pontos', 'grade') and self.main_area(area):
            self.offset = value * PARALLAX; self.shell.update()

    def follow_visible(self):
        """Another screen: the pattern takes that screen's own scrolling."""
        self.track()
        from PySide6.QtWidgets import QScrollArea
        areas = [a for a in self.shell.findChildren(QScrollArea) if self.main_area(a)]
        value = max((a.verticalScrollBar().value() for a in areas), default=0)
        if self.kind in ('pontos', 'grade'): self.offset = value * PARALLAX; self.shell.update()

    def corners(self):
        w, h = max(1, self.shell.width()), max(1, self.shell.height()); dpr = max(1.0, self.shell.devicePixelRatioF())
        key = ('corners', w, h, dpr, theme.mode())
        if getattr(self, '_corners_key', None) != key:
            pm = QPixmap(int(w * dpr), int(h * dpr)); pm.setDevicePixelRatio(dpr); pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm); g = QRadialGradient(QPointF(w * .5, h * .42), max(w, h) * .78)
            edge = QColor(theme.T('window')); clear = QColor(edge); clear.setAlpha(0); edge.setAlpha(150 if dark() else 110)
            g.setColorAt(0, clear); g.setColorAt(.55, clear); g.setColorAt(1, edge); p.fillRect(QRectF(0, 0, w, h), g); p.end()
            self._corners_key = key; self._corners = pm
        return self._corners
        return False

    # ------------------------------------------------------------------ the picture
    def picture(self):
        w, h = max(1, self.shell.width()), max(1, self.shell.height()); dpr = max(1.0, self.shell.devicePixelRatioF())
        key = (self.kind, w, h, dpr, theme.mode())
        if key not in self.cache:
            self.cache = {key: self.paint(w, h, dpr)}
        return self.cache[key]

    def pattern(self, dpr):
        """The repeating tile: one dot every 16 px, or the editing grid (a line every 48 px, a stronger one every 192)."""
        key = ('tile', self.kind, dpr, theme.mode())
        if getattr(self, '_tile_key', None) == key: return self._tile
        ink = QColor(255, 255, 255) if dark() else QColor(0, 0, 0)
        size = (16, 16) if self.kind == 'pontos' else ((48, 48) if theme.REFERO else (192, 48))
        tile = QPixmap(int(size[0] * dpr), int(size[1] * dpr)); tile.setDevicePixelRatio(dpr); tile.fill(Qt.GlobalColor.transparent)
        q = QPainter(tile); q.setRenderHint(QPainter.RenderHint.Antialiasing); q.setPen(Qt.PenStyle.NoPen)
        if self.kind == 'pontos':
            c = QColor(ink); c.setAlpha((12 if dark() else 14) if theme.REFERO else (30 if dark() else 26))   # c034: dimmer dots (canvas "Refero")
            q.setBrush(c); q.drawEllipse(QPointF(8, 8), 1.0, 1.0)
        elif theme.REFERO:   # c035: small squares (12 px), quiet lines - a stronger one every 48 px
            strong = QColor(ink); strong.setAlpha(9 if dark() else 10); soft = QColor(ink); soft.setAlpha(5 if dark() else 6)
            for x in (0, 12, 24, 36):
                q.fillRect(QRectF(x, 0, 1, 48), strong if x == 0 else soft); q.fillRect(QRectF(0, x, 48, 1), strong if x == 0 else soft)
        else:
            strong = QColor(ink); strong.setAlpha(11 if dark() else 12); soft = QColor(ink); soft.setAlpha(6 if dark() else 7)
            for x in (0, 48, 96, 144): q.fillRect(QRectF(x, 0, 1, 48), strong if x == 0 else soft)
            q.fillRect(QRectF(0, 0, 192, 1), strong)
        q.end(); self._tile_key = key; self._tile = tile
        return tile

    def paint(self, w, h, dpr):
        pm = QPixmap(int(w * dpr), int(h * dpr)); pm.setDevicePixelRatio(dpr); pm.fill(QColor(theme.T('window')))
        p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink = QColor(255, 255, 255) if dark() else QColor(0, 0, 0)
        if self.kind in ('grao', 'estudio'):
            if self.tile is None: self.tile = grain_tile()
            p.drawTiledPixmap(QRectF(0, 0, w, h), self.tile)
        # (the dots and the grid are drawn at paint time, shifted with the scrolling - see eventFilter)
        if self.kind == 'estudio':   # a touch of mint and blue light from above, the floor a little darker
            for cx, cy, r, color in ((w * .18, 0, w * .45, QColor(61, 220, 151, 18 if dark() else 22)),
                                     (w * .85, h * .08, w * .4, QColor(92, 200, 255, 15 if dark() else 20)),
                                     (w * .5, h * 1.1, w * .8, QColor(0, 0, 0, 90 if dark() else 18))):
                g = QRadialGradient(QPointF(cx, cy), r); clear = QColor(color); clear.setAlpha(0)
                g.setColorAt(0, color); g.setColorAt(1, clear); p.fillRect(QRectF(0, 0, w, h), g)
        p.end(); return pm


def install(window):
    shell = window.centralWidget()
    if shell is None: return None
    window.backdrop = Backdrop(shell, getattr(window, 'store', None))
    return window.backdrop
