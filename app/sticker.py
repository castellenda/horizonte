"""c040/c041/c042 (canvas "Figurinha com som — como fica no app", approved 01/12): a WhatsApp sticker from a video.

In the Baixar card, "Baixar como" gets a third choice, Figurinha. The panel under the card turns into this editor:
  - TRECHO: the 10 seconds of the sticker. The whole video is a timeline with a 10 s window to drag; the start can be
    typed (3:17). The preview always plays from where the window is, in a loop.
  - the preview: a light version of the video (360p, with sound) played straight from the site - nothing is
    downloaded to choose. On it, a square frame to drag; ZOOM makes the square smaller.
  - COMO CABE: Recortar quadrado (the square) or Encaixar inteiro (the whole picture inside the square, on a blurred
    copy of itself). SOM: the video's own sound, on or off.
"Criar figurinha" downloads only those 10 seconds (the clip download that already exists) and turns them into a
square 512x512 MP4 with sound - what WhatsApp's "Criar figurinha" takes to make a sticker with sound.
"""
import json
import math
import subprocess
import sys
import uuid
from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QProcess, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QFrame, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from . import motion as M
from .i18n import tr
from .theme import T

LENGTH = 5.0           # the longest sticker, in seconds (c044: WhatsApp takes video stickers of up to 5 s)
MIN_LENGTH = 1.0       # c041: a sticker can be shorter (1 to 5 s)
SIZE = 512             # WhatsApp stickers are 512 x 512
MIN_ZOOM, MAX_ZOOM = 100, 250


def guess_fps(catalog):
    """c045: the video's frame rate, from the analysis (the formats up to 720p, the most common rate)."""
    rates = {}
    for f in (catalog or {}).get('formats') or []:
        try: rate = float(f.get('fps') or 0); height = int(f.get('frame_height') or f.get('height') or 0)
        except (TypeError, ValueError): continue
        if 5 <= rate <= 120 and 0 < height <= 720: rates[round(rate, 3)] = rates.get(round(rate, 3), 0) + 1
    return max(rates, key=lambda r: (rates[r], r)) if rates else None


def mmss(value):
    value = max(0, int(value or 0)); hours, rest = divmod(value, 3600); minutes, seconds = divmod(rest, 60)
    return f'{hours}:{minutes:02}:{seconds:02}' if hours else f'{minutes}:{seconds:02}'


def timecode(value, fps=30.0):
    """c045 (as in Premiere): m:ss:ff - minutes, seconds and the frame inside the second (00 to fps-1);
    h:mm:ss:ff from an hour on."""
    fps = max(1, int(round(fps or 30)))
    frames = int(round(max(0.0, float(value or 0)) * fps)); whole, frame = divmod(frames, fps)
    return mmss(whole) + f':{frame:02d}'


def fine(value, fps=30.0):
    """c043 name, kept: now the timecode (c045)."""
    return timecode(value, fps)


def parse_fine(text, fps=30.0):
    """"3:17" (start of the second), "3:17:25" (frame 25), "1:03:17:25", "197", "3:17.4" -> seconds; None when it is
    not a time (or the frame is past the second's last one)."""
    import re
    fps = max(1, int(round(fps or 30)))
    text = (text or '').strip().replace(',', '.')
    if not re.fullmatch(r'\d{1,3}(:\d{1,2}){0,3}(\.\d{1,3})?', text): return None
    decimal = 0.0
    if '.' in text: text, d = text.split('.'); decimal = float('0.' + d)
    parts = [int(x) for x in text.split(':')]
    frame = 0
    if len(parts) >= 3:
        frame = parts[-1]; parts = parts[:-1]
        if frame >= fps or decimal: return None
    if len(parts) > 1 and any(n >= 60 for n in parts[1:]): return None
    total = 0
    for n in parts: total = total * 60 + n
    return float(total) + decimal + frame / fps


class Frame:
    """Where the square is, in fractions of the picture: centre (cx, cy) and zoom (1.0 = as tall as the picture)."""
    def __init__(self, cx=.5, cy=.5, zoom=1.4, fit=False):
        self.cx, self.cy, self.zoom, self.fit = cx, cy, zoom, fit

    def square(self, width, height):
        """(left, top, side) in pixels for a picture of width x height; always inside the picture."""
        side = min(width, height) / max(1.0, self.zoom)
        left = min(max(0.0, self.cx * width - side / 2), width - side)
        top = min(max(0.0, self.cy * height - side / 2), height - side)
        return left, top, side

    def crop_fractions(self, width, height):
        left, top, side = self.square(width, height)
        return left / width, top / height, side / width, side / height


def sticker_filter(frame, width, height):
    """The FFmpeg filter that makes the 512 x 512 picture from a width x height video."""
    if frame.fit:
        return ('[0:v]scale=512:512:force_original_aspect_ratio=increase,crop=512:512,boxblur=20:2,eq=brightness=-0.08[bg];'
                '[0:v]scale=512:512:force_original_aspect_ratio=decrease[fg];'
                '[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[v]')
    x, y, w, h = frame.crop_fractions(width, height)
    return (f'[0:v]crop=trunc(iw*{w:.5f}/2)*2:trunc(ih*{h:.5f}/2)*2:trunc(iw*{x:.5f}):trunc(ih*{y:.5f}),'
            f'scale=512:512:flags=lanczos,setsar=1,fps=30,format=yuv420p[v]')


def sticker_command(ffmpeg, source, target, frame, width, height, sound=True, encoder='h264_videotoolbox', length=None, offset=0.0):
    length = LENGTH if not length else min(LENGTH, max(MIN_LENGTH, float(length)))
    command = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y']
    # c046: on a whole video (X, TikTok, Reels) the offset can be long - jump near it first, then cut the exact frame
    early = max(0.0, float(offset or 0) - 3.0)
    if early > 0: command += ['-ss', f'{early:.3f}']
    command += ['-i', str(source)]
    if offset and offset - early > 0: command += ['-ss', f'{offset - early:.3f}']   # c043: the exact cut (re-encoded)
    command += ['-t', f'{length:.2f}',
               '-filter_complex', sticker_filter(frame, width, height), '-map', '[v]']
    if encoder == 'h264_videotoolbox': command += ['-c:v', 'h264_videotoolbox', '-b:v', '1600k', '-allow_sw', '1']
    elif encoder == 'libx264': command += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23']
    else: command += ['-c:v', 'mpeg4', '-q:v', '4']
    if sound: command += ['-map', '0:a?', '-c:a', 'aac', '-b:a', '128k', '-ac', '2']
    else: command += ['-an']
    return command + ['-movflags', '+faststart', str(target)]


def sticker_path(clip):
    """Next to the clip: "<title> (figurinha).mp4", never over an existing file."""
    clip = Path(clip); stem = clip.stem
    for number in range(1, 1000):
        name = f'{stem} (figurinha).mp4' if number == 1 else f'{stem} (figurinha {number}).mp4'
        candidate = clip.with_name(name)
        if not candidate.exists(): return candidate
    return clip.with_name(f'{stem} (figurinha {uuid.uuid4().hex[:6]}).mp4')


def probe_size(ffprobe, path):
    try:
        out = subprocess.run([ffprobe, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                              '-of', 'json', str(path)], capture_output=True, text=True, timeout=20)
        stream = (json.loads(out.stdout or '{}').get('streams') or [{}])[0]
        return int(stream.get('width') or 0), int(stream.get('height') or 0)
    except Exception:
        return 0, 0


class StickerMaker(QObject):
    """Turns the downloaded 10 s clip into the sticker, in the background (one encoder after another if one fails)."""
    done = Signal(str)
    failed = Signal(str)
    ENCODERS = ('h264_videotoolbox', 'libx264', 'mpeg4')

    def __init__(self, clip, frame, sound, parent=None, length=None, offset=0.0):
        super().__init__(parent); self.clip = Path(clip); self.frame = frame; self.sound = sound; self.length = length; self.offset = offset
        self.target = sticker_path(self.clip); self.process = None; self.tries = list(self.ENCODERS); self.error = ''

    def start(self):
        from .paths import media_tools
        try: self.ffmpeg, self.ffprobe = media_tools()
        except Exception as exc: self.failed.emit(str(exc)); return
        self.width, self.height = probe_size(self.ffprobe, self.clip)
        if not self.width or not self.height: self.width, self.height = 1920, 1080
        self.next()

    def next(self):
        if not self.tries: self.failed.emit(self.error or tr('Não foi possível criar a figurinha.')); return
        encoder = self.tries.pop(0)
        command = sticker_command(self.ffmpeg, self.clip, self.target, self.frame, self.width, self.height, self.sound, encoder, self.length, self.offset)
        self.process = QProcess(self); self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(lambda error: error == QProcess.ProcessError.FailedToStart and self.finished(-1))
        self.process.start(command[0], command[1:])

    def finished(self, code, *unused):
        process = self.process
        if process is None: return
        self.error = bytes(process.readAllStandardError()).decode('utf-8', 'replace').strip()[-400:]
        self.process = None; process.deleteLater()
        if code == 0 and self.target.is_file() and self.target.stat().st_size > 0:
            self.done.emit(str(self.target)); return
        try: self.target.unlink(missing_ok=True)
        except OSError: pass
        self.next()


