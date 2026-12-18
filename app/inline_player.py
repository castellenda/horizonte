"""v1.0.6.1: the player inside the conversation (mockup "Player integrado").

When a download finishes, its reply shows the file right under "Abrir no player · Mostrar na pasta":
a 684 px card (16:9 for a video, only the controls for an audio file) with play/pause, the time line,
the time, the speed (1× → 1,25× → 1,5× → 2× → 0,75×), the sound, a floating window and full screen.
Space pauses, ← → jump 5 s, < > change the speed. Only one player plays at a time.

Built on QtMultimedia (FFmpeg backend, already inside the app). Nothing plays by itself: the poster
(the video's picture) waits for a click, so a finished download never makes noise.
"""
import hashlib
import os
import sys
import time
import weakref
from pathlib import Path

if sys.platform == 'darwin':   # (main.py sets it too) the system engine: AV1/HEVC decoded by the Mac itself
    os.environ.setdefault('QT_MEDIA_BACKEND', 'darwin')

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from .i18n import tr
from .theme import T
from . import motion as M   # c037: the motion rule

AUDIO = {'.mp3', '.m4a', '.aac', '.flac', '.wav', '.ogg', '.opus', '.wma'}
VIDEO = {'.mp4', '.mkv', '.webm', '.mov', '.avi', '.m4v', '.wmv', '.flv', '.mpg', '.mpeg', '.ts'}
SPEEDS = (1.0, 1.25, 1.5, 2.0, 0.75)
NATIVE = {'.mp4', '.mov', '.m4v', '.m4a', '.mp3', '.aac', '.wav'}   # what the macOS engine opens as it is


def needs_copy(path):
    """On macOS (AVFoundation) a Matroska/WebM/Ogg/FLAC file is played from a quick copy in MP4/M4A."""
    return os.environ.get('QT_MEDIA_BACKEND') == 'darwin' and Path(path).suffix.lower() not in NATIVE


def copy_target(path):
    from .paths import data_dir
    folder = data_dir() / 'player-cache'; folder.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for old in folder.glob('*'):   # copies older than 2 days go away
        try:
            if now - old.stat().st_mtime > 2 * 86400: old.unlink()
        except OSError: pass
    source = Path(path); stat = source.stat()
    key = hashlib.sha1(f'{source.resolve()}|{stat.st_size}|{stat.st_mtime}'.encode()).hexdigest()[:20]
    return folder / (key + ('.m4a' if source.suffix.lower() in AUDIO else '.mp4'))
_players = weakref.WeakSet()


def playable(path):
    try: suffix = Path(path).suffix.lower()
    except (TypeError, ValueError): return False
    return bool(path) and Path(path).is_file() and suffix in AUDIO | VIDEO


def clock(ms):
    value = max(0, int((ms or 0) / 1000)); h, rest = divmod(value, 3600); m, s = divmod(rest, 60)
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'


def speed_text(value):
    return (f'{value:g}'.replace('.', ',')) + '×'


