"""c036 (canvas "Transcrição v2"): the Vídeo card - a local video file shown next to its transcript.

The review's own player still plays the sound (it is what the text, the waveform and the clip follow); this card
plays the same file's picture without sound and keeps it on the same second:
  - playing: the picture runs and is put back in step when it drifts more than a third of a second;
  - paused or a speech clicked in the text: the picture jumps to that second and stays there;
  - a click on the picture plays / pauses (the same as the review player's button).
The speech being heard is written under the picture, like a subtitle.
"""
import time
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .i18n import tr
from .theme import T

VIDEO = {'.mp4', '.mkv', '.webm', '.mov', '.avi', '.m4v', '.wmv', '.flv', '.mpg', '.mpeg', '.ts'}


def local_video(project):
    """The local video file of a transcription, or None (links, audio files, a moved or changed file)."""
    try:
        from .transcript_clip import source_of
        kind, value = source_of(project)
    except Exception:
        return None
    if kind != 'local' or Path(value).suffix.lower() not in VIDEO: return None
    return Path(value)


class Screen(QWidget):
    """The picture (16:9, rounded) with the subtitle and a play mark while paused."""
    def __init__(self, owner):
        super().__init__(); self.owner = owner; self.image = None; self.subtitle = ''; self.note = ''; self.paused = True
        self.setMinimumHeight(120); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr('Clique para tocar ou pausar'))

    def heightForWidth(self, width): return int(width * 9 / 16)
    def hasHeightForWidth(self): return True

    def resizeEvent(self, event):
        super().resizeEvent(event)
        wanted = int(self.width() * 9 / 16)
        if self.height() != wanted: self.setFixedHeight(max(120, wanted))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton: self.owner.toggle()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(self.rect()); clip = QPainterPath(); clip.addRoundedRect(r, 8, 8); p.setClipPath(clip)
        p.fillRect(r, QColor('#000000'))
        if self.image is not None:
            iw, ih = self.image.width(), self.image.height(); scale = min(r.width() / max(1, iw), r.height() / max(1, ih))
            dw, dh = iw * scale, ih * scale; p.drawImage(QRectF(r.center().x() - dw / 2, r.center().y() - dh / 2, dw, dh), self.image)
        font = QFont(self.font()); font.setPixelSize(11); p.setFont(font)
        if self.note:
            p.setPen(QColor(255, 255, 255, 170)); p.drawText(r.adjusted(14, 0, -14, 0), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.note); return
        if self.subtitle:
            metrics = p.fontMetrics(); room = r.adjusted(10, 0, -10, -8)
            box = metrics.boundingRect(room.toRect(), int(Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap), self.subtitle)
            lines = min(2, max(1, box.height() // max(1, metrics.height())))
            band = QRectF(r.left() + 8, r.bottom() - 10 - lines * metrics.height() - 6, r.width() - 16, lines * metrics.height() + 6)
            back = QPainterPath(); back.addRoundedRect(band, 5, 5); p.fillPath(back, QColor(0, 0, 0, 110))
            p.setPen(QColor('#FFFFFF')); p.drawText(band.adjusted(6, 3, -6, -3), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.subtitle)
        if self.paused:
            c = r.center(); disc = QPainterPath(); disc.addEllipse(c, 20, 20); p.fillPath(disc, QColor(0, 0, 0, 120))
            tri = QPainterPath(); tri.moveTo(c.x() - 5, c.y() - 8); tri.lineTo(c.x() + 9, c.y()); tri.lineTo(c.x() - 5, c.y() + 8); tri.closeSubpath()
            p.fillPath(tri, QColor('#FFFFFF'))


class ReviewVideo(QWidget):
    def __init__(self, page):
        super().__init__(); self.page = page; self.path = None; self.player = None; self.sink = None
        self.target = 0.0; self.at = 0.0
        box = QVBoxLayout(self); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(6)
        self.screen = Screen(self); box.addWidget(self.screen)
        self.caption = QLabel(tr('Vídeo do arquivo · acompanha o texto. Clique numa fala para pular até ela.'))
        self.caption.setObjectName('replyMuted'); self.caption.setWordWrap(True); box.addWidget(self.caption)
        self.timer = QTimer(self); self.timer.setInterval(120); self.timer.timeout.connect(self.follow)
        rp = getattr(page, 'review_player', None)
        if rp is not None and hasattr(rp, 'positionChanged'): rp.positionChanged.connect(self.heard)

    # -- the file
    def load(self, path):
        path = Path(path) if path else None
        if path == self.path: return
        self.path = path; self.screen.image = None; self.screen.note = ''; self.screen.update()
        if path is None:
            if self.player is not None: self.player.stop()
            self.timer.stop(); return
        try:
            from PySide6.QtMultimedia import QMediaPlayer, QVideoSink
        except ImportError:
            self.screen.note = tr('O vídeo não pode ser mostrado aqui.'); return
        source = path
        from .inline_player import needs_copy, copy_target
        if needs_copy(str(path)):
            copy = copy_target(str(path))
            if copy.is_file(): source = copy
            else: self.screen.note = tr('Este formato não toca aqui. O som e o texto continuam funcionando.'); self.screen.update(); return
        if self.player is None:
            self.player = QMediaPlayer(self); self.sink = QVideoSink(self); self.player.setVideoSink(self.sink)
            self.sink.videoFrameChanged.connect(self.frame)
        self.player.setSource(QUrl.fromLocalFile(str(source))); self.player.setPosition(int(self.target * 1000)); self.player.pause()
        self.timer.start()

    def frame(self, frame):
        if frame is None or not frame.isValid() or not self.isVisible(): return
        image = frame.toImage()
        if not image.isNull(): self.screen.image = image; self.screen.update()

    # -- in step with the review's sound
    def heard(self, seconds):
        self.target = float(seconds or 0); self.at = time.monotonic(); self.subtitle(self.target)

    def subtitle(self, seconds):
        project = getattr(self.page, 'project', None) or {}
        text = ''
        try:
            from . import transcription_project as data
            for row in (project.get('document') or {}).get('segments') or []:
                if row['start'] <= seconds < row['end']: text = data.text_for(project, row); break
        except Exception: text = ''
        if text != self.screen.subtitle: self.screen.subtitle = text; self.screen.update()

    def follow(self):
        if self.player is None or not self.isVisible(): return
        from PySide6.QtMultimedia import QMediaPlayer
        rp = getattr(self.page, 'review_player', None); playing = bool(getattr(rp, 'playing', False))
        state = self.player.playbackState(); here = self.player.position() / 1000.0
        goal = self.target + ((time.monotonic() - self.at) * float(getattr(rp, 'rate', 1.0) or 1.0) if playing else 0.0)
        self.screen.paused = not playing; self.screen.update()
        if playing:
            if abs(here - goal) > 0.35: self.player.setPosition(int(goal * 1000))
            if state != QMediaPlayer.PlaybackState.PlayingState: self.player.setPlaybackRate(float(getattr(rp, 'rate', 1.0) or 1.0)); self.player.play()
        else:
            if state == QMediaPlayer.PlaybackState.PlayingState: self.player.pause()
            if abs(here - goal) > 0.05: self.player.setPosition(int(goal * 1000))

    def toggle(self):
        rp = getattr(self.page, 'review_player', None)
        if rp is not None and hasattr(rp, 'toggle'): rp.toggle()

    def hideEvent(self, event):
        if self.player is not None: self.player.pause()
        super().hideEvent(event)