class PreviewFetcher(QObject):
    """c041: a light, short local copy of the stretch around the window (worker 'preview_clip': yt-dlp + FFmpeg).
    c040 handed the player the site's address and YouTube answered 403; a local file always plays and loops cleanly."""
    found = Signal(str, float, float)
    failed = Signal(str)
    progress = Signal(int)   # c042: percent of the preview download (when the site tells the size)

    def __init__(self, url, a, b, target, parent=None, total=0):
        super().__init__(parent); self.url = url; self.a = a; self.b = b; self.target = str(target); self.total = total
        self.buffer = ''; self.process = None; self.path = None; self.answered = False

    def start(self):
        from .paths import data_dir, root
        jobs = data_dir() / 'jobs'; jobs.mkdir(parents=True, exist_ok=True)
        self.path = jobs / ('preview-' + uuid.uuid4().hex + '.json')
        self.path.write_text(json.dumps({'action': 'preview_clip', 'url': self.url, 'start': self.a, 'end': self.b,
                                         'target': self.target, 'total': self.total}), encoding='utf-8')
        self.process = QProcess(self); self.process.readyReadStandardOutput.connect(self.read); self.process.finished.connect(self.end)
        self.process.errorOccurred.connect(lambda error: error == QProcess.ProcessError.FailedToStart and self.end(-1))
        args = ['--worker', str(self.path)]
        if not getattr(sys, 'frozen', False): args.insert(0, str(root() / 'main.py'))
        self.process.start(sys.executable, args)

    def read(self):
        if self.process is None: return
        self.buffer += bytes(self.process.readAllStandardOutput()).decode('utf-8', 'replace')
        while '\n' in self.buffer:
            line, self.buffer = self.buffer.split('\n', 1)
            try: event = json.loads(line)
            except ValueError: continue
            if event.get('event') == 'preview_progress' and not self.answered:
                self.progress.emit(int(event.get('percent') or 0))
            elif event.get('event') == 'preview' and event.get('path') and not self.answered:
                self.answered = True; self.found.emit(event['path'], self.a, self.b)
            elif event.get('event') == 'error' and not self.answered:
                self.answered = True; self.failed.emit(event.get('message') or '')

    def end(self, *unused):
        if self.process is None: return
        self.read(); process = self.process; self.process = None; process.deleteLater()
        if self.path is not None: self.path.unlink(missing_ok=True)
        if not self.answered: self.answered = True; self.failed.emit('')

    def cancel(self):
        self.answered = True
        if self.process is not None: self.process.kill()


def preview_folder():
    from .paths import data_dir
    return data_dir() / 'sticker-preview'


def clear_previews(keep=None, spare=()):
    """Removes old preview files. `keep`: the file playing; `spare`: stems still being written (c046: the whole video
    that comes in the background while the quick stretch plays - its partial files must survive)."""
    folder = preview_folder()
    if not folder.is_dir(): return
    spare = [Path(stem).stem for stem in spare if stem]
    for item in folder.glob('*.mp4'):
        if keep and str(item) == str(keep): continue
        if any(item.name.startswith(stem) for stem in spare): continue
        try: item.unlink()
        except OSError: pass
    if keep is None:
        import shutil
        for item in folder.glob('thumbs-*'): shutil.rmtree(item, ignore_errors=True)