class IconButton(QAbstractButton):
    """Small round icon button, drawn (no image files): play, pause, sound, mute, floating, full screen."""
    def __init__(self, kind, size=32, filled=False, tip=''):
        super().__init__(); self.kind = kind; self.filled = filled; self.hover = False
        self.setFixedSize(size, size); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tip); self.setAccessibleName(tip); self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def set_kind(self, kind):
        self.kind = kind; self.update()

    def enterEvent(self, event): self.hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.update(); super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); w, h = self.width(), self.height()
        if self.filled:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('text'))); p.drawEllipse(QRectF(0, 0, w, h)); ink = QColor(T('window'))
        else:
            if self.hover: fill = QColor(T('text')); fill.setAlphaF(.08); p.setPen(Qt.PenStyle.NoPen); p.setBrush(fill); p.drawRoundedRect(QRectF(0, 0, w, h), 8, 8)
            ink = QColor(T('text') if self.hover else T('text_sec'))
        p.translate(w / 2 - 12, h / 2 - 12); scale = 1.0 if not self.filled else .72
        p.translate(12, 12); p.scale(scale, scale); p.translate(-12, -12)
        pen = QPen(ink, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        k = self.kind
        if k == 'play':
            path = QPainterPath(); path.moveTo(8, 5.5); path.lineTo(19, 12); path.lineTo(8, 18.5); path.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(ink); p.drawPath(path)
        elif k == 'pause':
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(ink); p.drawRoundedRect(QRectF(7, 5, 4, 14), 1, 1); p.drawRoundedRect(QRectF(13, 5, 4, 14), 1, 1)
        else:
            p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
            if k in ('sound', 'mute'):
                body = QPainterPath(); body.moveTo(4, 9); body.lineTo(4, 15); body.lineTo(8, 15); body.lineTo(13, 19); body.lineTo(13, 5); body.lineTo(8, 9); body.closeSubpath(); p.drawPath(body)
                if k == 'mute': p.drawLine(QPointF(17, 9), QPointF(21, 15)); p.drawLine(QPointF(21, 9), QPointF(17, 15))
                else: p.drawArc(QRectF(12, 8, 8, 8), -60 * 16, 120 * 16); p.drawArc(QRectF(10.5, 4.5, 13, 15), -55 * 16, 110 * 16)
            elif k == 'float':
                p.drawRoundedRect(QRectF(3, 5, 18, 14), 2, 2); p.setBrush(ink); p.drawRoundedRect(QRectF(12, 12, 7, 5), 1, 1)
            elif k == 'close':
                p.drawLine(QPointF(7, 7), QPointF(17, 17)); p.drawLine(QPointF(17, 7), QPointF(7, 17))
            elif k in ('shrink', 'grow'):   # c025: fold the picture away / show it again (two chevrons)
                up = k == 'shrink'
                for y in ((8, 13) if up else (6, 11)):
                    path = QPainterPath(); a = y + (4 if up else 0); b = y + (0 if up else 4)
                    path.moveTo(7, a); path.lineTo(12, b); path.lineTo(17, a); p.drawPath(path)
            elif k == 'back':   # back into the conversation
                p.drawRoundedRect(QRectF(3, 5, 18, 14), 2, 2); path = QPainterPath(); path.moveTo(15, 9); path.lineTo(9, 15); p.drawPath(path)
                path = QPainterPath(); path.moveTo(9, 10.5); path.lineTo(9, 15); path.lineTo(13.5, 15); p.drawPath(path)
            elif k == 'full':
                for a, b, c in (((4, 9), (4, 4), (9, 4)), ((20, 9), (20, 4), (15, 4)), ((4, 15), (4, 20), (9, 20)), ((20, 15), (20, 20), (15, 20))):
                    path = QPainterPath(); path.moveTo(*a); path.lineTo(*b); path.lineTo(*c); p.drawPath(path)


class TimeLine(QWidget):
    """The time line: 4 px track, mint → blue fill, a knob; click or drag to go anywhere."""
    seek = Signal(int)

    def __init__(self):
        super().__init__(); self.setFixedHeight(16); self.position = 0; self.duration = 0; self.dragging = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_times(self, position, duration):
        if self.dragging: return
        self.position = max(0, position); self.duration = max(0, duration); self.update()

    def fraction(self):
        return 0.0 if self.duration <= 0 else max(0.0, min(1.0, self.position / self.duration))

    def at(self, x):
        return int(max(0.0, min(1.0, (x - 7) / max(1, self.width() - 14))) * self.duration)

    def mousePressEvent(self, event):
        if self.duration <= 0: return
        self.dragging = True; self.position = self.at(event.position().x()); self.update()

    def mouseMoveEvent(self, event):
        if self.dragging: self.position = self.at(event.position().x()); self.update()

    def mouseReleaseEvent(self, event):
        if self.dragging: self.dragging = False; self.seek.emit(self.at(event.position().x()))

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height(); y = h / 2 - 2; span = w - 14
        track = QColor(T('text')); track.setAlphaF(.14); p.setBrush(track); p.drawRoundedRect(QRectF(7, y, span, 4), 2, 2)
        fill = span * self.fraction()
        if fill > 0:
            gradient = QLinearGradient(7, 0, 7 + span, 0); gradient.setColorAt(0, QColor(T('accent'))); gradient.setColorAt(1, QColor(T('info')))
            p.setBrush(gradient); p.drawRoundedRect(QRectF(7, y, fill, 4), 2, 2)
        p.setBrush(QColor(T('text'))); p.drawEllipse(QPointF(7 + fill, h / 2), 7, 7)


class Poster(QWidget):
    """The video's picture with a round play button, until the first play."""
    clicked = Signal()

    def __init__(self):
        super().__init__(); self.picture = None; self.note = ''
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_picture(self, pixmap):
        self.picture = pixmap if pixmap is not None and not pixmap.isNull() else None; self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton: self.clicked.emit()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(self.rect())
        clip = QPainterPath(); clip.addRoundedRect(r.adjusted(0, 0, 0, 20), 15, 15); p.setClipPath(clip)   # rounded top, like the card
        p.fillRect(r, QColor('#0A0B0C'))
        if self.picture is not None:
            size = self.picture.deviceIndependentSize(); scale = max(r.width() / max(1, size.width()), r.height() / max(1, size.height()))
            dw, dh = size.width() * scale, size.height() * scale
            p.drawPixmap(QRectF(r.center().x() - dw / 2, r.center().y() - dh / 2, dw, dh), self.picture, QRectF(0, 0, self.picture.width(), self.picture.height()))
        if self.note:
            p.fillRect(r, QColor(0, 0, 0, 150)); font = self.font(); font.setPixelSize(13); font.setWeight(QFont.Weight.DemiBold); p.setFont(font)
            p.setPen(QColor('#ECEDEF')); p.drawText(r.adjusted(48, 0, -48, 0), int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap), self.note); return   # c028: long notes wrap
        c = r.center(); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(17, 18, 20, 185)); p.drawEllipse(c, 32, 32)
        path = QPainterPath(); path.moveTo(c.x() - 7, c.y() - 11); path.lineTo(c.x() + 12, c.y()); path.lineTo(c.x() - 7, c.y() + 11); path.closeSubpath()
        p.setBrush(QColor('#ECEDEF')); p.drawPath(path)


