"""c047 (canvas "Histórico — luz e prévia ao passar o mouse", option Suave, approved 05/12): a card under the mouse
gets a light behind it and a light outline - c047b (user, 05/12): always the app's green, the light softer (the
picture's own colour came out orange or blue and did not match the app); each card fades on its own (an outline could
stay lit when the mouse went straight to the next card); the preview fades in over the picture instead of popping - and - after the mouse rests on it
for a moment - a silent preview of the downloaded file itself: a video plays a 6 s stretch from about a fifth in (a
sticker plays whole), an audio's bars dance, a transcription's lines roll, a picture zooms in slowly. One card at a
time; nothing comes from the internet; with reduced motion only the light and the outline."""
import time
from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, QUrl, QVariantAnimation
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

DELAY_MS = 350      # passing over a card quickly starts nothing
WINDOW_MS = 6000    # the stretch of a video that repeats
GLOW = .38          # "Suave", a little softer (c047b)
REVEAL_MS = 220     # c047c (user, 05/12): the preview (the transcript's lettering) fades in faster - 420 ms felt slow
HIDE_MS = 160
_colors = {}


def picture_color(pixmap):
    """The picture's most telling colour (bright and saturated), worked out once per picture."""
    if pixmap is None or pixmap.isNull(): return QColor('#3DDC97')
    key = pixmap.cacheKey()
    if key in _colors: return QColor(_colors[key])
    small = pixmap.toImage().scaled(24, 14, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    best, score_best = QColor('#3DDC97'), -1.0
    total = [0, 0, 0]; count = 0
    for y in range(small.height()):
        for x in range(small.width()):
            c = small.pixelColor(x, y); total[0] += c.red(); total[1] += c.green(); total[2] += c.blue(); count += 1
            h, s, v, _ = c.getHsvF()
            score = s * .7 + v * .3 if v > .25 else 0
            if score > score_best: best, score_best = c, score
    if best.saturationF() < .18 and count:   # a grey picture: its average, lifted a little
        best = QColor(total[0] // count, total[1] // count, total[2] // count).lighter(140)
    h, s, v, _ = best.getHsvF(); best = QColor.fromHsvF(max(0.0, h), min(1.0, s * 1.05), max(.75, v))
    _colors[key] = best.name()
    return best


def kind_of(record):
    kind = record.get('content_type') or 'video'
    return kind if kind in ('audio', 'image', 'transcription') else 'video'


class Halo(QWidget):
    """The light behind the card: a soft blob in the picture's colour, under the cards of its day."""
    PAD = 24

    def __init__(self, parent):
        super().__init__(parent); self.color = QColor('#3DDC97'); self.level = 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def follow(self, poster):
        top_left = poster.mapTo(self.parentWidget(), poster.rect().topLeft())
        self.setGeometry(top_left.x() - self.PAD, top_left.y() - self.PAD, poster.width() + 2 * self.PAD, poster.height() + 2 * self.PAD + 4)
        self.lower()

    def paintEvent(self, event):
        """Rounded rings from the outside in, each a little stronger: a soft light hugging the card's shape."""
        if self.level <= 0: return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        r = QRectF(self.rect()); steps = self.PAD // 2
        for i in range(steps):
            grow = self.PAD - i * 2; color = QColor(self.color)
            color.setAlphaF(min(1.0, GLOW * self.level * .22 * ((i + 1) / steps) ** 1.3))
            p.setBrush(color); p.drawRoundedRect(r.adjusted(self.PAD - grow, self.PAD - grow + 3, grow - self.PAD, grow - self.PAD + 1), 12 + grow, 12 + grow)


class Light(QObject):
    """One card's light: its own fade (outline + halo) and its own preview fade, so cards never share a level."""

    def __init__(self, owner, poster, section):
        super().__init__(owner); self.owner = owner; self.poster = poster
        self.halo = Halo(section); self.halo.color = QColor(T_accent()); poster.glow = QColor(T_accent())
        self.halo.follow(poster)
        self.glow = QVariantAnimation(self); self.glow.valueChanged.connect(self.lit); self.glow.finished.connect(self.settled)
        self.show_anim = QVariantAnimation(self); self.show_anim.valueChanged.connect(self.shown)
        self.show_anim.finished.connect(self.shown_done)

    def fade(self, target, ms):
        from .completion_glow import reduce_motion
        self.glow.stop(); self.glow.setStartValue(float(self.poster.hot)); self.glow.setEndValue(float(target))
        self.glow.setDuration(0 if reduce_motion() else ms); self.glow.start()

    def lit(self, value):
        value = float(value)
        try:
            self.poster.hot = value; self.poster.update()
            self.halo.level = value
            if value > 0 and self.halo.isHidden(): self.halo.follow(self.poster); self.halo.show(); self.halo.lower()
            self.halo.update()
        except RuntimeError:
            self.glow.stop()

    def settled(self):
        if self.glow.endValue() == 0.0: self.owner.forget(self)

    def reveal(self, target, ms):
        """The preview over the picture: a soft cross-fade in (and out)."""
        self.show_anim.stop(); self.show_anim.setStartValue(float(getattr(self.poster, 'show', 0.0)))
        self.show_anim.setEndValue(float(target)); self.show_anim.setDuration(ms); self.show_anim.start()

    def shown(self, value):
        try: self.poster.show = float(value); self.poster.update()
        except RuntimeError: self.show_anim.stop()

    def shown_done(self):
        if self.show_anim.endValue() == 0.0:   # faded out: the preview's pieces go
            try:
                p = self.poster; p.frame = None; p.anim = None; p.anim_t = 0.0; p.progress = None; p.update()
            except RuntimeError: pass

    def drop(self):
        self.glow.stop(); self.show_anim.stop()
        try: self.halo.hide(); self.halo.deleteLater()
        except RuntimeError: pass
        try:
            p = self.poster; p.hot = 0.0; p.show = 0.0; p.frame = None; p.anim = None; p.progress = None; p.update()
        except RuntimeError: pass


def T_accent():
    from .theme import T
    return T('accent')


class HoverPreview(QObject):
    """One controller per history page: which card is lit, and its preview."""

    def __init__(self, page):
        super().__init__(page); self.page = page; self.poster = None; self.lights = {}; self.player = None
        self.sink = None; self.start_ms = 0; self.window = WINDOW_MS; self.started = 0.0
        self.wait = QTimer(self); self.wait.setSingleShot(True); self.wait.setInterval(DELAY_MS); self.wait.timeout.connect(self.begin)
        self.tick = QTimer(self); self.tick.setInterval(33); self.tick.timeout.connect(self.step)

    @property
    def halo(self):   # the lit card's halo (tests and callers that look at "the" light)
        light = self.lights.get(id(self.poster)) if self.poster is not None else None
        return light.halo if light is not None else None

    # -- light ---------------------------------------------------------------------------------------------
    def light_for(self, poster):
        light = self.lights.get(id(poster))
        if light is not None and light.poster is poster: return light
        card = poster.parentWidget(); section = card.parentWidget() if card is not None else None
        if section is None: return None
        if section.parentWidget() is not None: section = section.parentWidget()   # under the whole list: not cut at a day's edge
        light = Light(self, poster, section); self.lights[id(poster)] = light
        return light

    def enter(self, poster):
        if self.poster is not None and self.poster is not poster: self.leave(self.poster)
        self.poster = poster; light = self.light_for(poster)
        if light is None: return
        light.fade(1.0, 300); self.wait.start()

    def leave(self, poster):
        light = self.lights.get(id(poster))
        if poster is self.poster:
            self.wait.stop(); self.stop(); self.poster = None
        if light is not None: light.fade(0.0, 260)

    def forget(self, light):
        if self.lights.get(id(light.poster)) is light and light.poster is not self.poster:
            del self.lights[id(light.poster)]; light.drop(); light.deleteLater()

    # -- preview -------------------------------------------------------------------------------------------
    def begin(self):
        from .completion_glow import reduce_motion
        poster = self.poster
        if poster is None or reduce_motion() or not poster.underMouse(): return
        path = Path(poster.record.get('path') or '')
        if not path.is_file(): return   # moved or deleted: only the light
        kind = kind_of(poster.record); poster.anim = kind; self.started = time.monotonic()
        light = self.lights.get(id(poster))
        if kind == 'video': self.play(poster, path)   # the first frame starts the fade (frame below)
        else:
            if kind == 'transcription': poster.lines = transcript_lines(path)
            self.tick.start()
            if light is not None: light.reveal(1.0, REVEAL_MS)

    def step(self):
        poster = self.poster
        if poster is None: self.tick.stop(); return
        try: poster.anim_t = time.monotonic() - self.started; poster.update()
        except RuntimeError: self.poster = None; self.tick.stop()

    def play(self, poster, path):
        try:
            from PySide6.QtMultimedia import QMediaPlayer, QVideoSink
        except Exception:
            return
        if self.player is None:
            self.player = QMediaPlayer(self); self.sink = QVideoSink(self); self.player.setVideoSink(self.sink)   # no audio output: silent
            self.sink.videoFrameChanged.connect(self.frame); self.player.mediaStatusChanged.connect(self.status)
            self.player.positionChanged.connect(self.moved)
        self.start_ms = 0; self.window = WINDOW_MS
        self.player.setSource(QUrl.fromLocalFile(str(path)))

    def status(self, status):
        from PySide6.QtMultimedia import QMediaPlayer
        if status in (QMediaPlayer.MediaStatus.LoadedMedia, QMediaPlayer.MediaStatus.BufferedMedia) and self.poster is not None \
                and self.player.playbackState() != QMediaPlayer.PlaybackState.PlayingState:
            duration = self.player.duration()
            if duration and duration <= 8000: self.start_ms, self.window = 0, duration   # a sticker: all of it
            elif duration: self.start_ms, self.window = int(duration * .2), min(WINDOW_MS, int(duration * .8))
            self.player.setPosition(self.start_ms); self.player.play()
        elif status == QMediaPlayer.MediaStatus.EndOfMedia and self.poster is not None:
            self.player.setPosition(self.start_ms); self.player.play()

    def moved(self, position):
        if self.poster is None: return
        if self.window and position >= self.start_ms + self.window: self.player.setPosition(self.start_ms); return
        try:
            self.poster.progress = max(0.0, min(1.0, (position - self.start_ms) / max(1, self.window)))
            self.poster.clock = position // 1000
        except RuntimeError: self.poster = None

    def frame(self, frame):
        poster = self.poster
        if poster is None or not frame.isValid(): return
        try:
            image = frame.toImage()
            if image.isNull(): return
            ratio = poster.devicePixelRatioF()
            first = poster.frame is None
            poster.frame = image.scaled(int(poster.width() * ratio), int(poster.height() * ratio),
                                        Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.FastTransformation)
            if first and id(poster) in self.lights: self.lights[id(poster)].reveal(1.0, REVEAL_MS)
            poster.update()
        except RuntimeError:
            self.poster = None

    def stop(self):
        """The preview fades back into the picture; the player lets go at once."""
        self.tick.stop()
        if self.player is not None:
            self.player.stop(); self.player.setSource(QUrl())
        poster = self.poster
        if poster is not None:
            light = self.lights.get(id(poster))
            try:
                if light is not None and getattr(poster, 'show', 0.0) > 0: light.reveal(0.0, HIDE_MS)
                else: poster.frame = None; poster.anim = None; poster.anim_t = 0.0; poster.progress = None; poster.update()
            except RuntimeError: self.poster = None

    def drop(self):
        """The page is hidden or rebuilt: nothing stays lit or playing."""
        self.wait.stop(); self.tick.stop()
        if self.player is not None:
            self.player.stop(); self.player.setSource(QUrl())
        for light in list(self.lights.values()): light.drop(); light.deleteLater()
        self.lights = {}; self.poster = None


def transcript_lines(path, limit=40):
    """The first lines of a transcript (txt, srt, vtt or md) without the numbering and the timing lines."""
    try:
        text = Path(path).read_text(encoding='utf-8', errors='replace')[:6000]
    except OSError:
        return []
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.isdigit() or '-->' in line or line.upper() == 'WEBVTT': continue
        lines.append(line)
        if len(lines) >= limit: break
    return lines