class Timeline(QWidget):
    """c045 (canvas "Figurinha — trecho em fita", approved 02/12; references: Netflix "Clip a Moment", YouTube and
    WhatsApp trimmers): the video as an enlarged film that runs under a still green window.

      - each second is PX points wide (the 5 s take about a third), so a frame is ~1.6 points: dragging slowly picks
        the frame, no key needed;
      - drag the film (not the window) to choose the moment; the window always comes back to the middle;
      - big green grips at the sides set the start and the end (1 to 5 s); the duration sits inside the window;
      - a needle above the film shows where the preview is while it plays; drag it and the preview stops on that
        exact frame (its label shows the timecode m:ss:ff);
      - a ruler of seconds under the film, and a thin map of the whole video (click to jump far)."""
    moved = Signal(float)
    PX = 48.0          # points per second of video on the film
    NEEDLE = 26; FILM = 64; TICKS = 18; MAP = 14   # the bands, top to bottom
    GRIP = 18

    def __init__(self, editor):
        super().__init__(); self.editor = editor; self.pixmap = None; self.grab = None; self.part = 'move'; self.anchor = None
        self.x0 = None; self.needle_at = None; self.thumbs = {}; self.glide = None; self.hover_edge = None
        self.grown = {'left': 0.0, 'right': 0.0}; self.grow_runs = {}
        self.setFixedHeight(self.NEEDLE + self.FILM + self.TICKS + self.MAP)
        self.setMouseTracking(True); self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setAccessibleName(tr('Trecho da figurinha: arraste o filme para escolher o momento, as pontas verdes para a duração e a agulha para ver um quadro'))

    # -- geometry
    def span(self): return max(LENGTH, self.editor.total)

    def home_x(self):
        return (self.width() - self.editor.length * self.PX) / 2

    def window_x(self):
        return self.home_x() if self.x0 is None else self.x0

    def x_of(self, seconds):
        """Where a time of the video is on the film."""
        return self.window_x() + (seconds - self.editor.start) * self.PX

    def seconds_at(self, x):
        return max(0.0, min(self.span(), self.editor.start + (x - self.window_x()) / self.PX))

    def film_rect(self): return QRectF(0, self.NEEDLE, self.width(), self.FILM)

    def map_rect(self): return QRectF(0, self.NEEDLE + self.FILM + self.TICKS + 3, self.width(), 6)

    def window_rect(self):
        return QRectF(self.window_x(), self.NEEDLE + 2, self.editor.length * self.PX, self.FILM - 4)

    def edge_at(self, x, y=None):
        if y is not None and not self.film_rect().contains(QPointF(x, y)): return None
        r = self.window_rect()
        if r.left() - 14 <= x <= r.left() + 10: return 'left'      # c046: the pill sits on the edge, the grab area stays wide
        if r.right() - 10 <= x <= r.right() + 14: return 'right'
        return None

    def needle_x(self):
        if self.needle_at is not None: return self.x_of(self.needle_at)
        at = self.editor.play_seconds()
        return None if at is None else self.x_of(self.editor.start + at)

    def needle_label(self):
        """c046: '▶ tocando' only while the preview plays; paused (or held), where it is in seconds and frames."""
        editor = self.editor
        if self.needle_at is not None: return editor.tc(self.needle_at)
        at = editor.play_seconds()
        if editor.playing and not editor.ended: return '▶ ' + tr('tocando')
        return editor.tc(editor.start + (at or 0.0))

    def head_rect(self):
        x = self.needle_x()
        return None if x is None else QRectF(x - 34, 0, 68, 20)

    # -- the film's pictures: one per second, from the light preview (c045), the cover until they come
    def set_thumbs(self, thumbs):
        self.thumbs = thumbs or {}; self.update()

    def tile(self, second):
        pm = self.thumbs.get(int(second))
        return pm if pm is not None else self.pixmap

    # -- painting
    def paintEvent(self, event):
        from .theme import T as theme
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        editor = self.editor; w = self.width(); film = self.film_rect()
        clip = QPainterPath(); clip.addRoundedRect(film, 10, 10)
        p.save(); p.setClipPath(clip); p.fillRect(film, QColor('#0E0F11'))
        first = int(math.floor(self.seconds_at(0))) - 1; last = int(math.ceil(self.seconds_at(w))) + 1
        for second in range(max(0, first), min(int(math.ceil(self.span())), last) + 1):
            x = self.x_of(second); rect = QRectF(x, film.top() + 6, self.PX, film.height() - 12)
            pm = self.tile(second)
            if pm is not None and not pm.isNull():
                p.save(); p.setClipRect(rect, Qt.ClipOperation.IntersectClip)
                ratio = pm.devicePixelRatio() or 1.0; pw, ph = pm.width() / ratio, pm.height() / ratio
                scale = rect.height() / max(1.0, ph); dw = pw * scale
                p.drawPixmap(QRectF(rect.center().x() - dw / 2, rect.top(), dw, rect.height()), pm, QRectF(pm.rect())); p.restore()
            else:
                p.fillRect(rect, QColor(theme('raised')).lighter(100 + (second % 3) * 8))
            p.fillRect(QRectF(x + self.PX - 1, rect.top(), 1, rect.height()), QColor(0, 0, 0, 90))
        r = self.window_rect()
        dim = QColor(10, 11, 12, 150)
        p.fillRect(QRectF(0, film.top(), max(0.0, r.left()), film.height()), dim)
        p.fillRect(QRectF(r.right(), film.top(), max(0.0, w - r.right()), film.height()), dim)
        p.restore()
        accent = QColor(theme('accent'))
        # the window: thin green frame; c046 (canvas "Figurinha — alças da fita", option C, approved 02/12): a white
        # pill on the middle of each side grows under the mouse and greys a little while held
        p.setPen(QPen(accent, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(r.adjusted(0, 1, 0, -1), 6, 6)
        held = self.grab[0] if self.grab and self.grab[0] in ('left', 'right') else None
        for side in ('left', 'right'):
            # c051 (user, 05/12): the pill grows smoothly (it jumped from 28 to 38 px)
            h = 28.0 + 10.0 * self.grown.get(side, 0.0); x = r.left() if side == 'left' else r.right()
            pill = QRectF(x - 4, r.center().y() - h / 2, 8, h)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 110)); p.drawRoundedRect(pill.translated(0, 1).adjusted(-1, -1, 1, 1), 5, 5)
            p.setPen(QPen(accent, 1.5)); p.setBrush(QColor('#D7DCDF') if side == held else QColor('#FFFFFF'))
            p.drawRoundedRect(pill, 4, 4)
        p.setPen(Qt.PenStyle.NoPen)
        # the duration inside the window
        font = QFont(self.font()); font.setPixelSize(11); font.setWeight(QFont.Weight.DemiBold); p.setFont(font)
        text = editor.length_text(); tw = p.fontMetrics().horizontalAdvance(text) + 14
        if tw + 8 < r.width():
            chip = QRectF(r.center().x() - tw / 2, r.bottom() - 24, tw, 19); path = QPainterPath(); path.addRoundedRect(chip, 6, 6)
            p.fillPath(path, QColor(17, 18, 20, 210)); p.setPen(QColor(255, 255, 255, 235)); p.drawText(chip, Qt.AlignmentFlag.AlignCenter, text)
        # the ruler: seconds (every 2 s on videos of an hour or more)
        small = QFont(self.font()); small.setPixelSize(10); p.setFont(small); p.setPen(QColor(255, 255, 255, 105))
        step = 2 if self.span() >= 3600 else 1; top = film.bottom() + 3
        for second in range(max(0, first - first % step), min(int(self.span()), last) + 1, step):
            x = self.x_of(second)
            if x < 14 or x > w - 14: continue
            fade = min(1.0, min(x, w - x) / 40.0)
            c = QColor(255, 255, 255, int(105 * fade)); p.setPen(c)
            p.drawText(QRectF(x - 30, top, 60, 14), Qt.AlignmentFlag.AlignCenter, mmss(second))
        # the map of the whole video
        m = self.map_rect(); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, 22)); p.drawRoundedRect(m, 3, 3)
        mx = m.left() + editor.start / max(1.0, self.span()) * m.width()
        p.setBrush(accent); p.drawRoundedRect(QRectF(mx - 2, m.top() - 2, 4, m.height() + 4), 2, 2)
        # the needle
        x = self.needle_x()
        if x is not None and -40 < x < w + 40:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 90)); p.drawRect(QRectF(x - 1.5, 22, 3, film.bottom() - 22 + 2))
            p.setBrush(QColor('#FFFFFF')); p.drawRect(QRectF(x - 1, 22, 2, film.bottom() - 22 + 2))
            head = self.head_rect(); path = QPainterPath(); path.addRoundedRect(head, 6, 6)
            tip = QPainterPath(); tip.moveTo(x - 5, head.bottom() - .5); tip.lineTo(x + 5, head.bottom() - .5); tip.lineTo(x, head.bottom() + 5); tip.closeSubpath()
            p.fillPath(path.united(tip), QColor('#FFFFFF'))
            label = QFont(self.font()); label.setPixelSize(11); label.setWeight(QFont.Weight.Bold); p.setFont(label)
            p.setPen(QColor('#0E0F11'))
            p.drawText(head, Qt.AlignmentFlag.AlignCenter, self.needle_label())

    # -- mouse
    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton: return
        self.editor.setFocus(Qt.FocusReason.MouseFocusReason)   # ← / → then move what was held, one frame
        pos = event.position(); x, y = pos.x(), pos.y(); editor = self.editor; self.anchor = None
        self.stop_glide()
        head = self.head_rect()
        if head is not None and head.adjusted(-6, -2, 6, 6).contains(pos) or (y < self.NEEDLE and self.needle_x() is not None and abs(x - self.needle_x()) < 40):
            self.grab = ('needle',); self.part = 'move'; self.drag(x, event.modifiers()); return
        if self.map_rect().adjusted(0, -6, 0, 6).contains(pos):
            self.grab = ('map',); self.drag(x, event.modifiers()); return
        edge = self.edge_at(x, y)
        if edge:
            self.grab = (edge, x, editor.start, editor.length, self.window_x()); self.part = edge; self.grow_pills()
        else:
            self.grab = ('film', x, editor.start); self.part = 'move'; self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self.x0 = self.window_x()

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self.grab is None:
            edge = self.edge_at(pos.x(), pos.y())
            if edge != self.hover_edge: self.hover_edge = edge; self.grow_pills()
            if edge: self.setCursor(Qt.CursorShape.SizeHorCursor)
            elif pos.y() < self.NEEDLE or self.map_rect().adjusted(0, -6, 0, 6).contains(pos): self.setCursor(Qt.CursorShape.PointingHandCursor)
            else: self.setCursor(Qt.CursorShape.OpenHandCursor)
            return
        self.drag(pos.x(), event.modifiers())

    def mouseReleaseEvent(self, event):
        grab = self.grab; self.grab = None; self.anchor = None; self.setCursor(Qt.CursorShape.OpenHandCursor)
        if grab is None: return
        self.grow_pills()   # c046: a held pill lets go (c051: smoothly)
        if grab[0] == 'needle': return   # the preview stays on that frame (play resumes it)
        self.come_home(); self.editor.settled()

    def leaveEvent(self, event):
        if self.hover_edge is not None: self.hover_edge = None; self.grow_pills()
        super().leaveEvent(event)

    def grow_pills(self):
        """c051: each pill eases to its size - big under the mouse or held, small otherwise (140 ms)."""
        from PySide6.QtCore import QVariantAnimation
        held = self.grab[0] if self.grab and self.grab[0] in ('left', 'right') else None
        for side in ('left', 'right'):
            target = 1.0 if side in (held, self.hover_edge) else 0.0
            run = self.grow_runs.get(side)
            if run is not None and run.endValue() == target: continue
            if run is not None: run.stop()
            if self.grown[side] == target: continue
            from .chat_widgets import calm
            if calm(): self.grown[side] = target; continue
            run = QVariantAnimation(self); run.setDuration(M.QUICK); run.setStartValue(self.grown[side]); run.setEndValue(target)
            run.setEasingCurve(M.smooth())
            run.valueChanged.connect(lambda v, side=side: (self.grown.__setitem__(side, float(v)), self.update()))
            self.grow_runs[side] = run; run.start()
        self.update()

    def come_home(self):
        """After an edge was pulled, the window glides back to the middle (the film moves with it)."""
        start = self.window_x(); target = self.home_x()
        if abs(start - target) < .5: self.x0 = None; self.update(); return
        from .chat_widgets import animate
        def step(t): self.x0 = start + (target - start) * t; self.update()
        def done(): self.x0 = None; self.glide = None; self.update()
        self.glide = animate(self, M.FAST, step, M.smooth(), done=done)

    def stop_glide(self):
        if self.glide is not None:
            try: self.glide.stop()
            except Exception: pass
            self.glide = None

    def slow(self, x, modifiers):
        """With ⌥ (Alt) the mouse moves ten times slower (kept from c043; not advertised)."""
        if not modifiers & Qt.KeyboardModifier.AltModifier: self.anchor = None; return x
        if self.anchor is None: self.anchor = (x, x)
        x0, base = self.anchor
        return base + (x - x0) / 10.0

    def drag(self, x, modifiers=Qt.KeyboardModifier.NoModifier):
        editor = self.editor; grab = self.grab; kind = grab[0] if isinstance(grab, tuple) else grab
        if kind == 'needle':
            t = editor.snap(self.seconds_at(self.slow(x, modifiers)))
            self.needle_at = t; editor.hold_at(t); self.update(); return
        if kind == 'map':
            m = self.map_rect(); t = (x - m.left()) / max(1.0, m.width()) * self.span()
            editor.set_start(editor.snap(t - editor.length / 2), seek=False, exact=True); editor.peek(editor.start); self.update(); return
        x = self.slow(x, modifiers)
        if kind == 'film':
            _, x0, a0 = grab
            editor.set_start(editor.snap(a0 - (x - x0) / self.PX), seek=False, exact=True); editor.peek(editor.start)
        elif kind == 'left':
            _, x0, a0, l0, w0 = grab; end = a0 + l0
            start = max(0.0, min(a0 + (x - x0) / self.PX, end - MIN_LENGTH), end - LENGTH)
            start = editor.snap(start); editor.set_range(start, end, exact=True)
            self.x0 = w0 + (editor.start - a0) * self.PX; editor.peek(editor.start)
        elif kind == 'right':
            _, x0, a0, l0, w0 = grab
            end = max(a0 + MIN_LENGTH, min(a0 + l0 + (x - x0) / self.PX, a0 + LENGTH))
            if editor.total: end = min(editor.total, end)
            editor.set_range(a0, editor.snap(end), exact=True); self.x0 = w0; editor.peek(editor.end())
        self.update()