class VideoView(QWidget):
    """v1.0.6.1: the video drawn by the app itself (frames from a QVideoSink).
    QVideoWidget is a native window inside the window: on macOS it stayed black inside the scrolling
    conversation and made the rest of the page paint twice while scrolling (tabs, logo and box repeated)."""
    def __init__(self, rounded=False):
        super().__init__(); self.image = None; self.rounded = rounded
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)

    def show_frame(self, frame):
        if not self.isVisible() or frame is None or not frame.isValid(): return
        image = frame.toImage()
        if image.isNull(): return
        self.image = image; self.update()

    def clear(self):
        self.image = None; self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); r = QRectF(self.rect())
        if self.rounded:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.fillRect(r, QColor(T('surface')))
            clip = QPainterPath(); clip.addRoundedRect(r.adjusted(0, 0, 0, 20), 15, 15); p.setClipPath(clip)
        p.fillRect(r, QColor('#000000'))
        if self.image is None: return
        iw, ih = self.image.width(), self.image.height()
        scale = min(r.width() / max(1, iw), r.height() / max(1, ih)); dw, dh = iw * scale, ih * scale
        p.drawImage(QRectF(r.center().x() - dw / 2, r.center().y() - dh / 2, dw, dh), self.image)


class VolumeSlider(QWidget):
    """A small volume line next to the speaker (drag or click; the wheel works too)."""
    changed = Signal(float)

    def __init__(self, value=0.8):
        super().__init__(); self.value = value; self.setFixedSize(76, 24); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr('Volume')); self.setAccessibleName(tr('Volume'))

    def set_value(self, value):
        self.value = max(0.0, min(1.0, value)); self.update()

    def at(self, x):
        return max(0.0, min(1.0, (x - 6) / max(1, self.width() - 12)))

    def mousePressEvent(self, event): self.set_value(self.at(event.position().x())); self.changed.emit(self.value)
    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton: self.set_value(self.at(event.position().x())); self.changed.emit(self.value)
    def wheelEvent(self, event):
        self.set_value(self.value + (0.05 if event.angleDelta().y() > 0 else -0.05)); self.changed.emit(self.value)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height(); span = w - 12; y = h / 2 - 2
        track = QColor(T('text')); track.setAlphaF(.14); p.setBrush(track); p.drawRoundedRect(QRectF(6, y, span, 4), 2, 2)
        p.setBrush(QColor(T('text_sec'))); p.drawRoundedRect(QRectF(6, y, span * self.value, 4), 2, 2)
        p.setBrush(QColor(T('text'))); p.drawEllipse(QPointF(6 + span * self.value, h / 2), 5.5, 5.5)


class VideoWindow(QWidget):
    """Floating window (stays above the other windows) or full screen; closing it brings the video back."""
    closed = Signal()

    def __init__(self, title, floating):
        flags = Qt.WindowType.Window
        if floating: flags |= Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
        super().__init__(None, flags); self.setWindowTitle(title); self.setStyleSheet('background: #000;')
        self.box = QVBoxLayout(self); self.box.setContentsMargins(0, 0, 0, 0)
        self.bar = None; self.setMouseTracking(True)
        self.hider = QTimer(self); self.hider.setSingleShot(True); self.hider.setInterval(2500); self.hider.timeout.connect(self.calm_controls)
        if floating: self.resize(480, 270)

    def add_controls(self, owner):
        """c025: the floating window has its own controls (play, time line, back to the conversation, close).
        They show while the mouse moves over the video and fade away after a moment."""
        self.bar = QWidget(self); self.bar.setObjectName('floatBar'); self.bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.bar.setStyleSheet('QWidget#floatBar { background: rgba(10,11,12,200); border-radius: 12px; } QLabel { color: #ECEDEF; background: transparent; }')
        row = QHBoxLayout(self.bar); row.setContentsMargins(8, 6, 10, 6); row.setSpacing(8)
        self.play = IconButton('play', 30, True, tr('Reproduzir')); self.play.clicked.connect(owner.toggle); row.addWidget(self.play)
        self.line = TimeLine(); self.line.seek.connect(owner.seek); row.addWidget(self.line, 1)
        self.time = QLabel(''); self.time.setObjectName('monoSmall'); row.addWidget(self.time)
        self.back = IconButton('back', 28, False, tr('Voltar para a conversa')); self.back.clicked.connect(self.close); row.addWidget(self.back)
        self.shut = IconButton('close', 28, False, tr('Fechar')); self.shut.clicked.connect(self.close)
        self.shut.setParent(self); self.shut.setStyleSheet('background: rgba(10,11,12,170); border-radius: 14px;')
        for widget in (self.bar, self.shut, self.play, self.line, self.back): widget.setMouseTracking(True)
        self.place_controls(); self.show_controls()

    def place_controls(self):
        if self.bar is None: return
        w, h = self.width(), self.height()
        self.bar.setGeometry(10, h - 52, w - 20, 42); self.shut.move(w - 38, 10); self.bar.raise_(); self.shut.raise_()

    def show_controls(self):
        if self.bar is None: return
        self.bar.show(); self.shut.show(); self.setCursor(Qt.CursorShape.ArrowCursor); self.hider.start()

    def calm_controls(self):
        if self.bar is None or self.bar.underMouse() or self.shut.underMouse(): self.hider.start(); return
        self.bar.hide(); self.shut.hide()

    def resizeEvent(self, event):
        super().resizeEvent(event); self.place_controls()

    def mouseMoveEvent(self, event):
        self.show_controls(); super().mouseMoveEvent(event)

    def enterEvent(self, event):
        self.show_controls(); super().enterEvent(event)

    def mouseDoubleClickEvent(self, event):
        owner = getattr(self, 'owner', None)
        if owner is not None: owner.toggle()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape: self.close(); return
        owner = getattr(self, 'owner', None)
        if owner is not None and owner.handle_key(event): return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self.closed.emit(); super().closeEvent(event)