class Stage(QWidget):
    """The preview (16:9) with the square frame on it. Drag the square to choose the part of the picture.
    c042 (canvas "Figurinha — prévia com controle", approved 02/12): while the preview is being prepared the picture is
    dimmed with a ring (filling with the download, then turning) and "Preparando a prévia"; it only goes away when the
    video really moves. With Repetir off, the end shows "↺ Tocar de novo"."""
    def __init__(self, editor):
        super().__init__(); self.editor = editor; self.image = None; self.poster = None; self.note = ''; self.grab_at = None
        self.hover = False; self.setMouseTracking(True); self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setAccessibleName(tr('Prévia da figurinha: arraste o quadrado para enquadrar'))
        self.side_hover = None; self.side_grab = None   # c046: a side of the square held to resize it

    def heightForWidth(self, width): return int(width * 9 / 16)
    def hasHeightForWidth(self): return True

    def resizeEvent(self, event):
        super().resizeEvent(event); wanted = int(self.width() * 9 / 16)
        if self.height() != wanted: self.setFixedHeight(max(120, wanted))
        controls = getattr(self.editor, 'controls', None)
        if controls is not None: controls.place()   # (option B only)

    def picture_rect(self):
        r = QRectF(self.rect()); source = self.image if self.image is not None else self.poster
        if source is None: return r
        iw, ih = source.width(), source.height(); scale = min(r.width() / max(1, iw), r.height() / max(1, ih))
        return QRectF(r.center().x() - iw * scale / 2, r.center().y() - ih * scale / 2, iw * scale, ih * scale)

    def square_rect(self):
        pic = self.picture_rect(); left, top, side = self.editor.frame.square(pic.width(), pic.height())
        return QRectF(pic.left() + left, pic.top() + top, side, side)

    def side_at(self, pos):
        """c046 (user, 02/12): the square is resized by its corners - the green arms - never by its sides. Which
        corner is under the mouse: 'tl', 'tr', 'bl', 'br' or None."""
        if self.editor.frame.fit or self.editor.preparing: return None
        sq = self.square_rect(); reach = max(12.0, min(18.0, sq.width() / 4))
        for name, corner in (('tl', sq.topLeft()), ('tr', sq.topRight()), ('bl', sq.bottomLeft()), ('br', sq.bottomRight())):
            if abs(pos.x() - corner.x()) <= reach and abs(pos.y() - corner.y()) <= reach: return name
        return None

    def corner_cursor(self, corner):
        if corner in ('tl', 'br'): return Qt.CursorShape.SizeFDiagCursor
        if corner in ('tr', 'bl'): return Qt.CursorShape.SizeBDiagCursor
        return Qt.CursorShape.OpenHandCursor if not self.editor.frame.fit else Qt.CursorShape.ArrowCursor

    def again_rect(self):
        return QRectF(self.width() / 2 - 78, self.height() / 2 - 18, 156, 36)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(self.rect()); clip = QPainterPath(); clip.addRoundedRect(r, 10, 10); p.setClipPath(clip)
        p.fillRect(r, QColor('#000000')); pic = self.picture_rect(); editor = self.editor
        if self.image is not None: p.drawImage(pic, self.image)
        elif self.poster is not None: p.drawPixmap(pic.toRect(), self.poster)
        font = QFont(self.font()); font.setPixelSize(11); font.setWeight(QFont.Weight.DemiBold); p.setFont(font)

        def chip(text, x, y, bottom=False):
            metrics = p.fontMetrics(); width = metrics.horizontalAdvance(text) + 18; height = 22
            box = QRectF(x, (y - height) if bottom else y, width, height); path = QPainterPath(); path.addRoundedRect(box, 7, 7)
            p.fillPath(path, QColor(17, 18, 20, 190)); p.setPen(QColor(255, 255, 255, 215)); p.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

        if editor.preparing:
            p.fillRect(r, QColor(8, 9, 10, 165))
            cx, cy = r.center().x(), r.center().y() - 22; ring = QRectF(cx - 21, cy - 21, 42, 42)
            p.setPen(QPen(QColor(255, 255, 255, 36), 4)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(ring)
            p.setPen(QPen(QColor(T('accent')), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            if editor.prep_percent is None: p.drawArc(ring, int(-editor.spin_angle * 16), int(-100 * 16))
            else: p.drawArc(ring, 90 * 16, int(-max(4, editor.prep_percent) / 100 * 360 * 16))
            title = QFont(self.font()); title.setPixelSize(14); title.setWeight(QFont.Weight.DemiBold); p.setFont(title)
            p.setPen(QColor(255, 255, 255, 235)); p.drawText(QRectF(0, cy + 30, r.width(), 20), Qt.AlignmentFlag.AlignCenter, tr('Preparando a prévia'))
            small = QFont(self.font()); small.setPixelSize(12); p.setFont(small); p.setPen(QColor(255, 255, 255, 150))
            if editor.fetcher is None: sub = tr('quase lá…')   # the file is here; the video is starting
            else: sub = tr('Baixando uma versão leve') + (f' · {editor.prep_percent}%' if editor.prep_percent is not None else '…')
            p.drawText(QRectF(0, cy + 52, r.width(), 18), Qt.AlignmentFlag.AlignCenter, sub)
            if editor.whole_video:
                tiny = QFont(self.font()); tiny.setPixelSize(11); p.setFont(tiny); p.setPen(QColor(255, 255, 255, 100))
                note = (tr('Primeiro só este pedaço; o vídeo todo chega por trás.') if editor.whole_fetcher is not None
                        else tr('Só uma vez por vídeo — depois, mudar o trecho é instantâneo.'))
                p.drawText(QRectF(0, cy + 72, r.width(), 18), Qt.AlignmentFlag.AlignCenter, note)
            return
        frame = editor.frame
        if frame.fit:
            p.setPen(QPen(QColor(T('accent')), 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 9, 9)
        else:
            sq = self.square_rect(); outside = QPainterPath(); outside.addRect(r); hole = QPainterPath(); hole.addRoundedRect(sq, 8, 8)
            p.fillPath(outside.subtracted(hole), QColor(10, 11, 12, 158))
            if self.hover or self.grab_at is not None:
                p.setPen(QPen(QColor(255, 255, 255, 34), 1))
                for k in (1, 2):
                    p.drawLine(QPointF(sq.left() + sq.width() * k / 3, sq.top()), QPointF(sq.left() + sq.width() * k / 3, sq.bottom()))
                    p.drawLine(QPointF(sq.left(), sq.top() + sq.height() * k / 3), QPointF(sq.right(), sq.top() + sq.height() * k / 3))
            p.setPen(QPen(QColor(T('accent')), 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(sq, 8, 8)
            p.setPen(QPen(QColor(T('accent')), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)); arm = min(14.0, sq.width() / 4)
            for (x, y, dx, dy) in ((sq.left(), sq.top(), 1, 1), (sq.right(), sq.top(), -1, 1), (sq.left(), sq.bottom(), 1, -1), (sq.right(), sq.bottom(), -1, -1)):
                p.drawLine(QPointF(x, y + dy * arm), QPointF(x, y)); p.drawLine(QPointF(x, y), QPointF(x + dx * arm, y))
            corner = self.side_grab[0] if self.side_grab else self.side_hover
            if corner:   # c046: the held (or pointed) corner, a little darker
                x, y = (sq.left() if corner[1] == 'l' else sq.right()), (sq.top() if corner[0] == 't' else sq.bottom())
                dx, dy = (1 if corner[1] == 'l' else -1), (1 if corner[0] == 't' else -1)
                dark = QColor(T('accent')).darker(150 if self.side_grab else 125)
                p.setPen(QPen(dark, 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(x, y + dy * arm), QPointF(x, y)); p.drawLine(QPointF(x, y), QPointF(x + dx * arm, y))
        p.setFont(font)
        chip(editor.source_note(), 10, 10)
        # c046: the badge at the foot gave way to the player inside the preview (its clock says the same)
        if editor.ended:
            box = self.again_rect(); path = QPainterPath(); path.addRoundedRect(box, 18, 18)
            p.fillPath(path, QColor(17, 18, 20, 210)); p.setPen(QPen(QColor(255, 255, 255, 40), 1)); p.drawPath(path)
            big = QFont(self.font()); big.setPixelSize(13); big.setWeight(QFont.Weight.DemiBold); p.setFont(big)
            p.setPen(QColor(255, 255, 255, 235)); p.drawText(box, Qt.AlignmentFlag.AlignCenter, '↺  ' + tr('Tocar de novo'))
        if self.note:
            p.setPen(QColor(255, 255, 255, 190)); p.drawText(r.adjusted(20, 0, -20, 0), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.note)

    def enterEvent(self, event): self.hover = True; self.update(); self.editor.controls and self.editor.controls.refresh(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.side_hover = None; self.update(); self.editor.controls and self.editor.controls.refresh(); super().leaveEvent(event)

    def mousePressEvent(self, event):
        self.editor.setFocus(Qt.FocusReason.MouseFocusReason)   # so the space bar plays and pauses
        if event.button() != Qt.MouseButton.LeftButton: return
        pos = event.position()
        if self.editor.ended and self.again_rect().contains(pos): self.editor.toggle(); return
        if self.editor.frame.fit or self.editor.preparing: return
        corner = self.side_at(pos)
        if corner:
            sq = self.square_rect()
            anchor = QPointF(sq.right() if corner[1] == 'l' else sq.left(), sq.bottom() if corner[0] == 't' else sq.top())
            self.side_grab = (corner, anchor); self.update(); return
        sq = self.square_rect()
        if not sq.contains(pos):   # a click outside moves the square there
            pic = self.picture_rect(); self.editor.move_square((pos.x() - pic.left()) / max(1, pic.width()), (pos.y() - pic.top()) / max(1, pic.height()))
        self.grab_at = (pos, self.editor.frame.cx, self.editor.frame.cy); self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self.side_grab is not None:
            # the opposite corner stays put; the square follows the mouse and the zoom rail follows the square
            corner, anchor = self.side_grab; pic = self.picture_rect(); short = min(pic.width(), pic.height())
            want = max(abs(pos.x() - anchor.x()), abs(pos.y() - anchor.y()))
            side = max(short / (MAX_ZOOM / 100), min(short, want))
            self.editor.zoom.setValue(int(round(short / side * 100)))
            side = min(pic.width(), pic.height()) / max(1.0, self.editor.frame.zoom)   # what the zoom allows
            cx = anchor.x() + (-side / 2 if corner[1] == 'l' else side / 2); cy = anchor.y() + (-side / 2 if corner[0] == 't' else side / 2)
            self.editor.move_square((cx - pic.left()) / max(1, pic.width()), (cy - pic.top()) / max(1, pic.height()))
            return
        if self.grab_at is None:
            corner = self.side_at(pos)
            if corner != self.side_hover:
                self.side_hover = corner; self.update(); self.setCursor(self.corner_cursor(corner))
            return
        start, cx, cy = self.grab_at; pic = self.picture_rect(); pos = event.position()
        self.editor.move_square(cx + (pos.x() - start.x()) / max(1, pic.width()), cy + (pos.y() - start.y()) / max(1, pic.height()))

    def mouseReleaseEvent(self, event):
        self.grab_at = None; self.side_grab = None; self.update()
        corner = self.side_at(event.position()); self.side_hover = corner; self.setCursor(self.corner_cursor(corner))


class Controls(QWidget):
    """c046: the player over the foot of the preview (option B): progress line, play/pause, back to the start, the
    timecode and Repetir. Shown while the mouse is over the preview, while paused and at the end; fades otherwise.
    Clicks on the shade itself fall through to the preview (the square can still be dragged there)."""
    H = 62

    def __init__(self, editor, stage):
        super().__init__(stage); self.editor = editor; self.stage = stage; self.shown = True; self.fade = None
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        self.effect = QGraphicsOpacityEffect(self); self.effect.setOpacity(1.0); self.setGraphicsEffect(self.effect)
        box = QVBoxLayout(self); box.setContentsMargins(8, 14, 8, 4); box.setSpacing(0)
        box.addWidget(editor.track)
        row = QHBoxLayout(); row.setSpacing(2); row.setContentsMargins(0, 0, 2, 0)
        row.addWidget(editor.play_button); row.addWidget(editor.start_button); row.addSpacing(6); row.addWidget(editor.clock)
        row.addStretch(1); row.addWidget(editor.repeat_button); box.addLayout(row)
        editor.clock.setStyleSheet("color: rgba(255,255,255,.92); font-family: 'JetBrains Mono','SF Mono',Menlo,monospace; font-size: 12px; background: transparent;")
        self.place()

    def place(self):
        self.setGeometry(0, self.stage.height() - self.H, self.stage.width(), self.H); self.raise_()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(self.rect())
        shade = QLinearGradient(0, 0, 0, r.height()); shade.setColorAt(0, QColor(0, 0, 0, 0)); shade.setColorAt(1, QColor(0, 0, 0, 190))
        path = QPainterPath(); path.addRoundedRect(r.adjusted(0, -12, 0, 0), 10, 10); p.setClipRect(r); p.fillPath(path, shade)

    def wanted(self):
        e = self.editor
        return bool(self.stage.hover or not e.playing or e.ended or self.underMouse() or e.track.held)

    def refresh(self):
        show = self.wanted()
        if show == self.shown: return
        self.shown = show
        from PySide6.QtCore import QPropertyAnimation
        if self.fade is not None: self.fade.stop()
        self.fade = QPropertyAnimation(self.effect, b'opacity', self)
        self.fade.setDuration(160 if show else 260); self.fade.setStartValue(self.effect.opacity()); self.fade.setEndValue(1.0 if show else 0.0)
        self.fade.start()


class Icon(QAbstractButton):
    """A small, quiet icon button (play/pause, back to start, repeat, +/−) - c042."""
    def __init__(self, kind, tip, size=28, main=False):
        super().__init__(); self.kind = kind; self.main = main; self.on = False; self.hover = False; self.over = False; self.round = False
        self.setFixedSize(size, size); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setToolTip(tip); self.setAccessibleName(tip)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def enterEvent(self, event): self.hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.update(); super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(self.rect())
        if self.round:   # c046 (option A): the round green play, as in the transcription's player
            fill = QColor(T('accent')).lighter(112) if self.hover else QColor(T('accent'))
            if not self.isEnabled(): fill.setAlpha(110)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(fill); p.drawEllipse(r.adjusted(1, 1, -1, -1))
            color = QColor('#05261A')
        else:
            if self.main or self.hover:
                path = QPainterPath(); path.addRoundedRect(r, 8, 8)
                p.fillPath(path, QColor(255, 255, 255, (30 if self.hover else 18)))
            color = QColor(T('accent')) if self.on else QColor(255, 255, 255, 235 if (self.main or self.hover or self.over) else 140)
            if not self.isEnabled(): color.setAlpha(70)
        c = r.center(); p.setPen(Qt.PenStyle.NoPen); p.setBrush(color)
        if self.kind == 'play':
            path = QPainterPath(); path.moveTo(c.x() - 3.5, c.y() - 5.5); path.lineTo(c.x() + 5.5, c.y()); path.lineTo(c.x() - 3.5, c.y() + 5.5); path.closeSubpath(); p.drawPath(path)
        elif self.kind == 'pause':
            p.drawRoundedRect(QRectF(c.x() - 4.5, c.y() - 5.5, 3.2, 11), 1, 1); p.drawRoundedRect(QRectF(c.x() + 1.3, c.y() - 5.5, 3.2, 11), 1, 1)
        elif self.kind == 'spin':
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(255, 255, 255, 50), 2)); p.drawEllipse(c, 6, 6)
            p.setPen(QPen(QColor(255, 255, 255, 220), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(QRectF(c.x() - 6, c.y() - 6, 12, 12), int(-getattr(self, 'angle', 0) * 16), -90 * 16)
        elif self.kind in ('back', 'forward'):   # c043: one frame
            d = -1 if self.kind == 'back' else 1
            p.drawRoundedRect(QRectF(c.x() + (3 if d < 0 else -5), c.y() - 5, 2, 10), 1, 1)
            path = QPainterPath(); path.moveTo(c.x() + 1.5 * d, c.y() - 4.5 * 1); path.lineTo(c.x() - 3.5 * d, c.y()); path.lineTo(c.x() + 1.5 * d, c.y() + 4.5)
            path.closeSubpath(); p.drawPath(path)
        elif self.kind == 'start':
            p.drawRoundedRect(QRectF(c.x() - 5, c.y() - 5, 2, 10), 1, 1)
            path = QPainterPath(); path.moveTo(c.x() + 5, c.y() - 5); path.lineTo(c.x() - 2, c.y()); path.lineTo(c.x() + 5, c.y() + 5); path.closeSubpath(); p.drawPath(path)
        elif self.kind in ('sound', 'muted'):   # c046: the preview's sound
            body = QPainterPath(); body.moveTo(c.x() - 7, c.y() - 2.5); body.lineTo(c.x() - 4, c.y() - 2.5); body.lineTo(c.x() - .5, c.y() - 6)
            body.lineTo(c.x() - .5, c.y() + 6); body.lineTo(c.x() - 4, c.y() + 2.5); body.lineTo(c.x() - 7, c.y() + 2.5); body.closeSubpath(); p.drawPath(body)
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(color, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            if self.kind == 'sound':
                p.drawArc(QRectF(c.x() - 3.5, c.y() - 4, 6, 8), -60 * 16, 120 * 16); p.drawArc(QRectF(c.x() - 3.5, c.y() - 7, 10, 14), -60 * 16, 120 * 16)
            else:
                p.drawLine(QPointF(c.x() + 2.5, c.y() - 3), QPointF(c.x() + 7.5, c.y() + 3)); p.drawLine(QPointF(c.x() + 7.5, c.y() - 3), QPointF(c.x() + 2.5, c.y() + 3))
        elif self.kind == 'repeat':
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            x, y = c.x() - 8, c.y() - 8
            top = QPainterPath(); top.moveTo(x + 3, y + 7); top.lineTo(x + 3, y + 6); top.quadTo(x + 3, y + 4, x + 5, y + 4); top.lineTo(x + 13, y + 4); p.drawPath(top)
            p.drawPolyline([QPointF(x + 11, y + 2), QPointF(x + 13, y + 4), QPointF(x + 11, y + 6)])
            low = QPainterPath(); low.moveTo(x + 13, y + 9); low.lineTo(x + 13, y + 10); low.quadTo(x + 13, y + 12, x + 11, y + 12); low.lineTo(x + 3, y + 12); p.drawPath(low)
            p.drawPolyline([QPointF(x + 5, y + 14), QPointF(x + 3, y + 12), QPointF(x + 5, y + 10)])
        else:   # '+' / '-'
            p.drawRoundedRect(QRectF(c.x() - 5, c.y() - .9, 10, 1.8), .9, .9)
            if self.kind == '+': p.drawRoundedRect(QRectF(c.x() - .9, c.y() - 5, 1.8, 10), .9, .9)


class Track(QWidget):
    """A thin line: horizontal for the stretch (where the preview is), vertical for the zoom. Drag to set."""
    def __init__(self, editor, vertical=False, thin=False):
        super().__init__(); self.editor = editor; self.vertical = vertical; self.thin = thin; self.value = 0.0; self.hover = False; self.held = False
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setMouseTracking(True)
        if vertical: self.setFixedWidth(22); self.setMinimumHeight(60)
        else: self.setFixedHeight(14 if thin else 20)

    def enterEvent(self, event): self.hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.update(); super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        v = max(0.0, min(1.0, self.value)); w, h = self.width(), self.height()
        if self.vertical:
            p.setBrush(QColor(255, 255, 255, 30)); p.drawRoundedRect(QRectF(w / 2 - 1.5, 6, 3, h - 12), 1.5, 1.5)
            y = 6 + (1 - v) * (h - 12); p.setBrush(QColor(255, 255, 255, 105)); p.drawRoundedRect(QRectF(w / 2 - 1.5, y, 3, h - 6 - y), 1.5, 1.5)
            p.setBrush(QColor(255, 255, 255)); p.drawEllipse(QPointF(w / 2, y), 6, 6)
        elif self.thin:   # c046: the progress line inside the preview - white on white
            p.setBrush(QColor(255, 255, 255, 64)); p.drawRoundedRect(QRectF(6, h / 2 - 1.5, w - 12, 3), 1.5, 1.5)
            x = 6 + v * (w - 12); p.setBrush(QColor(255, 255, 255)); p.drawRoundedRect(QRectF(6, h / 2 - 1.5, x - 6, 3), 1.5, 1.5)
            if self.hover or self.held or not self.editor.playing: p.drawEllipse(QPointF(x, h / 2), 5, 5)
        else:
            p.setBrush(QColor(255, 255, 255, 30)); p.drawRoundedRect(QRectF(6, h / 2 - 1.5, w - 12, 3), 1.5, 1.5)
            x = 6 + v * (w - 12); p.setBrush(QColor(T('accent'))); p.drawRoundedRect(QRectF(6, h / 2 - 1.5, x - 6, 3), 1.5, 1.5)
            if self.hover or self.held or not self.editor.playing:
                p.setBrush(QColor(255, 255, 255)); p.drawEllipse(QPointF(x, h / 2), 6, 6)

    def at(self, event):
        pos = event.position()
        if self.vertical: return 1 - (pos.y() - 6) / max(1, self.height() - 12)
        return (pos.x() - 6) / max(1, self.width() - 12)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton: self.held = True; self.moved(self.at(event))

    def mouseMoveEvent(self, event):
        if self.held: self.moved(self.at(event))

    def mouseReleaseEvent(self, event): self.held = False; self.update()

    def moved(self, value):
        value = max(0.0, min(1.0, value)); self.value = value; self.update()
        if self.vertical: self.editor.zoom.setValue(int(MIN_ZOOM + value * (MAX_ZOOM - MIN_ZOOM)))
        else: self.editor.scrub(value)


class StickerEditor(QFrame):
    """The panel under the video card when "Baixar como" is Figurinha."""
    changed = Signal()

    def __init__(self, width):
        super().__init__(); self.setObjectName('chatCard'); self.setFixedWidth(width); self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.total = 0.0; self.start = 0.0; self.length = LENGTH; self.frame = Frame(.5, .45, 1.4); self.sound = True
        self.url = ''; self.chunk = None; self.fetcher = None; self.failed_note = ''
        self.whole_fetcher = None; self.whole_path = None   # c046: the whole video, fetched in the background
        self.on_duration = None   # c046: told when the preview reveals a duration the site did not give
        self.player = None; self.sink = None; self.audio = None
        # c042: what the preview is doing
        self.preparing = False; self.prep_percent = None; self.spin_angle = 0.0; self.whole_video = False; self.wait_from = None
        self.playing = False; self.repeat = True; self.ended = False   # c053 (user, 05/12): the preview waits for play
        box = QVBoxLayout(self); box.setContentsMargins(14, 12, 14, 14); box.setSpacing(10)
        head = QHBoxLayout(); head.setSpacing(10)
        title = QLabel(tr('Trecho').upper()); title.setObjectName('capsLabel'); head.addWidget(title)
        from .chat_download import TimeField
        editor = self
        class FineField(TimeField):   # c043: also takes tenths (3:17.4); c045: and frames (3:17:25)
            def done(self): self.apply(parse_fine(self.text(), editor.fps()))
        self.start_field = FineField(self.typed); self.start_field.setFixedWidth(84); self.start_field.setToolTip(tr('Clique e digite onde a figurinha começa (ex.: 3:17)'))
        head.addWidget(self.start_field)
        dash = QLabel('–'); dash.setObjectName('replyMuted'); head.addWidget(dash)
        # c041: the end can be typed too - the sticker is 1 to 10 seconds long
        self.end_field = FineField(self.typed_end); self.end_field.setFixedWidth(84); self.end_field.setToolTip(tr('Clique e digite onde a figurinha termina (até 5 s depois do início)'))
        head.addWidget(self.end_field)
        self.length_pill = QLabel(''); self.length_pill.setObjectName('softPill'); head.addWidget(self.length_pill)
        self.length_pill.hide()   # c045: the duration is inside the window on the film
        head.addStretch(1)
        self.warning = QLabel(tr('Use minutos:segundos, ex. 3:17')); self.warning.setObjectName('stickerWarning'); self.warning.hide(); head.addWidget(self.warning)
        box.addLayout(head)
        self.video_fps = None   # c045: the video's frame rate (from the analysis or the preview), for the timecode
        self.timeline = Timeline(self); box.addWidget(self.timeline)
        ends = QHBoxLayout(); ends.setContentsMargins(2, 0, 2, 0)
        self.zero = QLabel('0:00'); self.zero.setObjectName('monoTick'); ends.addWidget(self.zero); ends.addStretch(1)
        self.ends_hint = QLabel(tr('vídeo todo · clique para pular')); self.ends_hint.setObjectName('monoTick'); ends.addWidget(self.ends_hint); ends.addStretch(1)
        self.full = QLabel('0:00'); self.full.setObjectName('monoTick'); ends.addWidget(self.full); box.addLayout(ends)
        # c042: the preview with the zoom standing at its right; the player in a thin line under it
        row = QHBoxLayout(); row.setSpacing(8); row.setContentsMargins(0, 0, 0, 0)
        self.stage = Stage(self); row.addWidget(self.stage, 1)
        rail = QVBoxLayout(); rail.setSpacing(2); rail.setContentsMargins(0, 0, 0, 0)
        self.zoom = QSlider(Qt.Orientation.Vertical); self.zoom.setRange(MIN_ZOOM, MAX_ZOOM); self.zoom.hide()   # the value; the Track draws it
        self.zoom.setValue(int(self.frame.zoom * 100)); self.zoom.setAccessibleName(tr('Zoom da figurinha'))
        self.zoom.valueChanged.connect(self.set_zoom)
        self.zoom_in = Icon('+', tr('Mais zoom'), 26); self.zoom_in.clicked.connect(lambda: self.zoom.setValue(self.zoom.value() + 15))
        self.zoom_track = Track(self, vertical=True); self.zoom_track.setToolTip(tr('Zoom'))
        self.zoom_track.value = (self.zoom.value() - MIN_ZOOM) / (MAX_ZOOM - MIN_ZOOM)
        self.zoom_out = Icon('-', tr('Menos zoom'), 26); self.zoom_out.clicked.connect(lambda: self.zoom.setValue(self.zoom.value() - 15))
        rail.addWidget(self.zoom_in, 0, Qt.AlignmentFlag.AlignHCenter); rail.addWidget(self.zoom_track, 1, Qt.AlignmentFlag.AlignHCenter)
        rail.addWidget(self.zoom_out, 0, Qt.AlignmentFlag.AlignHCenter)
        row.addLayout(rail); box.addLayout(row)
        # c046 (canvas "Figurinha — player", option A, chosen 02/12 - replaces B): the player under the preview, like
        # the transcription's: round green play, thin dividers, quiet icons, the stretch line, the video's timecode,
        # mute (the preview's sound only) and Repetir
        bar = QHBoxLayout(); bar.setSpacing(10); bar.setContentsMargins(6, 4, 34 + 6, 0)
        self.play_button = Icon('pause', tr('Tocar / pausar (barra de espaço)'), 36); self.play_button.round = True; self.play_button.clicked.connect(self.toggle)
        self.start_button = Icon('start', tr('Voltar ao início do trecho'), 30); self.start_button.clicked.connect(self.to_start)
        self.track = Track(self); self.track.setToolTip(tr('Arraste para ir a um ponto do trecho'))
        self.clock = QLabel(''); self.clock.setObjectName('stickerClock'); self.clock.setTextFormat(Qt.TextFormat.RichText)
        self.clock.setStyleSheet("color: rgba(255,255,255,.65); font-family: 'JetBrains Mono','SF Mono',Menlo,monospace; font-size: 12px;")
        self.mute_button = Icon('sound', tr('Tirar o som da prévia'), 30); self.mute_button.clicked.connect(self.toggle_mute)
        self.repeat_button = Icon('repeat', '', 30); self.repeat_button.clicked.connect(self.toggle_repeat)
        self.preview_muted = False
        def divider():
            line = QFrame(); line.setFixedSize(1, 22); line.setStyleSheet('background: rgba(255,255,255,.1); border: none;'); return line
        bar.addWidget(self.play_button); bar.addWidget(divider()); bar.addWidget(self.start_button)
        bar.addWidget(self.track, 1); bar.addWidget(self.clock); bar.addWidget(divider())
        bar.addWidget(self.mute_button); bar.addWidget(self.repeat_button)
        box.addLayout(bar)
        self.controls = None   # (option B's overlay is not used)
        self.hint = QLabel(tr('Arraste o quadrado para enquadrar · espaço toca e pausa')); self.hint.setObjectName('replyMuted'); box.addWidget(self.hint)
        self.hint.hide()   # c044 (user, 02/12): the line under the player is not shown
        self.loop = QTimer(self); self.loop.setInterval(100); self.loop.timeout.connect(self.keep_in_loop)
        self.wait = QTimer(self); self.wait.setSingleShot(True); self.wait.setInterval(700); self.wait.timeout.connect(self.fetch)
        self.spinner = QTimer(self); self.spinner.setInterval(40); self.spinner.timeout.connect(self.spin)
        self.rest = QTimer(self); self.rest.setSingleShot(True); self.rest.setInterval(600); self.rest.timeout.connect(self.settled)
        self.peeking = False
        self.sync_controls(); self.refresh()

    # -- values
    def source_note(self):
        if self.player is not None and self.chunk is not None: return tr('Prévia · versão leve')
        return self.failed_note or tr('Prévia · capa do vídeo')

    def badge_text(self):
        at = self.play_seconds()
        if self.ended: return tr('Fim do trecho')
        if at is None: return '▶ ' + mmss(self.start) + (' · ' + tr('em loop') if self.repeat else '')
        if not self.playing: return '❚❚ ' + tr('Pausado em') + ' ' + self.tc(self.cursor())
        return '▶ ' + mmss(self.start + at) + (' · ' + tr('em loop') if self.repeat else '')

    def load(self, url, total, poster=None):
        self.stop(); self.url = url or ''; self.total = float(total or 0); self.failed_note = ''
        self.length = min(LENGTH, self.total) if self.total else LENGTH
        self.start = 0.0 if self.total <= self.length else min(self.start, self.total - self.length)
        self.frame = Frame(.5, .45, self.zoom.value() / 100, self.frame.fit)
        self.stage.poster = poster; self.stage.image = None; self.stage.note = ''; self.timeline.pixmap = poster
        self.timeline.thumbs = {}; self.timeline.needle_at = None; self.timeline.x0 = None
        self.playing = False; self.ended = False   # c053: paused on the first frame until the person presses play
        self.sync_controls(); self.refresh()

    def set_poster(self, pixmap):
        if pixmap is not None and not pixmap.isNull(): self.stage.poster = pixmap; self.timeline.pixmap = pixmap; self.stage.update(); self.timeline.update()

    def end(self): return self.start + self.length

    def set_start(self, value, seek=True, exact=False):
        limit = max(0.0, self.total - self.length) if self.total else max(0.0, value)
        value = max(0.0, min(limit, value))
        self.start = round(value, 3) if exact else float(round(value)); self.warning.hide(); self.refresh()
        if seek: self.settled()

    def set_range(self, start, end, exact=False):
        """Both ends at once (the sides of the window, or a typed end): 1 to 5 s, inside the video."""
        start = max(0.0, float(start)); end = float(end)
        if self.total: end = min(self.total, end)
        length = max(MIN_LENGTH, min(LENGTH, end - start))
        if self.total and start + length > self.total: start = max(0.0, self.total - length)
        if exact: self.start = round(start, 3); self.length = round(length, 3)
        else: self.start = float(round(start)); self.length = float(round(length)) or MIN_LENGTH
        self.warning.hide(); self.refresh()

    def typed(self, value):
        if value is None: self.warning.show(); self.refresh(); return
        self.set_start(value, exact=True)

    def typed_end(self, value):
        if value is None or value <= self.start: self.warning.show(); self.refresh(); return
        self.set_range(self.start, min(value, self.start + LENGTH), exact=True); self.settled()

    def set_zoom(self, value):
        self.frame.zoom = max(1.0, value / 100); self.zoom_track.value = (value - MIN_ZOOM) / (MAX_ZOOM - MIN_ZOOM)
        self.zoom_track.update(); self.stage.update(); self.changed.emit()

    def move_square(self, cx, cy):
        self.frame.cx = max(0.0, min(1.0, cx)); self.frame.cy = max(0.0, min(1.0, cy)); self.stage.update(); self.changed.emit()

    def set_fit(self, fit):
        self.frame.fit = bool(fit)
        for widget in (self.zoom_in, self.zoom_track, self.zoom_out): widget.setEnabled(not fit); widget.setVisible(not fit)
        self.hint.setText(tr('Espaço toca e pausa') if fit else tr('Arraste o quadrado para enquadrar · espaço toca e pausa'))
        self.stage.setCursor(Qt.CursorShape.ArrowCursor if fit else Qt.CursorShape.OpenHandCursor); self.stage.update(); self.changed.emit()

    def set_sound(self, on):
        self.sound = bool(on)
        if self.audio is not None: self.audio.setMuted(not self.sound or self.preview_muted)

    def toggle_mute(self):
        """c046: the mute in the player silences the preview only; the sticker's sound is the Som option."""
        self.preview_muted = not self.preview_muted
        self.mute_button.kind = 'muted' if self.preview_muted else 'sound'
        self.mute_button.setToolTip(tr('Devolver o som da prévia') if self.preview_muted else tr('Tirar o som da prévia'))
        self.mute_button.update()
        if self.audio is not None: self.audio.setMuted(not self.sound or self.preview_muted)

    def refresh(self):
        self.start_field.set_value(self.tc(self.start)); self.end_field.set_value(self.tc(self.end()))
        n = round(self.length, 1); self.length_pill.setText(tr('{n} s').format(n=(int(n) if n == int(n) else str(n).replace('.', ','))))
        self.full.setText(mmss(self.total)); self.update_clock(); self.timeline.update(); self.stage.update(); self.changed.emit()

    # -- the player (c042)
    def play_seconds(self):
        """Where the preview is, in seconds from the start of the window; None while there is nothing playing."""
        if self.preparing or self.player is None or not self.covered(): return None
        if self.ended: return self.length
        return max(0.0, min(self.length, self.player.position() / 1000.0 + self.chunk[0] - self.start))

    def update_clock(self):
        at = self.play_seconds()
        # c046: the video's timecode (like the photo the user approved: 0:42:15 / 0:43:06 - where it is / where the
        # trecho ends); c045's "0:04:09 / 0:05" mixed the position inside the trecho with its length
        self.clock.setText(self.tc(self.start + (at or 0)) + ' <span style="color:rgba(255,255,255,.42)">/ ' + self.tc(self.end()) + '</span>')
        self.track.value = (at or 0) / max(.001, self.length); self.track.update()

    def sync_controls(self):
        self.play_button.kind = 'spin' if self.preparing else ('pause' if self.playing and not self.ended else 'play')
        self.play_button.update()
        for widget in (self.start_button, self.track, self.repeat_button): widget.setEnabled(not self.preparing)
        self.repeat_button.on = self.repeat
        self.repeat_button.setToolTip(tr('Repetir: ligado (toca em loop)') if self.repeat else tr('Repetir: desligado (toca uma vez)'))
        self.repeat_button.update(); self.update_clock(); self.stage.update(); self.timeline.update()
        if self.controls is not None: self.controls.refresh()

    def toggle(self):
        if self.preparing: return
        self.timeline.needle_at = None
        if self.ended:
            self.ended = False; self.playing = True; self.seek_to(0.0)
        else:
            self.playing = not self.playing
            if self.player is not None:
                if self.playing:
                    at = self.cursor()
                    if at is not None and not (self.start - .05 <= at < self.end()): self.seek_to(0.0)
                    self.player.play()
                else: self.player.pause()
        self.sync_controls()

    def to_start(self):
        self.ended = False; self.seek_to(0.0); self.sync_controls()

    def scrub(self, fraction):
        if self.preparing: return
        self.ended = False; self.seek_to(max(0.0, min(1.0, fraction)) * self.length); self.sync_controls()

    def toggle_repeat(self):
        self.repeat = not self.repeat; self.sync_controls()

    def cursor(self):
        """Where the preview is, in seconds of the video (None without a preview)."""
        if self.player is None or self.chunk is None: return None
        return self.player.position() / 1000.0 + self.chunk[0]

    def fps(self):
        if getattr(self, 'video_fps', None): return float(self.video_fps)
        try:
            from PySide6.QtMultimedia import QMediaMetaData
            rate = float(self.player.metaData().value(QMediaMetaData.Key.VideoFrameRate) or 0)
            if 5 <= rate <= 120: return rate
        except Exception:
            pass
        return 30.0

    def frame_len(self): return 1.0 / self.fps()

    def tc(self, seconds):
        """A time of the video as timecode (minutes:seconds:frame) at this video's frame rate (c045)."""
        return timecode(seconds or 0.0, self.fps())

    def length_text(self):
        n = round(self.length, 1); seconds = int(n) if n == int(n) else str(n).replace('.', ',')
        return tr('{n} s · {f} quadros').format(n=seconds, f=int(round(self.length * self.fps())))

    def hold_at(self, seconds):
        """The needle was moved by hand: the preview stops on that frame (play goes on from the window's start)."""
        if self.preparing: return
        self.playing = False; self.ended = False
        if self.player is not None: self.player.pause()
        self.peek(seconds); self.peeking = False; self.sync_controls()

    def snap(self, seconds):
        """A time on a frame of the video (c043: the trecho is cut frame by frame)."""
        step = self.frame_len(); return round(round(max(0.0, seconds) / step) * step, 3)

    def peek(self, seconds):
        """While the trecho is being adjusted, the preview stops on that exact frame (c043)."""
        self.peeking = True
        if self.player is None or self.chunk is None or not (self.chunk[0] <= seconds <= self.chunk[1]): return
        self.player.pause(); self.player.setPosition(int(round((seconds - self.chunk[0]) * 1000)))

    def nudge(self, frames):
        """← / → after touching the trecho bar: the part last held (start, end or the whole window) moves one frame;
        with Shift, one second."""
        delta = (1.0 if frames > 0 else -1.0) if abs(frames) == 10 else frames * self.frame_len()
        part = self.timeline.part
        if part == 'left':
            end = self.end(); start = max(0.0, min(self.start + delta, end - MIN_LENGTH), end - LENGTH)
            self.set_range(self.snap(start), end, exact=True); self.peek(self.start)
        elif part == 'right':
            end = max(self.start + MIN_LENGTH, min(self.end() + delta, self.start + LENGTH))
            if self.total: end = min(self.total, end)
            self.set_range(self.start, self.snap(end), exact=True); self.peek(self.end())
        else:
            self.set_start(self.snap(self.start + delta), seek=False, exact=True); self.peek(self.start)
        self.rest.start()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space: self.toggle(); event.accept(); return
        if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            sign = -1 if event.key() == Qt.Key.Key_Left else 1
            self.nudge(sign * (10 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1)); event.accept(); return
        super().keyPressEvent(event)

    def spin(self):
        self.spin_angle = (self.spin_angle + 14) % 360; self.play_button.angle = self.spin_angle
        self.play_button.update(); self.stage.update()

    def set_preparing(self, on):
        self.preparing = bool(on)
        if on: self.spinner.start()
        else: self.spinner.stop(); self.prep_percent = None
        self.sync_controls()

    # -- the preview: a small local copy of the stretch around the window (c041)
    def covered(self):
        return self.chunk is not None and self.chunk[0] <= self.start + .01 and self.end() <= self.chunk[1] + .01

    def open_preview(self):
        if not self.url: return
        self.fetch()

    def settled(self):
        """The window stopped moving: play from it, or fetch the stretch around it after a short pause."""
        self.ended = False; self.peeking = False; self.timeline.needle_at = None
        if not self.covered() and self.whole_path: self.use_whole()
        if self.covered(): self.seek_to(0.0); self.sync_controls(); return
        if self.url: self.wait.start(); self.set_preparing(True)

    def fetching_covers(self):
        """c046: the download already under way includes the window - moving the seconds must not start it over."""
        f = self.fetcher
        return f is not None and f.a <= self.start + .01 and self.end() <= f.b + .01

    def fetch(self):
        if not self.url: return
        if self.covered(): self.seek_to(0.0); return
        if self.whole_path: self.use_whole(); return
        if self.fetching_covers(): self.set_preparing(True); return
        from .sticker_preview import span_for, quick_span, WHOLE_UP_TO, QUICK_FROM
        if self.fetcher is not None: self.fetcher.cancel(); self.fetcher = None
        self.whole_video = bool(self.total and self.total <= WHOLE_UP_TO)
        from urllib.parse import urlparse
        host = (urlparse(self.url).hostname or '').lower()
        youtube = host == 'youtu.be' or host == 'youtube.com' or host.endswith('.youtube.com')
        # (other sites - X, TikTok, Reels - are short and light: the whole video comes at once, no cut needed)
        if self.whole_video and self.total > QUICK_FROM and youtube:
            # c046: a quick stretch around the window first (seconds), the whole video behind it - never restarted
            a, b = quick_span(self.start, self.total)
            if self.whole_fetcher is None: self.start_whole()
        elif not self.total:
            a, b = 0.0, 0.0; self.whole_video = True   # c046: duration unknown (Reels): the whole light video; it tells
        else:
            a, b = span_for(self.start, self.total)
        target = preview_folder() / (uuid.uuid4().hex[:12] + '.mp4')
        self.fetcher = PreviewFetcher(self.url, a, b, target, self, self.total)
        self.fetcher.found.connect(self.fetched); self.fetcher.failed.connect(self.fetch_failed); self.fetcher.progress.connect(self.fetch_progress)
        self.prep_percent = None; self.set_preparing(True); self.fetcher.start()

    def start_whole(self):
        target = preview_folder() / ('whole-' + uuid.uuid4().hex[:12] + '.mp4')
        self.whole_fetcher = PreviewFetcher(self.url, 0.0, float(self.total), target, self, self.total)
        self.whole_fetcher.found.connect(self.whole_arrived); self.whole_fetcher.failed.connect(self.whole_failed)
        self.whole_fetcher.start()

    def whole_arrived(self, path, a, b):
        if self.sender() is not self.whole_fetcher: return
        self.whole_fetcher = None; self.whole_path = path; self.make_thumbs(path, 0.0)
        # used at once if nothing plays yet or the window is outside the quick stretch; otherwise at the next move
        if self.chunk is None or not self.covered():
            if self.fetcher is not None: self.fetcher.cancel(); self.fetcher = None
            self.use_whole()

    def whole_failed(self, message):
        if self.sender() is not self.whole_fetcher: return
        self.whole_fetcher = None   # the quick stretches keep working on their own

    def use_whole(self):
        path, self.whole_path = self.whole_path, None
        if path and Path(path).is_file(): self.load_preview(path, 0.0, float(self.total))

    def fetch_progress(self, percent):
        if self.sender() is not self.fetcher: return
        self.prep_percent = max(self.prep_percent or 0, min(99, int(percent))); self.stage.update()

    def fetch_failed(self, message):
        if self.sender() is not self.fetcher: return
        self.fetcher = None
        if self.whole_fetcher is not None: return   # the whole video is still coming; it takes over when it lands
        self.failed_note = tr('Prévia indisponível · capa do vídeo'); self.set_preparing(False)

    def fetched(self, path, a, b):
        if self.sender() is not self.fetcher: return
        self.fetcher = None; self.load_preview(path, a, b)

    def load_preview(self, path, a, b):
        self.failed_note = ''; self.prep_percent = None   # the ring turns until the video really moves
        try:
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
        except Exception:
            self.failed_note = tr('Prévia indisponível · capa do vídeo'); self.set_preparing(False); return
        if not b: b = float('inf')   # c046: the whole video of unknown length - learned_duration narrows it
        self.chunk = (a, b, path)
        if self.player is None:
            self.player = QMediaPlayer(self); self.audio = QAudioOutput(self); self.audio.setVolume(.6)
            self.player.setAudioOutput(self.audio); self.sink = QVideoSink(self); self.player.setVideoSink(self.sink)
            self.sink.videoFrameChanged.connect(self.frame_arrived); self.player.mediaStatusChanged.connect(self.status)
            self.player.durationChanged.connect(self.learned_duration)
        self.audio.setMuted(not self.sound or self.preview_muted)
        self.player.setSource(QUrl.fromLocalFile(path)); self.seek_to(0.0); self.loop.start()
        if not self.playing: QTimer.singleShot(700, lambda: self.fetcher is None and self.set_preparing(False))
        whole = self.whole_fetcher.target if self.whole_fetcher is not None else None
        clear_previews(keep=path, spare=(whole, self.whole_path))
        if not (a == 0 and self.total and b >= self.total - .5 and self.timeline.thumbs): self.make_thumbs(path, a)
        if not self.covered(): self.wait.start()   # the window moved on while this stretch was coming
        self.stage.update()

    def learned_duration(self, ms):
        """c046: a site that does not tell the duration (Instagram Reels): the whole light preview does."""
        if self.total or not ms or not self.chunk or self.chunk[0] != 0: return
        self.total = ms / 1000.0; self.length = min(self.length, self.total)
        self.chunk = (0.0, self.total, self.chunk[2])
        if self.on_duration: self.on_duration(self.total)
        self.refresh(); self.timeline.update()

    def make_thumbs(self, path, a):
        """c045: the film's pictures - one per second of the light preview (in the background, a few seconds)."""
        try:
            from .paths import media_tools
            ffmpeg = media_tools()[0]
        except Exception:
            return
        folder = preview_folder() / ('thumbs-' + uuid.uuid4().hex[:8]); folder.mkdir(parents=True, exist_ok=True)
        process = QProcess(self)
        process.finished.connect(lambda *unused: self.thumbs_ready(folder, a, process))
        process.start(ffmpeg, ['-hide_banner', '-loglevel', 'error', '-y', '-i', str(path), '-vf', 'fps=1,scale=-2:56', '-q:v', '6',
                               str(folder / '%05d.jpg')])

    def thumbs_ready(self, folder, a, process):
        import shutil
        from PySide6.QtGui import QPixmap
        thumbs = dict(self.timeline.thumbs)
        for item in sorted(Path(folder).glob('*.jpg')):
            try: second = int(round(a)) + int(item.stem) - 1
            except ValueError: continue
            pm = QPixmap(str(item))
            if not pm.isNull(): thumbs[second] = pm
        shutil.rmtree(folder, ignore_errors=True); process.deleteLater()
        if thumbs: self.timeline.set_thumbs(thumbs)

    def status(self, status):
        from PySide6.QtMultimedia import QMediaPlayer
        if status in (QMediaPlayer.MediaStatus.LoadedMedia, QMediaPlayer.MediaStatus.BufferedMedia): self.keep_in_loop()
        elif status == QMediaPlayer.MediaStatus.EndOfMedia: self.reached_end()
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            self.chunk = None; self.failed_note = tr('Prévia indisponível · capa do vídeo'); self.set_preparing(False)

    def frame_arrived(self, frame):
        image = frame.toImage()
        if image.isNull(): return
        self.stage.image = image
        if self.preparing and self.player is not None and self.fetcher is None:
            # only when the video really moves (or, paused, shows the right picture) does the notice go away
            moved = self.wait_from is not None and self.player.position() > self.wait_from + 40
            if moved or not self.playing: self.set_preparing(False)
        self.stage.update()

    def seek_to(self, seconds):
        if self.player is None or self.chunk is None or not self.covered(): return
        position = int((self.start + seconds - self.chunk[0]) * 1000)
        self.player.setPosition(position); self.wait_from = position
        if self.playing and self.isVisible() and not self.ended: self.player.play()
        elif not self.playing:   # c053: paused, the picture of where it is (a stopped player shows nothing)
            from PySide6.QtMultimedia import QMediaPlayer
            if self.player.playbackState() == QMediaPlayer.PlaybackState.StoppedState: self.player.pause()
        self.update_clock()

    def seek(self): self.seek_to(0.0)

    def reached_end(self):
        if self.repeat: self.seek_to(0.0); return
        if self.player is not None: self.player.pause()
        self.ended = True; self.playing = False; self.sync_controls()

    def keep_in_loop(self):
        if self.player is None or self.chunk is None or not self.covered(): return
        if not self.ended and self.playing and not self.peeking:
            position = self.player.position() / 1000.0 + self.chunk[0]
            if position >= self.end(): self.reached_end()
            elif position < self.start - .5: self.seek_to(0.0)
        self.update_clock(); self.timeline.update(); self.stage.update()

    def stop(self):
        self.loop.stop(); self.wait.stop(); self.spinner.stop(); self.preparing = False; self.prep_percent = None
        if self.fetcher is not None: self.fetcher.cancel(); self.fetcher = None
        if self.whole_fetcher is not None: self.whole_fetcher.cancel(); self.whole_fetcher = None
        self.whole_path = None
        if self.player is not None:
            try: self.player.stop(); self.player.setSource(QUrl())
            except Exception: pass
            self.player.deleteLater(); self.player = None
        self.sink = None; self.audio = None; self.chunk = None
        clear_previews()

    def hideEvent(self, event):
        if self.player is not None: self.player.pause()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self.player is not None and self.playing and not self.ended: self.seek_to(0.0)