class InlinePlayer(QFrame):
    """A downloaded file played inside the conversation (see the module text)."""
    WIDTH = 684

    OPEN_KEY = 'player_open'   # c036: the picture open or folded is remembered for the next downloads

    def __init__(self, path, picture=None, width=WIDTH, store=None, folded=None, joined=False):
        super().__init__(); self.setObjectName('chatCard'); self.setFixedWidth(width); self.path = str(path)
        self.joined = joined
        if joined: self.setProperty('joinTop', True)   # c036: glued under the video's card (canvas "Player unido")
        self.audio = Path(self.path).suffix.lower() in AUDIO; self.player = None; self.output = None; self.video = None; self.sink = None
        self.store = store; self.view = None
        self.speed_index = 0; self.window_ = None; self.started = False
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        box = QVBoxLayout(self); box.setContentsMargins(1, 1, 1, 1); box.setSpacing(0)
        inner = width - 2
        self.stage = QWidget(); self.stage.setFixedSize(inner, int(round(inner * 9 / 16))); self.stage.setObjectName('playerStage')
        self.stage.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        corner = 5 if joined else 15
        self.stage.setStyleSheet('QWidget#playerStage { background: #0A0B0C; border-top-left-radius: %dpx; border-top-right-radius: %dpx; }' % (corner, corner))
        stage_box = QVBoxLayout(self.stage); stage_box.setContentsMargins(0, 0, 0, 0)
        self.poster = Poster(); self.poster.set_picture(picture); self.poster.clicked.connect(self.toggle); stage_box.addWidget(self.poster)
        box.addWidget(self.stage); self.stage.setVisible(not self.audio)

        controls = QWidget(); cb = QVBoxLayout(controls); cb.setContentsMargins(14, 10, 14, 12); cb.setSpacing(8)
        self.line = TimeLine(); self.line.seek.connect(self.seek); cb.addWidget(self.line)
        row = QHBoxLayout(); row.setSpacing(6)
        self.play_button = IconButton('play', 36, True, tr('Reproduzir')); self.play_button.clicked.connect(self.toggle); row.addWidget(self.play_button)
        self.time = QLabel('0:00'); self.time.setObjectName('monoSmall'); row.addSpacing(6); row.addWidget(self.time)
        row.addStretch(1)
        from PySide6.QtWidgets import QPushButton
        self.speed_button = QPushButton(speed_text(1.0)); self.speed_button.setObjectName('pillSmall'); self.speed_button.setFixedHeight(30)
        self.speed_button.setMinimumWidth(56); self.speed_button.setCursor(Qt.CursorShape.PointingHandCursor); self.speed_button.setToolTip(tr('Velocidade'))
        self.speed_button.setFocusPolicy(Qt.FocusPolicy.NoFocus); self.speed_button.clicked.connect(lambda: self.change_speed(1)); row.addWidget(self.speed_button)
        self.sound_button = IconButton('sound', 32, False, tr('Som')); self.sound_button.clicked.connect(self.toggle_mute); row.addWidget(self.sound_button)
        self.volume = VolumeSlider(self.saved_volume()); self.volume.changed.connect(self.set_volume); row.addWidget(self.volume)
        if self.saved_muted(): self.sound_button.set_kind('mute')
        self.float_button = IconButton('float', 32, False, tr('Janela flutuante')); self.float_button.clicked.connect(lambda: self.detach(True)); row.addWidget(self.float_button)
        self.full_button = IconButton('full', 32, False, tr('Tela cheia')); self.full_button.clicked.connect(lambda: self.detach(False)); row.addWidget(self.full_button)
        self.fold_button = IconButton('shrink', 32, False, tr('Encolher o player')); self.fold_button.clicked.connect(self.toggle_fold); row.addWidget(self.fold_button)
        for button in (self.float_button, self.full_button, self.fold_button): button.setVisible(not self.audio)
        self.folded = False
        if folded is None: folded = self.remembered_folded()
        if folded and not self.audio:   # c036: first use (or folded last time): only the controls - opening is a choice
            self.folded = True; self.stage.setFixedHeight(0); self.stage.hide()
            self.fold_button.set_kind('grow'); self.fold_button.setToolTip(tr('Mostrar o vídeo'))
        cb.addLayout(row); box.addWidget(controls)
        self.duration = 0; self.time.setText(clock(0))
        _players.add(self)

    # -- playback (created on the first play: a finished download costs nothing until then)
    def ensure(self):
        if self.player is not None: return True
        try:
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
        except ImportError:
            return False
        self.player = QMediaPlayer(self); self.output = QAudioOutput(self); self.player.setAudioOutput(self.output)
        self.player.positionChanged.connect(self.moved); self.player.durationChanged.connect(self.measured)
        self.player.playbackStateChanged.connect(self.state_changed); self.player.errorOccurred.connect(self.failed)
        self.output.setVolume(self.volume.value); self.output.setMuted(self.saved_muted())
        if not self.audio:
            from PySide6.QtMultimedia import QVideoSink
            self.sink = QVideoSink(self); self.player.setVideoSink(self.sink); self.sink.videoFrameChanged.connect(self.frame)
            self.video = VideoView(rounded=True); self.stage.layout().addWidget(self.video); self.video.hide(); self.view = self.video
        self.player.setPlaybackRate(SPEEDS[self.speed_index])
        self.ready = False; self.wants_play = False
        if needs_copy(self.path): self.prepare()
        else: self.player.setSource(QUrl.fromLocalFile(self.path)); self.ready = True
        return True

    def prepare(self):
        """MKV/WebM on the Mac: the same video and audio in an MP4 (the picture is copied as it is - no loss;
        only an audio the Mac cannot open becomes AAC). Takes seconds; done once per file."""
        try: target = copy_target(self.path)
        except OSError: return self.failed()
        if target.is_file() and target.stat().st_size > 0:
            self.player.setSource(QUrl.fromLocalFile(str(target))); self.ready = True; return
        try:
            from .paths import media_tools
            ffmpeg = media_tools()[0]
        except Exception: return self.failed()
        from PySide6.QtCore import QProcess
        partial = target.with_suffix('.part' + target.suffix)
        self.poster.note = tr('Preparando o vídeo…'); self.poster.show(); self.poster.update()
        process = QProcess(self); self.copier = process
        args = ['-nostdin', '-y', '-v', 'error', '-i', self.path, '-map', '0:v:0?', '-map', '0:a:0?', '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-f', 'mp4', str(partial)]
        def done(code, status):
            self.copier = None
            if code == 0 and partial.is_file():
                try: partial.replace(target)
                except OSError: return self.failed()
                self.poster.note = ''; self.poster.update(); self.player.setSource(QUrl.fromLocalFile(str(target))); self.ready = True
                if self.wants_play: self.wants_play = False; self.toggle()
            else:
                try: partial.unlink()
                except OSError: pass
                self.failed()
        process.finished.connect(done); process.start(ffmpeg, args)

    def toggle(self):
        if not self.ensure(): return
        from PySide6.QtMultimedia import QMediaPlayer
        if not getattr(self, 'ready', True): self.wants_play = True; return   # plays as soon as the copy is ready
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState: self.player.pause(); return
        for other in list(_players):   # one player at a time
            if other is not self: other.pause()
        if not self.audio and self.window_ is None: self.poster.hide(); self.video.show(); self.view = self.video
        self.started = True; self.player.play(); self.setFocus()

    def frame(self, frame):
        self.got_frame = True
        if self.view is not None: self.view.show_frame(frame)

    def picture_missing(self):
        """c028: the sound plays but no picture ever came (an AV1 file on a Mac without an AV1 decoder):
        say so over the poster instead of a black box."""
        if getattr(self, 'noted_missing', False): return
        self.noted_missing = True
        codec = ''
        try:
            from PySide6.QtMultimedia import QMediaFormat, QMediaMetaData
            if self.player.metaData().value(QMediaMetaData.Key.VideoCodec) == QMediaFormat.VideoCodec.AV1: codec = 'AV1'
        except Exception: pass
        self.poster.note = (tr('Este vídeo está em AV1, que este Mac não mostra aqui. O som toca normalmente; para ver a imagem, use "Mostrar na pasta".')
                            if codec else tr('Não deu para mostrar a imagem deste vídeo aqui. O som toca normalmente; para ver a imagem, use "Mostrar na pasta".'))
        if self.video is not None: self.video.hide()
        self.poster.show(); self.poster.update()

    # -- volume: remembered for the next videos (Configurações keeps nothing else about it)
    def saved_volume(self):
        try: return max(0.0, min(1.0, float(self.store.get('player_volume', '0.8')))) if self.store is not None else 0.8
        except (TypeError, ValueError): return 0.8

    def saved_muted(self):
        try: return self.store is not None and self.store.get('player_muted', '0') == '1'
        except Exception: return False

    def set_volume(self, value):
        if self.store is not None:
            try: self.store.set('player_volume', f'{value:.2f}')
            except Exception: pass
        if value > 0 and self.output is not None and self.output.isMuted(): self.toggle_mute()
        for other in list(_players):   # the players already in the conversation follow
            other.volume.set_value(value)
            if other.output is not None: other.output.setVolume(value)

    def pause(self):
        if self.player is not None: self.player.pause()

    def seek(self, ms):
        if not self.ensure(): return
        self.player.setPosition(max(0, min(int(ms), self.duration or int(ms)))); self.moved(self.player.position())

    def jump(self, seconds):
        if self.player is not None: self.seek(self.player.position() + seconds * 1000)

    def change_speed(self, step):
        self.speed_index = (self.speed_index + step) % len(SPEEDS); value = SPEEDS[self.speed_index]
        self.speed_button.setText(speed_text(value))
        if self.player is not None: self.player.setPlaybackRate(value)

    def toggle_mute(self):
        if not self.ensure(): return
        muted = not self.output.isMuted(); self.output.setMuted(muted); self.sound_button.set_kind('mute' if muted else 'sound')
        if self.store is not None:
            try: self.store.set('player_muted', '1' if muted else '0')
            except Exception: pass

    def moved(self, position):
        if (not self.audio and self.started and position > 1800 and not getattr(self, 'got_frame', False)
                and self.window_ is None and self.player is not None): self.picture_missing()
        self.line.set_times(position, self.duration); self.time.setText(f'{clock(position)} / {clock(self.duration)}')
        if self.window_ is not None: self.sync_window()

    def measured(self, duration):
        self.duration = max(0, int(duration)); self.moved(self.player.position() if self.player else 0)

    def state_changed(self, state):
        from PySide6.QtMultimedia import QMediaPlayer
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.play_button.set_kind('pause' if playing else 'play'); self.play_button.setToolTip(tr('Pausar') if playing else tr('Reproduzir'))
        if self.window_ is not None: self.sync_window()

    def failed(self, *unused):
        self.poster.note = tr('Não deu para tocar este arquivo aqui. Use "Abrir no player".'); self.poster.show(); self.poster.update()
        if self.video is not None: self.video.hide()

    # -- fold the picture away (c025): only the controls stay, the sound goes on
    def remembered_folded(self):
        try: return self.store is None or self.store.get(self.OPEN_KEY, '0') != '1'
        except Exception: return True

    def toggle_fold(self):
        from .chat_widgets import animate, EASE
        self.folded = not self.folded; folding = self.folded
        if self.store is not None:   # c036: the next downloads come the same way (open stays open)
            try: self.store.set(self.OPEN_KEY, '0' if folding else '1')
            except Exception: pass
        self.fold_button.set_kind('grow' if folding else 'shrink'); self.fold_button.setToolTip(tr('Mostrar o vídeo') if folding else tr('Encolher o player'))
        full = int(round((self.width() - 2) * 9 / 16))
        # c038 (canvas "Pulos parte 2"): the picture never squashes - the stage steps out, its space opens or closes
        # and a picture of it at its real size fades (the old way squeezed the video into a band while folding)
        from .chat_widgets import swing
        self.stage.setFixedHeight(full)
        swing(self.stage, not folding, done=lambda: self.stage.setFixedHeight(0 if self.folded else full))   # opens 350, folds 250

    # -- floating window / full screen
    def detach(self, floating):
        if self.audio or not self.ensure(): return
        if self.window_ is not None: self.window_.close(); return
        window = VideoWindow(Path(self.path).stem, floating); window.owner = self; self.window_ = window
        outside = VideoView(); outside.setMouseTracking(True); window.box.addWidget(outside); self.view = outside
        last = getattr(self.video, 'image', None)
        if last is not None: outside.image = last   # paused: the window shows the current picture, not black
        window.add_controls(self); self.sync_window()
        self.video.hide(); self.poster.note = tr('Tocando na janela flutuante') if floating else tr('Em tela cheia'); self.poster.show(); self.poster.update()
        window.closed.connect(self.attach)
        if floating:
            screen = self.screen().availableGeometry(); window.move(screen.right() - window.width() - 24, screen.bottom() - window.height() - 24); window.show()
        else:
            # c028: on the Mac a new window asked for full screen before it was ever shown did not appear; it is
            # shown first on the app's screen, then goes full screen (and covers the screen if that does not take)
            screen = (self.window().screen() if self.window() is not None else self.screen()).geometry()
            window.setGeometry(screen.adjusted(80, 80, -80, -80)); window.show(); window.raise_(); window.activateWindow()
            def go_full():
                if self.window_ is not window: return
                window.showFullScreen(); window.raise_(); window.activateWindow()
                QTimer.singleShot(900, lambda: self.window_ is window and not window.isFullScreen() and (window.setGeometry(screen), window.raise_()))
            QTimer.singleShot(120, go_full)
        if not self.started: self.toggle()

    def sync_window(self):
        window = self.window_
        if window is None or getattr(window, 'bar', None) is None or self.player is None: return
        from PySide6.QtMultimedia import QMediaPlayer
        playing = self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        window.play.set_kind('pause' if playing else 'play'); window.play.setToolTip(tr('Pausar') if playing else tr('Reproduzir'))
        position = self.player.position(); window.line.set_times(position, self.duration)
        window.time.setText(f'{clock(position)} / {clock(self.duration)}')

    def attach(self):
        window, self.window_ = self.window_, None
        if window is None or self.video is None: return
        self.view = self.video; self.poster.note = ''
        if self.started: self.poster.hide(); self.video.show()
        else: self.video.hide(); self.poster.show()
        window.deleteLater()

    # -- keyboard (when the player has the focus)
    def handle_key(self, event):
        key = event.key()
        if key == Qt.Key.Key_Space: self.toggle(); return True
        if key == Qt.Key.Key_Left: self.jump(-5); return True
        if key == Qt.Key.Key_Right: self.jump(5); return True
        if event.text() in ('<', ','): self.change_speed(-1); return True
        if event.text() in ('>', '.'): self.change_speed(1); return True
        return False

    def keyPressEvent(self, event):
        if not self.handle_key(event): super().keyPressEvent(event)

    def stop(self):
        copier = getattr(self, 'copier', None)
        if copier is not None: copier.kill()
        if self.window_ is not None: self.window_.close()
        if self.player is not None: self.player.stop()
