"""v1.0.6: Baixar as a conversation (canvas "Janela única", aba Baixar).

The link box starts in the centre with a headline, example chips and the recent downloads; when a
link is sent it slides down to the bottom, the link becomes a message and Horizonte answers inside
the thread: "Analisando o link…" (light passing over the text + skeleton lines), then the video card,
the options (Baixar como → Qualidade → Formato, and the part of the video in its own row, which
opens the clip editor), then the progress of that download inside the same reply, and the buttons
to play, show in the folder or see every download.

The page is only a presentation: analysis, the options, the clip fields and the queue are the
Window's existing controls (window.url/analyze, kind/quality/container, partial_controls,
card_controller, download_queue), so every rule of the previous screen still applies.
"""
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractButton, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

from . import motion as M
from .chat_widgets import (Block, BotAvatar, Bubble, Chip, ComboMenuButton, Composer, DOCK, EASE, Ghost, GradientProgress,
                           Segments, ShimmerText, Skeleton, StatusMark, animate, calm, fades, snapshot_fade)
from .i18n import tr
from .theme import T

COLUMN = 760
HERO_CHIPS = False   # c030: the start screen's suggestions (Vídeo em 4K / Só o áudio / Cortar um trecho) are hidden, kept
CARD_W = 684   # the video card and the options card line up (approved mockup)


def mmss(value):
    value = max(0, int(round(value or 0))); h, rest = divmod(value, 3600); m, s = divmod(rest, 60)
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'


def human_duration(value):
    value = int(round(value or 0)); m, s = divmod(value, 60); h, m = divmod(m, 60)
    if h: return f'{h} h {m:02d} min'
    return f'{m} min {s:02d} s' if m else f'{s} s'


def human_size(size):
    from .presentation import human_bytes
    return human_bytes(size)


def sticker_by_clip(url, total):
    """c046: the sticker downloads only its seconds on YouTube (proven partial path), and on other sites only when the
    video is long (over 10 min) and tells its duration; otherwise the whole (short) video is downloaded."""
    from urllib.parse import urlparse
    host = (urlparse(url or "").hostname or "").lower()
    youtube = host == 'youtu.be' or host == 'youtube.com' or host.endswith('.youtube.com')
    return bool(total) and (youtube or total > 600)


def cut_youtube_id(url):
    """Length of a YouTube video id that is not 11 characters long (a link cut while copying), else None."""
    from urllib.parse import parse_qs, urlsplit
    try: parts = urlsplit(url if '://' in url else 'https://' + url)
    except ValueError: return None
    host = (parts.hostname or '').lower()
    if host.endswith('youtube.com') and parts.path == '/watch':
        value = (parse_qs(parts.query).get('v') or [None])[0]
    elif host in ('youtu.be', 'www.youtu.be'):
        value = parts.path.strip('/').split('/')[0] or None
    else: return None
    return len(value) if value is not None and len(value) != 11 else None


def public_mix(url):
    """'My Mix' lists (RDMM…) are personal to the signed-in YouTube account and cannot be listed without it
    (tested on the Mac: "não foi possível enumerar"); the public Mix of the same video (RD…) can."""
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
    try: parts = urlsplit(url)
    except ValueError: return url
    query = parse_qsl(parts.query, keep_blank_values=True); changed = False
    for index, (key, value) in enumerate(query):
        if key == 'list' and value.upper().startswith('RDMM') and len(value) > 4:
            query[index] = (key, 'RD' + value[4:]); changed = True
    query = [(k, v) for k, v in query if not (changed and k == 'start_radio')]
    return urlunsplit(parts._replace(query=urlencode(query))) if changed else url


def is_mix(url):
    """A YouTube Mix (list id RD…): an automatic list without an end."""
    from urllib.parse import parse_qs, urlsplit
    try: value = (parse_qs(urlsplit(url).query).get('list') or [''])[0]
    except ValueError: return False
    return value.upper().startswith('RD')


def source_name(url):
    from urllib.parse import urlsplit
    host = (urlsplit(url if '://' in url else 'https://' + url).hostname or '').lower()
    for key, name in (('youtu', 'YouTube'), ('instagram', 'Instagram'), ('vimeo', 'Vimeo'), ('tiktok', 'TikTok'),
                      ('twitter', 'X'), ('x.com', 'X'), ('facebook', 'Facebook'), ('soundcloud', 'SoundCloud')):
        if key in host: return name
    return host.replace('www.', '') if host else ''


WHATSAPP_HELP = tr('Para usar no WhatsApp: mande o arquivo para o celular (AirDrop, por exemplo), abra no WhatsApp '
                   'e escolha "Criar figurinha".')


class HelpDot(QAbstractButton):
    """c051: the small "?" beside Horizonte's balloon on the first sticker - a click shows how to use it on WhatsApp."""
    def __init__(self, parent, side=22):
        super().__init__(parent); self.setFixedSize(side, side); self.level = 1.0; self.hover = False
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setToolTip(WHATSAPP_HELP)
        self.setAccessibleName(tr('Como usar a figurinha no WhatsApp'))
    def enterEvent(self, event): self.hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.update(); super().leaveEvent(event)
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setOpacity(self.level)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor(255, 255, 255, 70 if self.hover else 40), 1)); p.setBrush(QColor(255, 255, 255, 26 if self.hover else 12))
        p.drawEllipse(r)
        font = self.font(); font.setPixelSize(max(12, int(self.height() * .42))); font.setWeight(QFont.Weight.DemiBold); p.setFont(font)
        p.setPen(QColor(T('text') if self.hover else T('text_sec'))); p.drawText(r, Qt.AlignmentFlag.AlignCenter, '?')


def caps(text):
    item = QLabel(text.upper()); item.setObjectName('capsLabel'); return item


def text_label(text, name='replyText', wrap=True):
    if name == 'replyText':   # c028: Horizonte's lines are balloons with a tail towards the logo
        from .chat_widgets import ReplyText
        item = ReplyText(text); item.setTextFormat(Qt.TextFormat.PlainText); return item
    item = QLabel(text); item.setObjectName(name); item.setWordWrap(wrap); item.setTextFormat(Qt.TextFormat.PlainText)
    return item


class Thumb(QWidget):
    """Rounded 16:9 picture with a time badge (and, for a clip, the part of the timeline)."""
    def __init__(self, width=168, height=94):
        super().__init__(); self.setFixedSize(width, height); self.pixmap = None; self.badge = ''; self.span = None
    def set_image(self, pixmap): self.pixmap = pixmap if pixmap is not None and not pixmap.isNull() else None; self.update()
    def set_badge(self, text, span=None): self.badge = text; self.span = span; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath(); path.addRoundedRect(QRectF(self.rect()), 10, 10); p.setClipPath(path)
        p.fillRect(self.rect(), QColor(T('thumb')))
        if self.pixmap is not None:
            scaled = self.pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap((self.width() - scaled.width()) // 2, (self.height() - scaled.height()) // 2, scaled)
        if self.span:
            p.fillRect(QRectF(0, self.height() - 4, self.width(), 4), QColor(0, 0, 0, 140))
            a, b = self.span; p.fillRect(QRectF(a * self.width(), self.height() - 4, max(3, (b - a) * self.width()), 4), QColor(T('accent')))
        if self.badge:
            font = self.font(); font.setPixelSize(11); p.setFont(font)
            width = p.fontMetrics().horizontalAdvance(self.badge) + 12; rect = QRectF(self.width() - width - 8, self.height() - 26, width, 18)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 165)); p.drawRoundedRect(rect, 5, 5)
            p.setPen(QColor('#ffffff')); p.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.badge)


class FilmStrip(QWidget):
    """The clip editor's strip: frames of the video, dimmed outside the selection, two handles.
    Dragging anywhere moves the nearest handle. The fields (partial_controls) stay the source of truth."""
    def __init__(self, page):
        super().__init__(); self.page = page; self.setFixedHeight(58); self.dragging = None
        self.setCursor(Qt.CursorShape.SizeHorCursor); self.setMouseTracking(True); self.pixmap = None
        self.setAccessibleName(tr('Faixa do trecho: arraste para mudar o início e o fim'))
    def span(self):
        total = self.page.total()
        if total <= 0: return 0.0, 1.0
        a, b = self.page.clip_values(); return max(0, min(1, a / total)), max(0, min(1, b / total))
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.width(), self.height(); path = QPainterPath(); path.addRoundedRect(QRectF(0, 0, w, h), 10, 10); p.setClipPath(path)
        frames = max(6, w // 64); fw = (w - (frames - 1) * 2) / frames
        for i in range(frames):
            rect = QRectF(i * (fw + 2), 0, fw, h)
            if self.pixmap is not None:
                p.save(); p.setClipRect(rect, Qt.ClipOperation.IntersectClip)
                scaled = self.pixmap.scaledToHeight(h, Qt.TransformationMode.SmoothTransformation)
                offset = (scaled.width() - fw) * (i / max(1, frames - 1))
                p.drawPixmap(QPointF(rect.left() - offset, 0), scaled); p.restore()
            else:
                shade = QColor(T('raised')).lighter(100 + (i % 4) * 6); p.fillRect(rect, shade)
        a, b = self.span(); x1, x2 = a * w, b * w
        dim = QColor(0, 0, 0, 150); p.fillRect(QRectF(0, 0, x1, h), dim); p.fillRect(QRectF(x2, 0, w - x2, h), dim)
        p.setClipping(False)
        p.setPen(QPen(QColor(T('accent')), 3)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(QRectF(x1 + 1.5, 1.5, max(4, x2 - x1 - 3), h - 3), 8, 8)
        for x in (x1, x2):
            handle = QRectF(min(max(0, x - 7), w - 14), 0, 14, h)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('accent'))); p.drawRoundedRect(handle, 5, 5)
            p.setBrush(QColor(T('on_accent'))); p.drawRoundedRect(QRectF(handle.center().x() - 1, h / 2 - 9, 2, 18), 1, 1)
    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton: return
        a, b = self.span(); x = event.position().x() / max(1, self.width())
        self.dragging = 'start' if abs(x - a) <= abs(x - b) else 'end'; self.drag(x)
    def mouseMoveEvent(self, event):
        if self.dragging: self.drag(event.position().x() / max(1, self.width()))
    def mouseReleaseEvent(self, event): self.dragging = None
    def drag(self, x):
        total = self.page.total()
        if total <= 0: return
        a, b = self.page.clip_values(); moment = round(max(0, min(1, x)) * total)
        if self.dragging == 'start': a = max(0, min(moment, b - 1))
        else: b = min(int(total), max(moment, a + 1))
        self.page.set_clip(a, b)


def parse_time(text):
    """"3:06", "03:06", "1:30:00", "90" (seconds) -> seconds; None when it is not a time."""
    import re
    text = (text or '').strip().replace('.', ':').replace(',', ':').replace('h', ':').replace('m', ':').replace('s', '')
    if not re.fullmatch(r'\d{1,3}(:\d{1,2}){0,2}', text): return None
    parts = [int(x) for x in text.split(':')]
    if len(parts) > 1 and any(n >= 60 for n in parts[1:]): return None
    total = 0
    for n in parts: total = total * 60 + n
    return float(total)


class TimeField(QLineEdit):
    """The time inside Início / Fim: click and type (3:06, 1:30:00); Enter or leaving the field applies it."""
    def __init__(self, apply):
        super().__init__('0:00'); self.apply = apply; self.setObjectName('timeEdit')
        self.setAlignment(Qt.AlignmentFlag.AlignCenter); self.setFixedWidth(74)   # room for 1:30:00
        self.setToolTip(tr('Clique e digite o tempo (ex.: 3:06 ou 1:30:00)')); self.editingFinished.connect(self.done)
    def set_value(self, text):
        if not self.hasFocus() and self.text() != text: self.setText(text)
    def done(self):
        value = parse_time(self.text())
        self.apply(value)   # None (not a time) puts the last valid value back
    def focusInEvent(self, event):
        super().focusInEvent(event); QTimer.singleShot(0, self.selectAll)


class TimeBox(QFrame):
    def __init__(self, title, minus, plus, apply=None):
        super().__init__(); self.setObjectName('timeBox'); row = QHBoxLayout(self); row.setContentsMargins(4, 3, 4, 3); row.setSpacing(4)
        caption = QLabel(title); caption.setObjectName('replyMuted'); row.addWidget(caption)
        for text, callback, tip in (('−', minus, tr('{t} 5 segundos antes').format(t=title)), (None, None, None), ('+', plus, tr('{t} 5 segundos depois').format(t=title))):
            if text is None:
                self.value = TimeField(apply or (lambda value: None)); row.addWidget(self.value); continue
            button = QPushButton(text); button.setObjectName('stepButton'); button.setAccessibleName(tip); button.setToolTip(tip)
            button.setCursor(Qt.CursorShape.PointingHandCursor); button.clicked.connect(callback); row.addWidget(button)


class TwoLines(QLabel):
    """c027: a title in at most two lines, the rest cut with "…" (it was squeezed into a too small height)."""
    def __init__(self, text):
        super().__init__(); self.full = text; self.setWordWrap(False)
    def fit(self):
        from PySide6.QtGui import QFontMetrics
        metrics = QFontMetrics(self.font()); width = max(20, self.width()); words = self.full.split(); first = ''
        while words and metrics.horizontalAdvance((first + ' ' + words[0]).strip()) <= width: first = (first + ' ' + words.pop(0)).strip()
        if not first and words: first = metrics.elidedText(words.pop(0), Qt.TextElideMode.ElideRight, width)
        rest = metrics.elidedText(' '.join(words), Qt.TextElideMode.ElideRight, width) if words else ''
        self.setText(first + ('\n' + rest if rest else '')); self.setFixedHeight(metrics.lineSpacing() * 2 + 2)
    def resizeEvent(self, event):
        super().resizeEvent(event); self.fit()
    def changeEvent(self, event):
        super().changeEvent(event)
        from PySide6.QtCore import QEvent
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange): self.fit()


class RecentTile(QPushButton):
    def __init__(self, record, window):
        super().__init__(); self.setObjectName('recentTile'); self.record = record; self.setCursor(Qt.CursorShape.PointingHandCursor)
        box = QVBoxLayout(self); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(6)
        self.thumb = Thumb(160, 90); box.addWidget(self.thumb)
        kind = tr('Áudio') if record.get('content_type') == 'audio' else tr('Imagem') if record.get('content_type') == 'image' else tr('Vídeo')
        self.thumb.set_badge(kind)
        title = TwoLines(record.get('title') or Path(record.get('path') or '').stem); title.setObjectName('tileTitle')
        title.setProperty('i18n_verbatim', True); box.addWidget(title)
        meta = QLabel(self.meta(record)); meta.setObjectName('replyMuted'); box.addWidget(meta)
        self.setFixedHeight(90 + 6 + 36 + 6 + 18); self.setToolTip(record.get('title') or '')
        url = record.get('thumbnail_url')
        if record.get('content_type') == 'image':
            from .history_view import local_preview
            self.thumb.set_image(local_preview(record['path'], 320))
        elif url:
            self.thumb.set_image(window.thumbnails.cached(url)); window.thumbnails.load(url, self.thumb.set_image)
    @staticmethod
    def meta(record):
        import datetime
        try:
            when = datetime.datetime.fromisoformat(str(record.get('completed_at')).replace('Z', '+00:00')).astimezone()
            day = tr('Hoje') if when.date() == datetime.date.today() else when.strftime('%d/%m')
        except (TypeError, ValueError): day = ''
        parts = [day]
        if record.get('content_type') == 'audio': parts.append((record.get('format') or '').upper())
        elif record.get('resolution'): parts.append(f"{record['resolution']}p")
        if record.get('size_bytes'): parts.append(human_size(record['size_bytes']))
        return ' · '.join(x for x in parts if x)
    def resizeEvent(self, event):
        super().resizeEvent(event); self.thumb.setFixedSize(self.width(), int(self.width() * 9 / 16)); self.setFixedHeight(self.thumb.height() + 66)


def youtube_thumbnail(url):
    """The small YouTube picture of a playlist entry (None for other sites)."""
    from urllib.parse import parse_qs, urlparse
    try: address = urlparse(url or '')
    except ValueError: return None
    host = (address.hostname or '').lower(); vid = None
    if host.endswith('youtube.com'): vid = (parse_qs(address.query).get('v') or [None])[0]
    elif host == 'youtu.be': vid = address.path.strip('/') or None
    return f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg' if vid and len(vid) == 11 else None


class PlaylistRow(QAbstractButton):
    """One video of the playlist (approved mockup Conversa v7): tap the line to mark or unmark it."""
    H = 56

    def __init__(self, picker, row, entry):
        super().__init__(); self.picker = picker; self.row = row; self.entry = entry; self.picture = None; self.hover = False
        self.setCheckable(True); self.setFixedHeight(self.H); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setEnabled(bool(entry.get('available', True))); self.setAccessibleName(entry.get('title') or '')
        self.toggled.connect(lambda on: picker.mark(self.row, on))

    def set_picture(self, pixmap):
        self.picture = pixmap if pixmap is not None and not pixmap.isNull() else None; self.update()

    def enterEvent(self, event): self.hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.update(); super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.width(), self.height(); on = self.isChecked(); enabled = self.isEnabled()
        if self.hover and enabled:
            fill = QColor(T('text')); fill.setAlphaF(.04); p.fillRect(self.rect(), fill)
        p.setPen(QPen(QColor(T('border')), 1)); p.drawLine(0, h - 1, w, h - 1)
        # the box
        box = QRectF(12, (h - 18) / 2, 18, 18)
        if on:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('accent'))); p.drawRoundedRect(box, 5, 5)
            tick = QPainterPath(); tick.moveTo(box.left() + 4.5, box.center().y()); tick.lineTo(box.left() + 7.8, box.bottom() - 5); tick.lineTo(box.right() - 4.2, box.top() + 5)
            p.setPen(QPen(QColor(T('on_accent')), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(tick)
        else:
            p.setPen(QPen(QColor(T('border_strong')), 1.5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(box.adjusted(.75, .75, -.75, -.75), 5, 5)
        # number
        font = self.font(); font.setPixelSize(11); p.setFont(font); p.setPen(QColor(T('text_ter')))
        p.drawText(QRectF(36, 0, 22, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, str(self.entry.get('index', self.row + 1)))
        # picture + duration
        thumb = QRectF(70, (h - 36) / 2, 64, 36); clip = QPainterPath(); clip.addRoundedRect(thumb, 6, 6)
        p.save(); p.setClipPath(clip); p.setOpacity(1.0 if on else .4)
        if self.picture is not None:
            pic = self.picture; size = pic.deviceIndependentSize()
            scale = max(thumb.width() / max(1, size.width()), thumb.height() / max(1, size.height()))
            dw, dh = size.width() * scale, size.height() * scale
            p.drawPixmap(QRectF(thumb.center().x() - dw / 2, thumb.center().y() - dh / 2, dw, dh), pic, QRectF(0, 0, pic.width(), pic.height()))
        else: p.fillRect(thumb, QColor(T('raised')))
        p.restore()
        duration = self.entry.get('duration')
        if duration:
            text = mmss(duration); font = self.font(); font.setPixelSize(9); font.setBold(True); p.setFont(font)
            tw = p.fontMetrics().horizontalAdvance(text) + 8; badge = QRectF(thumb.right() - tw - 3, thumb.bottom() - 15, tw, 12)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 170)); p.drawRoundedRect(badge, 3, 3)
            p.setPen(QColor('#FFFFFF')); p.drawText(badge, Qt.AlignmentFlag.AlignCenter, text)
        # title
        font = self.font(); font.setPixelSize(13); p.setFont(font)
        title = self.entry.get('title') or ''
        if not enabled: title += ' · ' + tr('Indisponível')
        p.setPen(QColor(T('text') if on and enabled else T('text_ter')))
        left = 148; room = max(10, w - left - 14)
        p.drawText(QRectF(left, 0, room, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   p.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, int(room)))


class StackThumb(QWidget):
    """The playlist's picture with two cards behind it (header of the list)."""
    def __init__(self):
        super().__init__(); self.setFixedSize(64, 40); self.picture = None

    def set_picture(self, pixmap):
        self.picture = pixmap if pixmap is not None and not pixmap.isNull() else None; self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T('raised'))); p.drawRoundedRect(QRectF(8, 0, 48, 30), 5, 5)
        p.setBrush(QColor(T('border_strong'))); p.drawRoundedRect(QRectF(4, 3, 56, 32), 5, 5)
        front = QRectF(0, 6, 64, 34); clip = QPainterPath(); clip.addRoundedRect(front, 6, 6); p.setClipPath(clip)
        if self.picture is not None:
            pic = self.picture; size = pic.deviceIndependentSize()
            scale = max(64 / max(1, size.width()), 34 / max(1, size.height()))
            dw, dh = size.width() * scale, size.height() * scale
            p.drawPixmap(QRectF(32 - dw / 2, 23 - dh / 2, dw, dh), pic, QRectF(0, 0, pic.width(), pic.height()))
        else: p.fillRect(front, QColor(T('surface')))


class FadeEdge(QWidget):
    """Soft end at the bottom of the list: there is more below."""
    def __init__(self, parent):
        super().__init__(parent); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.setFixedHeight(28)

    def paintEvent(self, event):
        from PySide6.QtGui import QLinearGradient
        p = QPainter(self); top = QColor(T('surface')); top.setAlphaF(0.0)
        gradient = QLinearGradient(0, 0, 0, self.height()); gradient.setColorAt(0, top); gradient.setColorAt(1, QColor(T('surface')))
        p.fillRect(self.rect(), gradient)


class PlaylistPicker(QFrame):
    """v1.0.6.1 (approved mockup Conversa v7): the playlist in the conversation. A 684 px card with the
    count and one "Desmarcar todos / Marcar todos"; the videos are lines you tap; after 5 lines the list
    scrolls inside the card. The marks live in window.playlist_table (the queue's rules stay the same)."""
    VISIBLE = 5

    def __init__(self, page):
        super().__init__(); self.page = page; self.window = page.window; self.rows = []; self._syncing = False
        self.setObjectName('chatCard'); self.setFixedWidth(CARD_W)
        box = QVBoxLayout(self); box.setContentsMargins(1, 1, 1, 1); box.setSpacing(0)
        head = QWidget(); hb = QHBoxLayout(head); hb.setContentsMargins(11, 11, 13, 11); hb.setSpacing(12)
        self.stack = StackThumb(); hb.addWidget(self.stack)
        texts = QVBoxLayout(); texts.setSpacing(3)
        self.title = text_label('', 'cardTitle', wrap=False); self.title.setProperty('i18n_verbatim', True); texts.addWidget(self.title)
        self.meta = text_label('', 'cardMeta', wrap=False); texts.addWidget(self.meta)
        hb.addLayout(texts, 1)
        self.toggle = QPushButton(tr('Desmarcar todos')); self.toggle.setObjectName('pillSmall'); self.toggle.setFixedHeight(30)
        self.toggle.setCursor(Qt.CursorShape.PointingHandCursor); self.toggle.clicked.connect(self.toggle_all); hb.addWidget(self.toggle)
        box.addWidget(head)
        self.rule = QWidget(); self.rule.setFixedHeight(1); self.rule.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.rule.setObjectName('chatRule'); box.addWidget(self.rule)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget(); inner.setObjectName('transparentPane'); self.list_box = QVBoxLayout(inner); self.list_box.setContentsMargins(0, 0, 0, 0); self.list_box.setSpacing(0)
        self.list_box.addStretch(1); self.scroll.setWidget(inner); self.scroll.viewport().setAutoFillBackground(False)
        box.addWidget(self.scroll)
        self.fade = FadeEdge(self.scroll.viewport())
        self.scroll.verticalScrollBar().valueChanged.connect(self.place_fade); self.scroll.verticalScrollBar().rangeChanged.connect(self.place_fade)
        self.window.playlist_table.itemChanged.connect(self.from_table)
        self.retheme()

    def retheme(self):
        self.rule.setStyleSheet(f"background: {T('border')}; border: none;")
        self.scroll.setStyleSheet('QScrollArea { background: transparent; border: none; } QWidget#transparentPane { background: transparent; }')

    def load(self):
        w = self.window; data = w.playlist or {}; items = data.get('items') or []
        for row in self.rows: row.hide(); self.list_box.removeWidget(row); row.deleteLater()
        self.rows = []
        for index, entry in enumerate(items):
            row = PlaylistRow(self, index, entry); table_item = w.playlist_table.item(index, 0)
            row.blockSignals(True); row.setChecked(bool(table_item is not None and table_item.checkState() == Qt.CheckState.Checked)); row.blockSignals(False)
            self.list_box.insertWidget(self.list_box.count() - 1, row); self.rows.append(row)
            url = youtube_thumbnail(entry.get('url'))
            if url and index < 60:
                row.set_picture(w.thumbnails.cached(url)); w.thumbnails.load(url, row.set_picture)
        self.scroll.setFixedHeight(PlaylistRow.H * max(1, min(self.VISIBLE, len(items))))
        self.title.setText(data.get('title') or tr('Playlist'))
        thumb = data.get('thumbnail') or (youtube_thumbnail(items[0].get('url')) if items else None)
        self.stack.set_picture(w.thumbnails.cached(thumb) if thumb else None)
        if thumb: w.thumbnails.load(thumb, self.stack.set_picture)
        self.retheme(); self.scroll.verticalScrollBar().setValue(0); self.refresh(); self.place_fade()

    def marked(self):
        return [row for row in self.rows if row.isChecked()]

    def mark(self, row, on):
        if self._syncing: return
        item = self.window.playlist_table.item(row, 0)
        if item is not None:
            self._syncing = True
            try: item.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)   # itemChanged -> the window's rules
            finally: self._syncing = False
        self.refresh()

    def from_table(self, item):
        if self._syncing or item is None or item.column() != 0 or item.row() >= len(self.rows): return
        row = self.rows[item.row()]; row.blockSignals(True); row.setChecked(item.checkState() == Qt.CheckState.Checked); row.blockSignals(False); row.update()
        self.refresh()

    def toggle_all(self):
        self.window.select_playlist_items(not self.marked())
        for index, row in enumerate(self.rows):
            item = self.window.playlist_table.item(index, 0)
            row.blockSignals(True); row.setChecked(bool(item is not None and item.checkState() == Qt.CheckState.Checked)); row.blockSignals(False); row.update()
        self.refresh()

    def refresh(self):
        total = len(self.rows); marked = self.marked(); n = len(marked)
        seconds = sum(float(row.entry.get('duration') or 0) for row in marked)
        count = tr('{n} vídeos, todos marcados').format(n=total) if n == total and total else tr('{m} de {n} marcados').format(m=n, n=total)
        self.meta.setText(count + (' · ' + human_duration(seconds) if seconds else ''))
        self.toggle.setText(tr('Desmarcar todos') if n else tr('Marcar todos'))
        self.page.playlist_counted(n)

    def place_fade(self, *unused):
        bar = self.scroll.verticalScrollBar(); viewport = self.scroll.viewport()
        self.fade.setGeometry(0, viewport.height() - self.fade.height(), viewport.width(), self.fade.height())
        self.fade.setVisible(bar.maximum() > 0 and bar.value() < bar.maximum() - 2); self.fade.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event); self.place_fade()


class Exchange(QWidget):
    """One link and its reply. The exchanges stay in the conversation (scroll up to see the earlier ones):
    each keeps its message, its video card and its download (progress, then Reproduzir / Mostrar na pasta)."""
    def __init__(self, page, link, source):
        super().__init__(); self.page = page; self.window = page.window; self.link = link
        self.item_id = None; self.done_path = None; self.state = 'thinking'
        self.landed = False; self._after = []
        self.sticker = None; self.maker = None   # c040: set when this exchange makes a sticker
        self.poll = QTimer(self); self.poll.setInterval(250); self.poll.timeout.connect(self.follow)
        from .visuals import icon
        box = QVBoxLayout(self); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(22)
        row = QHBoxLayout(); row.addStretch(1); self.bubble = Bubble(); self.bubble.set_link(source, link); row.addWidget(self.bubble)
        holder = QWidget(); holder.setLayout(row); self.user_block = Block(holder); box.addWidget(self.user_block)

        bot = QWidget(); bot_row = QHBoxLayout(bot); bot_row.setContentsMargins(0, 0, 0, 0); bot_row.setSpacing(10)   # v1.0.6.1: the mark closer to the reply
        self.avatar = BotAvatar(); bot_row.addWidget(self.avatar, 0, Qt.AlignmentFlag.AlignTop)
        reply = QWidget(); self.reply = QVBoxLayout(reply); self.reply.setContentsMargins(0, 1, 0, 0); self.reply.setSpacing(14)
        bot_row.addWidget(reply, 1); self.bot_block = Block(bot); box.addWidget(self.bot_block)

        think = QWidget(); tb = QVBoxLayout(think); tb.setContentsMargins(0, 0, 0, 0); tb.setSpacing(9)
        self.think_text = ShimmerText(tr('Analisando o link…')); tb.addWidget(self.think_text)
        for fraction in (.92, .76, .54): tb.addWidget(Skeleton(fraction))
        self.think = Block(think); self.reply.addWidget(self.think)

        # a question inside the reply (playlist or Mix: what to download)
        question = QWidget(); qb = QVBoxLayout(question); qb.setContentsMargins(0, 0, 0, 0); qb.setSpacing(12)
        self.question_label = text_label('', 'replyText'); qb.addWidget(self.question_label)
        self.choices = QHBoxLayout(); self.choices.setSpacing(8); self.choices.addStretch(1); qb.addLayout(self.choices)
        self.question = Block(question); self.reply.addWidget(self.question)

        self.intro_label = text_label(tr('Achei o vídeo. Como você quer baixar?')); self.intro = Block(self.intro_label); self.reply.addWidget(self.intro)

        card = QFrame(); card.setObjectName('chatCard'); cr = QHBoxLayout(card); cr.setContentsMargins(10, 10, 18, 10); cr.setSpacing(14)
        card.setFixedWidth(CARD_W); self.card = card   # same width as the options card under it
        self.thumb = Thumb(132, 74); cr.addWidget(self.thumb)
        info = QVBoxLayout(); info.setSpacing(6); info.addStretch(1)
        self.video_title = text_label('', 'cardTitle'); self.video_title.setProperty('i18n_verbatim', True); info.addWidget(self.video_title)
        self.video_meta = text_label('', 'cardMeta'); self.video_meta.setProperty('i18n_verbatim', True); info.addWidget(self.video_meta)
        self.pills = QHBoxLayout(); self.pills.setSpacing(6); self.pills.addStretch(1); info.addLayout(self.pills); info.addStretch(1)
        cr.addLayout(info, 1)
        # c036 (canvas "Player unido"): the card and the player are one piece - the player comes out from under the card
        unit = QWidget(); ub = QVBoxLayout(unit); ub.setContentsMargins(0, 0, 0, 0); ub.setSpacing(4); ub.addWidget(card)
        self.player_holder = QWidget(); self.player_box = QVBoxLayout(self.player_holder); self.player_box.setContentsMargins(0, 0, 0, 0)
        self.player = None; self.player_block = Block(self.player_holder); ub.addWidget(self.player_block)
        self.video = Block(unit); self.reply.addWidget(self.video, 0, Qt.AlignmentFlag.AlignLeft)

        # where the shared options / playlist / manual blocks are put while this is the current exchange
        self.slot = self.reply.count()

        progress = QWidget(); pbox = QVBoxLayout(progress); pbox.setContentsMargins(0, 2, 0, 0); pbox.setSpacing(12)
        line = QHBoxLayout(); line.setSpacing(10); self.mark = StatusMark(); line.addWidget(self.mark)
        self.run_text = ShimmerText('', 14); line.addWidget(self.run_text)
        self.done_text = QLabel(); self.done_text.setObjectName('doneText'); self.done_text.hide(); line.addWidget(self.done_text)
        line.addStretch(1); self.pct = QLabel(); self.pct.setObjectName('monoSmall'); line.addWidget(self.pct); pbox.addLayout(line)
        self.bar = GradientProgress(); self.bar_height = 6; pbox.addWidget(self.bar)
        tail_widget = QWidget(); tail_widget.setFixedHeight(36); tail = QHBoxLayout(tail_widget); tail.setContentsMargins(0, 0, 0, 0); tail.setSpacing(8)
        self.summary_pills = []
        for _ in range(4):
            pill = QLabel(); pill.setObjectName('greyPill'); tail.addWidget(pill); self.summary_pills.append(pill)
        self.play_button = QPushButton(tr('Abrir no player')); self.play_button.setObjectName('pillSmallPrimary'); self.play_button.setFixedHeight(34)
        self.play_button.setIcon(icon('play', color=T('on_accent'))); self.play_button.clicked.connect(self.play)
        self.reveal_button = QPushButton(tr('Mostrar na pasta')); self.reveal_button.setObjectName('pillSmall'); self.reveal_button.setFixedHeight(34)
        self.reveal_button.setIcon(icon('folder')); self.reveal_button.clicked.connect(self.reveal)
        self.retry_button = QPushButton(tr('Tentar de novo')); self.retry_button.setObjectName('pillSmall'); self.retry_button.setFixedHeight(34); self.retry_button.clicked.connect(self.retry)
        # c043: the WhatsApp steps live here, one click away (not repeated in every sticker's balloon)
        self.help_button = QPushButton('?  ' + tr('Como usar no WhatsApp')); self.help_button.setObjectName('ghostHelp'); self.help_button.setFixedHeight(34)
        self.help_button.setToolTip(WHATSAPP_HELP); self.help_button.clicked.connect(self.show_help)
        self.done_buttons = [self.play_button, self.reveal_button, self.help_button, self.retry_button]
        for button in self.done_buttons:
            button.setCursor(Qt.CursorShape.PointingHandCursor); button.hide(); tail.addWidget(button)
        tail.addStretch(1); self.tail = tail; pbox.addWidget(tail_widget)
        progress.setFixedWidth(CARD_W)   # v1.0.6.1: the bar ends exactly where the card ends
        self.progress = Block(progress); self.reply.addWidget(self.progress, 0, Qt.AlignmentFlag.AlignLeft)

        self.error_label = text_label('', 'replyText'); error = QWidget(); el = QVBoxLayout(error); el.setContentsMargins(0, 0, 0, 0); el.setSpacing(10)
        el.addWidget(self.error_label); again = QPushButton(tr('Tentar de novo')); again.setObjectName('pillSmall'); again.setFixedHeight(34)
        again.setCursor(Qt.CursorShape.PointingHandCursor); again.clicked.connect(lambda: page.analyse_again(self.link))
        er = QHBoxLayout(); er.addWidget(again); er.addStretch(1); el.addLayout(er)
        self.error_block = Block(error); self.reply.addWidget(self.error_block)

        busy = QWidget(); bl = QVBoxLayout(busy); bl.setContentsMargins(0, 0, 0, 0); bl.setSpacing(10)
        self.busy_label = text_label('', 'replyText'); bl.addWidget(self.busy_label)
        br = QHBoxLayout(); br.setSpacing(10)
        self.add_button = QPushButton(tr('Colocar na fila')); self.add_button.setObjectName('pillSmallPrimary'); self.add_button.setFixedHeight(34)
        self.add_button.clicked.connect(self.queue_link)
        look = QPushButton(tr('Ver a fila')); look.setObjectName('pillSmall'); look.setFixedHeight(34); look.clicked.connect(lambda: self.window.show_queue_sheet())
        for button in (self.add_button, look): button.setCursor(Qt.CursorShape.PointingHandCursor); br.addWidget(button)
        br.addStretch(1); bl.addLayout(br); self.busy_block = Block(busy); self.reply.addWidget(self.busy_block)

    def after_landing(self, callback):
        """v1.0.6.1: the reply starts only once the message has arrived in its place (it never shows first)."""
        if self.landed: callback()
        else: self._after.append(callback)

    def land(self):
        if self.landed: return
        self.landed = True; waiting, self._after = self._after, []
        for callback in waiting:
            try: callback()
            except RuntimeError: pass

    def ask(self, text, choices):
        """Shows the question with one pill per choice: [(label, callback, primary)]."""
        while self.choices.count() > 1:
            item = self.choices.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        self.question_label.setText(text)
        for label, callback, primary in choices:
            button = QPushButton(label); button.setObjectName('choicePrimary' if primary else 'choice'); button.setFixedHeight(36)
            button.setCursor(Qt.CursorShape.PointingHandCursor); button.clicked.connect(callback)
            self.choices.insertWidget(self.choices.count() - 1, button)
        self.after_landing(lambda: self.question.appear(M.MICRO))   # v1.0.6.1: the reply waits for the message to arrive

    # ------------------------------------------------------------------ download of this exchange
    def track(self, item_id, values):
        self.item_id = item_id; self.state = 'running'
        for pill, text in zip(self.summary_pills, values): pill.setText(text); pill.setVisible(bool(text))
        self.mark.set_state('busy'); self.bar.set_value(0, True); self.bar.setFixedHeight(self.bar_height); self.bar.show()
        self.progress.appear(M.STAGGER); self.bar.draw_in(M.MICRO); self.poll.start(); self.follow()

    def follow(self):
        w = self.window; q = w.download_queue
        item = q.model.get(self.item_id) if (q.model and self.item_id) else None
        if item is None: self.poll.stop(); return
        status = item.get('status'); percent = item.get('percent')
        if status == 'completed': return self.finished(item)
        if status in ('failed', 'cancelled'): return self.failed(item)
        if q.active_id == self.item_id:
            transfer = getattr(q, 'transfer', None) or {}
            if q.phase == 'analyzing': text = tr('Preparando…')
            elif getattr(q, 'tail', False) or (percent or 0) >= 99.5: text = tr('Juntando e conferindo o arquivo…')
            else:
                bits = [tr('Baixando o áudio') if transfer.get('media_kind') == 'audio' else tr('Baixando o vídeo')]
                if transfer.get('speed'): bits.append(human_size(transfer['speed']) + '/s')
                eta = transfer.get('overall_eta', transfer.get('eta'))
                if eta: bits.append(tr('faltam {t}').format(t=human_duration(eta)))
                text = ' · '.join(bits)
        else:
            ahead = sum(1 for x in q.model.items if x['status'] in ('pending', 'running') and x['id'] != self.item_id and x.get('position', 0) <= item.get('position', 0))
            text = tr('Na fila · aguardando a vez') if not ahead else tr('Na fila · {n} antes deste').format(n=ahead)
        self.run_text.setText(text)
        self.pct.setText(f'{int(percent)}%' if percent is not None else '')
        self.bar.set_value((percent or 0) / 100.0, percent is None)

    def finished(self, item):
        if self.sticker is not None and self.state != 'done': return self.make_sticker(item)
        self.poll.stop(); self.state = 'done'
        self.bar.set_value(1.0); self.mark.set_state('done'); self.run_text.hide(); self.pct.setText('')
        path = item.get('path') or ''; size = ''
        try: size = human_size(Path(path).stat().st_size) if path and Path(path).is_file() else ''
        except OSError: size = ''
        bits = [tr('Concluído')] + [x for x in (self.summary_pills[1].text(), self.summary_pills[2].text(), size) if x]
        self.done_text.setText(' · '.join(bits)); self.done_text.show()
        self.done_path = path
        # the pills give their place to the buttons on the same line (same height: nothing jumps)
        for pill in self.summary_pills: pill.hide()
        for button in (self.play_button, self.reveal_button): button.show()
        self.retry_button.hide(); self.shrink_bar()
        # c036: "✓ Concluído · MP4 · 1080p · 8.2 MB" goes to the right end of the buttons' line
        self.tail.addWidget(self.mark); self.tail.addWidget(self.done_text); self.pct.hide()
        self.show_player(path)
        # c029: "Pronto. Salvo em Downloads." - the folder's name opens it
        folder = Path(path).parent.name if path else ''
        self.intro_label.say(tr('Pronto. Salvo em') + ' ', folder or tr('Downloads'), '.', on_link=self.reveal)
        if not self.intro.shown: self.intro.appear(0)
        self.page.exchange_changed(self)
        if hasattr(self.window, 'topbar'): self.window.mark_history_new()

    # ------------------------------------------------------------------ c040: the 10 seconds become the sticker
    def make_sticker(self, item):
        if self.maker is not None: return
        self.poll.stop(); self.state = 'making'
        clip = item.get('path') or ''
        self.run_text.setText(tr('Criando a figurinha…')); self.pct.setText(''); self.bar.set_value(0, True)
        from .sticker import StickerMaker
        self.maker = StickerMaker(clip, self.sticker['frame'], self.sticker['sound'], self, self.sticker.get('length'), self.sticker.get('offset') or 0.0)
        self.maker.done.connect(lambda path: self.sticker_made(clip, path))
        self.maker.failed.connect(lambda reason: self.sticker_failed(clip, reason))
        self.maker.start()

    def sticker_made(self, clip, path):
        self.maker = None; self.state = 'done'
        # the downloaded 10 seconds were only the material: the sticker stays, the clip goes
        try:
            if clip and Path(clip).resolve() != Path(path).resolve(): Path(clip).unlink(missing_ok=True)
        except OSError: pass
        self.bar.set_value(1.0); self.mark.set_state('done'); self.run_text.hide(); self.pct.setText('')
        try: size = human_size(Path(path).stat().st_size)
        except OSError: size = ''
        self.done_text.setText(' · '.join(x for x in (tr('Figurinha criada'), '512 × 512', size) if x)); self.done_text.show()
        self.done_path = path
        for pill in self.summary_pills: pill.hide()
        self.play_button.setText(tr('Abrir')); self.play_button.show(); self.reveal_button.show()
        self.retry_button.hide(); self.shrink_bar()
        self.tail.addWidget(self.mark); self.tail.addWidget(self.done_text); self.pct.hide()
        # c043: a line with personality (300 of them, none repeated until all are used); kept with this exchange
        if not getattr(self, 'sticker_line', None):
            from .personality import say
            self.sticker_line = say('sticker_success')
        self.intro_label.say(self.sticker_line)
        # c051 (user, 05/12): no more "? Como usar no WhatsApp" button; a small "?" beside the balloon, and only on the
        # first sticker ever made (later stickers go without it)
        if self.first_sticker_help(): QTimer.singleShot(M.SLOW + 250, self.show_help_dot)
        if not self.intro.shown: self.intro.appear(0)
        self.page.exchange_changed(self)
        if hasattr(self.window, 'topbar'): self.window.mark_history_new()

    def show_help(self):
        """c052: the "?" opens the WhatsApp tutorial (3 scenes); the old tooltip stays as the fallback."""
        try:
            from .tutorials import open_tutorial
            open_tutorial(self.window, 'wa', origin=getattr(self, 'help_dot', None)); return
        except Exception:
            pass
        from PySide6.QtWidgets import QToolTip
        anchor = getattr(self, 'help_dot', None) or self.help_button
        QToolTip.showText(anchor.mapToGlobal(anchor.rect().bottomLeft()), WHATSAPP_HELP, anchor)

    def first_sticker_help(self):
        store = getattr(self.window, 'store', None)
        try:
            if store is not None and store.get('sticker_help_seen', '0') == '1': return False
            if store is not None: store.set('sticker_help_seen', '1')
        except Exception:
            return False
        return True

    def show_help_dot(self):
        from .chat_widgets import animate, calm
        # c053 (user, 05/12): back where "Como usar no WhatsApp" was - beside "Mostrar na pasta" - as just a "?"
        if getattr(self, 'help_dot', None) is None:
            self.help_dot = HelpDot(None, 34); self.help_dot.clicked.connect(self.show_help)
            self.tail.insertWidget(self.tail.indexOf(self.reveal_button) + 1, self.help_dot)
        self.help_dot.show()
        if not calm():
            self.help_dot.level = 0.0
            animate(self.help_dot, M.FAST, lambda t: (setattr(self.help_dot, 'level', t), self.help_dot.update()), M.smooth())

    def place_help_dot(self):
        """c051 placed the "?" beside the balloon; c053 keeps it in the buttons' row (the layout places it)."""

    def eventFilter(self, obj, event):
        if obj is self.intro_label and event.type() in (QEvent.Type.Resize, QEvent.Type.Show): self.place_help_dot()
        return False

    def sticker_failed(self, clip, reason):
        self.maker = None; self.state = 'failed'
        self.mark.set_state('error'); self.run_text.hide(); self.pct.setText('')
        self.done_text.setText(tr('Não deu certo') + ' · ' + tr('a figurinha não foi criada')); self.done_text.setToolTip(reason or ''); self.done_text.show()
        self.done_path = clip
        self.intro_label.say(tr('Não consegui criar a figurinha. O trecho baixado ficou na pasta.'))
        for pill in self.summary_pills: pill.hide()
        self.reveal_button.show(); self.shrink_bar(); self.page.exchange_changed(self)

    def show_player(self, path):
        from .inline_player import InlinePlayer, playable
        if self.player is not None or not playable(path): return
        try: self.player = InlinePlayer(path, self.thumb.pixmap, CARD_W, getattr(self.window, 'store', None), joined=True)
        except Exception: self.player = None; return
        self.player_box.addWidget(self.player)
        self.card.setProperty('joinBottom', True); self.card.style().unpolish(self.card); self.card.style().polish(self.card)
        self.player_block.appear(M.STAGGER, kind='grow'); self.page.to_bottom()   # c036: open or folded, the same calm entry

    def shrink_bar(self):
        """The full bar folds away smoothly instead of disappearing at once."""
        height = self.bar_height
        if calm() or not self.isVisible(): self.bar.hide(); return
        def step(t): self.bar.setFixedHeight(max(0, int(round(height * (1 - t)))))
        animate(self.bar, M.FAST, step, M.smooth(), delay=M.QUICK, done=self.bar.hide)

    def failed(self, item):
        self.poll.stop(); self.state = 'failed'
        self.mark.set_state('error'); self.run_text.hide(); self.pct.setText('')
        from .i18n import message
        reason = message(item.get('error') or '') if item.get('status') == 'failed' else tr('Cancelado.')
        self.done_text.setText(tr('Não deu certo') + (' · ' + reason if reason else '')); self.done_text.show()
        if self.intro.shown: self.intro_label.say(tr('Não deu certo desta vez.'))   # c029
        for pill in self.summary_pills: pill.hide()
        self.retry_button.show(); self.shrink_bar()
        self.page.exchange_changed(self)

    def play(self):
        if self.done_path: QDesktopServices.openUrl(QUrl.fromLocalFile(self.done_path))

    def reveal(self):
        if not self.done_path: return
        try:
            from .desktop import reveal_file
            reveal_file(self.done_path)
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self.done_path).parent)))

    def retry(self):
        q = self.window.download_queue
        if self.item_id and q.model is not None:
            try: q.model.retry(self.item_id)
            except (OSError, ValueError, KeyError): return
            q.auto_run = True; q.user_paused = False; q.refresh(); q.schedule()
            self.state = 'running'; self.mark.set_state('busy'); self.done_text.hide(); self.run_text.show()
            self.bar.setFixedHeight(self.bar_height); self.bar.show()
            for button in self.done_buttons: button.hide()
            for pill in self.summary_pills: pill.setVisible(bool(pill.text()))
            self.poll.start(); self.page.exchange_changed(self)

    def queue_link(self):
        """While another download runs: this link goes to the queue with the current options."""
        w = self.window; q = w.download_queue
        if q.model is None: return
        before = {item['id'] for item in q.model.items}
        w.url.setText(self.link); q.add_current()
        new = [item['id'] for item in q.model.items if item['id'] not in before]
        if not new: return
        self.busy_block.vanish()
        self.track(new[-1], [w.kind.currentText(), w.container.currentText(), w.quality.currentText(), tr('Inteiro')])
        self.page.exchange_changed(self)

    def stop(self):
        self.poll.stop()
        if self.player is not None: self.player.stop()


class ChatDownloadPage(QWidget):
    CHIPS = (('Vídeo em 4K', 'video', 0), ('Só o áudio em MP3', 'audio', 0), ('Cortar um trecho', 'video', 1))

    def __init__(self, window):
        super().__init__(); self.window = window; self.setObjectName('mainPage')
        self.state = 'hero'; self.dock = 0.0; self.preset = None; self._moving = None
        self.ex = None; self.exchanges = []

        # thread (above the docked composer): every exchange stays, newest at the bottom
        self.thread = QScrollArea(self); self.thread.setWidgetResizable(True); self.thread.setFrameShape(QFrame.Shape.NoFrame)
        self.thread.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QWidget(); holder.setObjectName('mainPage'); self.thread.setWidget(holder)
        centre = QHBoxLayout(holder); centre.setContentsMargins(0, 0, 0, 0); centre.addStretch(1)
        self.column = QWidget(); self.column.setMaximumWidth(COLUMN); self.column.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        centre.addWidget(self.column); centre.addStretch(1)
        col = self.col = QVBoxLayout(self.column); col.setContentsMargins(6, 32, 0, 24); col.setSpacing(34)
        col.addStretch(1)
        self.shelf = QWidget(self); self.shelf.hide(); self.shelf_box = QVBoxLayout(self.shelf)   # shared blocks between exchanges
        self.build_shared()
        bar = self.thread.verticalScrollBar(); bar.rangeChanged.connect(self.keep_bottom)
        bar.sliderMoved.connect(lambda value: setattr(self, 'follow_bottom', value >= bar.maximum() - 40))
        self.thread.viewport().installEventFilter(self)

        # start screen
        self.headline = QLabel(tr('O que você quer baixar?'), self); self.headline.setObjectName('heroTitle'); self.headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.composer = Composer(tr('Cole o link de um vídeo ou de uma playlist'), tr('Colar vários links')); self.composer.setParent(self)
        self.composer.sent.connect(self.send); self.composer.plus.connect(lambda: window.download_queue.show_batch())
        from .chat_widgets import ComposerRest
        self.rester = ComposerRest(self)   # c025: the box rests as a small line after the first link
        self.chips = QWidget(self); chips = QHBoxLayout(self.chips); chips.setContentsMargins(0, 0, 0, 0); chips.setSpacing(8); chips.addStretch(1)
        for title, kind, part in self.CHIPS:
            chips.addWidget(Chip(tr(title), lambda checked=False, k=kind, p=part: self.use_preset(k, p)))
        chips.addStretch(1)
        self.hint = QLabel(tr('Vídeos, playlists e músicas do YouTube, Instagram, Vimeo e outros sites.'), self)
        self.hint.setObjectName('replyMuted'); self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        from .tutorials import attach_peek
        attach_peek(self, window, 'bx', 'download')   # c052
        self.recent = QWidget(self); recent = QVBoxLayout(self.recent); recent.setContentsMargins(0, 0, 0, 0); recent.setSpacing(10)
        head = QHBoxLayout(); title = QLabel(tr('Baixados recentemente')); title.setObjectName('sectionMuted'); head.addWidget(title); head.addStretch(1)
        more = QPushButton(tr('Ver todos →')); more.setObjectName('linkButton'); more.setCursor(Qt.CursorShape.PointingHandCursor)
        more.clicked.connect(lambda: window.navigate('history')); head.addWidget(more); recent.addLayout(head)
        self.recent_grid = QGridLayout(); self.recent_grid.setHorizontalSpacing(12); recent.addLayout(self.recent_grid)
        self.refresh_recent(); self.place()

    def __getattr__(self, name):
        """The parts of the current exchange (p.think, p.progress, p.item_id, p.follow, …) read through the page."""
        ex = self.__dict__.get('ex')
        if ex is not None:
            try: return getattr(ex, name)
            except AttributeError: pass
        raise AttributeError(name)

    # ------------------------------------------------------------------ shared option blocks (move to the current exchange)
    def build_shared(self):
        w = self.window; shelf = self.shelf_box
        from .visuals import icon
        options = QWidget(); box = QVBoxLayout(options); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(12)
        # v1.0.6.1 (approved mockup): one card with the four choices side by side, each control only as wide as it
        # needs and always the same width (so the card never changes with the video); labels above each one
        grid = QFrame(); grid.setObjectName('chatCard'); cells = QHBoxLayout(grid); cells.setContentsMargins(0, 0, 0, 0); cells.setSpacing(0)
        grid.setFixedWidth(CARD_W); self.options_grid = grid
        self.kind_segments = Segments([tr('Vídeo'), tr('Áudio')]); self.kind_segments.changed.connect(lambda i: w.kind.setCurrentIndex(i))
        w.kind.currentIndexChanged.connect(lambda i: (self.kind_segments.set_index(i), self.refresh_summary()))
        self.quality_button = ComboMenuButton(w.quality); self.format_button = ComboMenuButton(w.container)
        self.quality_button.setFixedHeight(34); self.format_button.setFixedHeight(34)   # c035: the same height as the segmented choices
        self.part_caps = caps(tr('Parte do vídeo'))
        self.part_segments = Segments([tr('Inteiro'), tr('Trecho')]); self.part_segments.changed.connect(lambda i: w.partial_controls.mode.setCurrentIndex(i))
        w.partial_controls.mode.currentIndexChanged.connect(self.part_changed)
        # c040 (canvas "Figurinha com som — como fica no app"): "Baixar como" is a menu - Vídeo, Áudio or Figurinha.
        # The side-by-side buttons stay behind it (hidden), still tied to the window's choice.
        self.sticker_mode = False
        self.kind_combo = QComboBox(self); self.kind_combo.hide()
        for text in (tr('Vídeo'), tr('Áudio'), tr('Figurinha')): self.kind_combo.addItem(text)
        self.kind_button = ComboMenuButton(self.kind_combo); self.kind_button.setFixedHeight(34)
        self.kind_combo.currentIndexChanged.connect(self.kind_picked)
        w.kind.currentIndexChanged.connect(self.kind_followed)
        self.fit_combo = QComboBox(self); self.fit_combo.hide()
        for text in (tr('Recortar quadrado'), tr('Encaixar inteiro')): self.fit_combo.addItem(text)
        self.fit_combo.setToolTip(tr('Recortar quadrado: só o que está no quadrado. Encaixar inteiro: o vídeo todo, com um fundo desfocado.'))
        self.fit_button = ComboMenuButton(self.fit_combo); self.fit_button.setFixedHeight(34)
        from .switch import Switch
        self.sound_switch = Switch(tr('Do vídeo')); self.sound_switch.setChecked(True); self.sound_switch.setFixedHeight(34)
        self.sound_switch.setAccessibleName(tr('Som da figurinha')); self.sound_switch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.option_cells = []
        for index, (title, control) in enumerate(((caps(tr('Baixar como')), self.kind_button), (caps(tr('Qualidade')), self.quality_button),
                                                  (caps(tr('Formato')), self.format_button), (self.part_caps, self.part_segments),
                                                  (caps(tr('Como cabe')), self.fit_button), (caps(tr('Som')), self.sound_switch))):
            cell = QFrame(); cell.setObjectName('chatCardCell' if index else 'plainCell'); lay = QVBoxLayout(cell); lay.setContentsMargins(12, 10, 12, 10); lay.setSpacing(7)
            # c035: four equal columns, each control filling its column (no free space at the side)
            lay.addWidget(title); lay.addWidget(control); cells.addWidget(cell, 1); self.option_cells.append(cell)
            if index == 0: lay.addWidget(self.kind_segments); self.kind_segments.hide()
            if index == 3: self.part_cell = cell
            if index >= 4: cell.hide()
        self.fit_cell, self.sound_cell = self.option_cells[4], self.option_cells[5]
        box.addWidget(grid, 0, Qt.AlignmentFlag.AlignLeft)
        self.part_sum = QLabel()   # (kept for compatibility; the card shows the duration)

        part = QFrame(); part.setObjectName('chatCard'); part_box = QVBoxLayout(part); part_box.setContentsMargins(14, 12, 14, 10); part_box.setSpacing(8)
        self.trim_card = part; part.setFixedWidth(CARD_W)   # same edges as the cards above (no extra width)
        trim = QWidget(); tb = QVBoxLayout(trim); tb.setContentsMargins(0, 4, 0, 4); tb.setSpacing(8)
        self.strip = FilmStrip(self); tb.addWidget(self.strip)
        self.ticks = QWidget(); self.ticks.setFixedHeight(16); tb.addWidget(self.ticks); self.tick_labels = []
        for _ in range(5):
            label = QLabel(self.ticks); label.setObjectName('monoTick'); self.tick_labels.append(label)
        controls = QHBoxLayout(); controls.setSpacing(8)
        self.start_box = TimeBox(tr('Início'), lambda: self.nudge('start', -5), lambda: self.nudge('start', 5), lambda v: self.typed('start', v)); controls.addWidget(self.start_box)
        arrow = QLabel('→'); arrow.setObjectName('replyMuted'); controls.addWidget(arrow)
        self.end_box = TimeBox(tr('Fim'), lambda: self.nudge('end', -5), lambda: self.nudge('end', 5), lambda v: self.typed('end', v)); controls.addWidget(self.end_box)
        self.duration_label = QLabel(); self.duration_label.setObjectName('cardMeta'); controls.addWidget(self.duration_label); controls.addStretch(1)
        self.preview_button = QPushButton(tr('Assistir')); self.preview_button.setToolTip(tr('Assistir trecho'));   # short: room for 1:30:00 in the boxes
        self.preview_button.setObjectName('pillSmall'); self.preview_button.setFixedHeight(32)
        self.preview_button.setIcon(icon('play')); self.preview_button.clicked.connect(self.watch_clip); controls.addWidget(self.preview_button)
        tb.addLayout(controls); self.trim = trim; part_box.addWidget(trim)
        for field in (w.partial_controls.start, w.partial_controls.end): field.textChanged.connect(self.clip_changed)
        box.addWidget(part, 0, Qt.AlignmentFlag.AlignLeft); part.hide()

        # c040: the sticker editor (the 10 seconds, the preview and the square) opens in the same place as the clip editor
        from .sticker import StickerEditor
        self.sticker = StickerEditor(CARD_W); self.sticker.changed.connect(self.refresh_badge)
        self.sticker.on_duration = self.learned_duration
        self.fit_combo.currentIndexChanged.connect(lambda i: self.sticker.set_fit(i == 1))
        self.sound_switch.toggled.connect(self.sticker.set_sound)
        box.addWidget(self.sticker, 0, Qt.AlignmentFlag.AlignLeft); self.sticker.hide()

        actions_row = QWidget(); actions_row.setFixedWidth(CARD_W)   # "Formato manual" ends on the same edge
        actions = QHBoxLayout(actions_row); actions.setContentsMargins(0, 0, 0, 0); actions.setSpacing(12)
        self.start_button = QPushButton(tr('Baixar')); self.start_button.setObjectName('pillPrimaryMid'); self.start_button.setFixedHeight(38)
        self.start_button.setIcon(icon('download', color=T('on_accent'))); self.start_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_button.clicked.connect(lambda: self.start(True)); actions.addWidget(self.start_button)
        self.start_button.setFixedWidth(CARD_W // 4 - 12)   # c035: the buttons line up with the columns of the card above
        self.queue_button = QPushButton(tr('Adicionar à fila')); self.queue_button.setObjectName('pillGhostMid'); self.queue_button.setFixedHeight(38)
        self.queue_button.setCursor(Qt.CursorShape.PointingHandCursor); self.queue_button.clicked.connect(lambda: self.start(False)); actions.addWidget(self.queue_button)
        self.queue_button.setFixedWidth(CARD_W // 4 - 12)
        self.folder_link = QPushButton(); self.folder_link.setObjectName('linkMuted'); self.folder_link.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_link.setToolTip(tr('Escolher pasta')); self.folder_link.clicked.connect(w.choose_destination); actions.addWidget(self.folder_link)
        actions.addStretch(1)
        self.manual_link = QPushButton(tr('Formato manual')); self.manual_link.setObjectName('linkMuted'); self.manual_link.setCursor(Qt.CursorShape.PointingHandCursor)
        self.manual_link.setToolTip(tr('Escolher um formato manualmente (opções avançadas)')); self.manual_link.clicked.connect(self.toggle_manual)
        actions.addWidget(self.manual_link); self.manual_link.hide()   # c035: "Formato manual" leaves the card (kept for later)
        box.addWidget(actions_row, 0, Qt.AlignmentFlag.AlignLeft)
        self.options_note = text_label('', 'replyMuted'); self.options_note.hide(); box.addWidget(self.options_note)
        w.destination.textChanged.connect(self.refresh_folder); self.refresh_folder()
        self.options = Block(options); shelf.addWidget(self.options)

        # v1.0.6.1: the playlist is its own card (approved mockup); the options card under it is the same as for one video
        self.playlist_mode = False; self.playlist_marked = 0
        self.picker = PlaylistPicker(self)
        self.playlist = Block(self.picker); shelf.addWidget(self.playlist)

        self.manual_holder = QWidget(); self.manual_box = QVBoxLayout(self.manual_holder); self.manual_box.setContentsMargins(0, 0, 0, 0)
        self.manual = Block(self.manual_holder); shelf.addWidget(self.manual)
        self.shared = (self.options, self.playlist, self.manual)

    def shelve(self):
        """The option blocks leave the exchange (they belong to the current one only)."""
        for block in self.shared:
            block.vanish()
            if block.parentWidget() is not self.shelf: self.shelf_box.addWidget(block)

    def lend(self, block):
        ex = self.ex
        if ex is None: return
        if ex.reply.indexOf(block) < 0: ex.reply.insertWidget(ex.slot + sum(1 for b in self.shared if ex.reply.indexOf(b) >= 0), block)

    # ------------------------------------------------------------------ geometry (hero ⇄ docked)
    def resizeEvent(self, event):
        super().resizeEvent(event); self.place()

    def composer_width(self, t):
        return min(self.width() - 48, int(680 + (COLUMN - 680) * t))

    def place(self):
        w, h = self.width(), self.height(); t = self.dock
        width = self.composer_width(t); ch = 58
        hero_top = max(150, int(h * 0.36)); docked_top = h - ch - 22
        top = int(hero_top + (docked_top - hero_top) * t)
        self.place_composer(QRect(int((w - width) / 2), top, width, ch))
        # the conversation has exactly the width of the docked box, so the mark lines up with its left edge
        self.column.setFixedWidth(max(320, self.composer_width(1.0)))
        self.headline.setGeometry(0, hero_top - 76 - int(20 * t), w, 44)
        lift = 0 if HERO_CHIPS else 44   # c030: without the suggestions the hint and the recents move up into their place
        self.chips.setGeometry(int((w - 680) / 2), top + ch + 16 + int(10 * t), 680, 34)
        self.hint.setGeometry(0, top + ch + 60 - lift + int(10 * t), w, 20)
        from .tutorials import place_peek   # c052: "Ver como funciona" under the hint, until the first download
        below = place_peek(self, top + ch + 92 - lift + int(10 * t), max(0.0, 1 - t * 1.8), self.set_opacity)
        rw = min(COLUMN, w - 48); self.recent.setGeometry(int((w - rw) / 2), top + ch + 104 - lift + below + int(16 * t), rw, max(0, h - (top + ch + 104 - lift + below) - 12))
        # c035: the conversation runs under the box and fades into the floor behind it (it was cut at the box's top edge);
        # the column keeps the same room at its end, so the last message still stops above the box
        self.thread.setGeometry(0, 0, w, h); under = h - max(0, docked_top - 8)
        if self.col.contentsMargins().bottom() != 24 + under: self.col.setContentsMargins(6, 32, 0, 24 + under)
        gone = max(0.0, 1 - t * 1.8)   # v1.0.6.1: the start screen is gone before the box arrives (nothing crosses it)
        for widget, base in ((self.headline, gone), (self.chips, gone if HERO_CHIPS else 0), (self.hint, gone), (self.recent, gone if getattr(self, 'has_recent', False) else 0), (self.thread, t)):
            self.set_opacity(widget, base)
        self.composer.raise_()
        floor = getattr(self.composer, 'shadow', None)
        if floor is not None: floor.stackUnder(self.composer)   # c035: the floor stays between the conversation and the box
        backdrop = getattr(self.window, 'backdrop', None)   # c054: the dots step back with the box going down
        if backdrop is not None: backdrop.follow(self, sent=t, travel=docked_top - hero_top)

    def place_composer(self, open_rect):
        """c025: the box in its fixed band at the bottom - open, or resting as a small line (ComposerRest)."""
        rester = self.__dict__.get('rester')
        r = rester.shape(open_rect) if rester is not None else open_rect
        self.composer.setFixedHeight(max(1, r.height())); self.composer.setGeometry(r)

    def set_opacity(self, widget, value):
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        if widget is self.thread: widget.setVisible(value > 0.01); return   # never an effect over the conversation
        if not fades():   # v1.0.6.1: the Mac fades a picture of the widget (no graphics effect)
            snapshot_fade(self, widget, value); return
        widget.setVisible(value > 0.01)
        if value >= 0.999:
            if widget.graphicsEffect() is not None: widget.setGraphicsEffect(None)
            return
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect): effect = QGraphicsOpacityEffect(widget); widget.setGraphicsEffect(effect)
        effect.setOpacity(max(0.0, value))

    def set_dock(self, docked, animate_it=True):
        target = 1.0 if docked else 0.0
        if self._moving is not None: self._moving.stop(); self._moving = None
        self.composer.hero = not docked; self.composer.refresh_send(); self.composer.update()
        if not animate_it or calm() or not self.isVisible():
            self.dock = target; self.place(); return
        start = self.dock
        self._moving = animate(self, M.MEDIUM, lambda t: (setattr(self, 'dock', start + (target - start) * t), self.place()), M.smooth(),
                               done=lambda: setattr(self, '_moving', None))
        rester = self.__dict__.get('rester')
        if docked and rester is not None: rester.dock_with(M.MEDIUM, M.smooth())   # c026: down and into the pill together

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.Type.Wheel:   # scrolling up stops the "follow the newest" behaviour
            bar = self.thread.verticalScrollBar()
            QTimer.singleShot(0, lambda: setattr(self, 'follow_bottom', bar.value() >= bar.maximum() - 40))
        return False

    def keep_bottom(self, low, high):
        """While the newest exchange grows, the conversation follows it (unless the user scrolled up)."""
        if getattr(self, 'follow_bottom', True): self.thread.verticalScrollBar().setValue(high)

    def to_bottom(self):
        from .chat_widgets import glide_to_bottom
        self.follow_bottom = True; bar = self.thread.verticalScrollBar(); glide_to_bottom(bar, self)   # c035: smooth, no jump
        QTimer.singleShot(M.SLOW, lambda: glide_to_bottom(bar, self, M.FAST) if getattr(self, 'follow_bottom', True) else None)

    def exchange_changed(self, ex):
        if ex is self.ex: self.state = ex.state

    # ------------------------------------------------------------------ actions
    def use_preset(self, kind, part):
        w = self.window; self.preset = (kind, part)
        index = w.kind.findData(kind)
        if index >= 0: w.kind.setCurrentIndex(index)
        if kind == 'audio':
            fmt = w.container.findText('MP3')
            if fmt >= 0: w.container.setCurrentIndex(fmt)
        w.partial_controls.mode.setCurrentIndex(part)
        self.composer.field.setFocus()

    def send(self):
        w = self.window; text = self.composer.field.text().strip()
        if not text:
            from PySide6.QtWidgets import QApplication
            text = QApplication.clipboard().text().strip()
            if not text: self.composer.field.setFocus(); return
        from .catalog import validate_url
        try: validate_url(text)
        except ValueError as exc:
            from PySide6.QtWidgets import QMessageBox
            from .i18n import message as translate_dialog_message
            QMessageBox.warning(self, tr('Link inválido'), translate_dialog_message(str(exc))); return
        from .tutorials import mark_used
        mark_used(w, 'download')   # c052: the first link: the small scene goes for good
        cut = cut_youtube_id(text)
        if cut is not None:   # v1.0.6.1: a link cut while copying failed later in the queue ("não foi possível analisar")
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, tr('Link incompleto'), tr('Esse link do YouTube parece cortado: o código do vídeo tem {n} caracteres, e o normal são 11. Copie o link de novo.').format(n=cut)); return
        self.last_link = text
        if w.analysis_running(): return   # one analysis at a time (a download may run meanwhile)
        from .playlists import mixed_video_playlist
        if mixed_video_playlist(text):
            # a video inside a playlist or a Mix: the question is part of the conversation (no dialog)
            self.begin(text, think=False); self.state = self.ex.state = 'question'
            if is_mix(text):
                self.ex.ask(tr('Esse vídeo está num Mix do YouTube (uma lista automática, que não tem fim). O que você quer baixar?'),
                            [(tr('Os próximos 20 do Mix'), lambda: self.choose(text, 'mix', 20), True),
                             (tr('50 do Mix'), lambda: self.choose(text, 'mix', 50), False),
                             (tr('Só este vídeo'), lambda: self.choose(text, 'video'), False)])
            else:
                self.ex.ask(tr('Esse link tem um vídeo e uma playlist. O que você quer baixar?'),
                            [(tr('A playlist completa'), lambda: self.choose(text, 'playlist'), True),
                             (tr('Só este vídeo'), lambda: self.choose(text, 'video'), False)])
            return
        w.url.setText(text)
        w.analyze()   # analysis_started() turns the link into a message

    def choose(self, link, scope, limit=None):
        """The answer to the playlist/Mix question: the analysis starts inside the same exchange."""
        w = self.window; ex = self.ex
        if ex is None or ex.link != link or w.analysis_running(): return
        ex.question.vanish(); self._answering = ex
        if scope in ('mix', 'playlist'): link = public_mix(link)
        w.url.setText(link); w.analyze(scope, limit)
        self._answering = None

    def begin(self, link, think=True):
        """A new exchange at the bottom of the conversation; the earlier ones stay above it."""
        self.shelve(); self.options_note.hide()
        ex = Exchange(self, link, source_name(link))
        self.col.insertWidget(self.col.count() - 1, ex); self.exchanges.append(ex); self.ex = ex
        self.state = 'thinking'; self.composer.field.clear()
        self.set_dock(True); self.composer.set_busy(think)
        self.to_bottom(); self.fly(ex)
        ex.bot_block.shown = True; ex.bot_block.show(); ex.avatar.prepare()
        # the mark answers right after the message lands, then "Analisando…"
        from .chat_widgets import SPRING_ENTRY
        ex.after_landing(lambda: (ex.avatar.pop(M.STAGGER), think and ex.state == 'thinking' and (ex.intro_label.start_typing(), ex.intro.appear(M.MICRO, kind='spring_out' if SPRING_ENTRY else None))))   # c029: the dots in the reply's balloon

    def analysis_started(self, url):
        """Any analysis of the window (the box here, Histórico → baixar de novo, …) becomes an exchange."""
        self.last_link = url
        ex = getattr(self, '_answering', None)
        if ex is not None and ex is self.ex and url in (ex.link, public_mix(ex.link)):   # the answer to the question: same exchange, now thinking
            self.state = ex.state = 'thinking'; self.composer.set_busy(True); ex.intro_label.start_typing(); ex.intro.appear(0); self.to_bottom(); return
        self.begin(url)

    def fly(self, ex):
        """The sent link rises from the box to its place in the conversation, like a message being sent.
        v1.0.6.1: the message is held invisible in its place while its (transparent) picture flies: never twice.
        On the first message the box first glides down (the start screen fades), then the link leaves it; the
        reply waits for the landing (Exchange.after_landing)."""
        from .chat_widgets import picture, SPRING_ENTRY, MOTIONS
        block = ex.user_block; bubble = ex.bubble
        if SPRING_ENTRY and not calm() and self.isVisible():
            # c034 (canvas "Chat-mola" / "Refero"): the message springs in from the right at its place; the reply
            # waits for it to land, as before
            first = self.dock < 0.5; delay = M.FAST if first else 0
            block.shown = False; block.appear(delay, kind='spring_in', depth=first)   # c054d: the first one settles with the dots
            from .chat_widgets import REPLY_AFTER   # c054f: the reply after your message has its place (it was pushed down)
            QTimer.singleShot(delay + REPLY_AFTER, lambda: ex in self.exchanges and ex.land())   # c037: the reply follows the message, as in a conversation
            return
        block.shown = True; block.show(); block.settle()
        if calm() or not self.isVisible(): ex.land(); return
        bubble.hold(True); tries = [0]
        first = self.dock < 0.5

        def give_up():
            bubble.hold(False); ex.land()

        def launch():
            if ex not in self.exchanges: give_up(); return
            bar = self.thread.verticalScrollBar(); bar.setValue(bar.maximum())
            if not bubble.isVisible() or bubble.width() <= 0:
                tries[0] += 1   # the conversation is still appearing - wait for it
                if tries[0] < 30: QTimer.singleShot(16, launch)
                else: give_up()
                return
            bubble.hold(False); pm = picture(bubble); bubble.hold(True)   # same event: never painted in between
            ghost = Ghost(self, pm); ghost.opacity = 0.0
            field = self.mapFromGlobal(self.composer.field.mapToGlobal(self.composer.field.rect().topLeft()))
            start = QPointF(field.x() - 14, self.composer.y() + (self.composer.height() - ghost.height()) / 2)
            ghost.move(int(start.x()), int(start.y())); ghost.show(); ghost.raise_(); self.composer.raise_(); ghost.raise_()

            def step(t):
                target = self.mapFromGlobal(bubble.mapToGlobal(bubble.rect().topLeft()))   # follows the conversation if it scrolls meanwhile
                x = start.x() + (target.x() - start.x()) * t; y = start.y() + (target.y() - start.y()) * t
                ghost.move(int(round(x)), int(round(y))); ghost.opacity = min(1.0, t * 3.0); ghost.update()

            def land():
                bubble.hold(False); ghost.hide(); ghost.deleteLater(); ex.land()
            animate(self, M.MESSAGE, step, M.smooth(), done=land)
        QTimer.singleShot(M.FAST if first else 0, launch)

    def offer(self, url):
        """A link sent by the Companion ("abrir no Horizonte"): it waits in the box, nothing starts."""
        if self.state == 'hero': self.new_conversation()
        self.composer.field.setText(url); self.composer.field.setFocus()

    def side_finished(self, received):
        """The analysis that ran beside a download ended."""
        if self.state == 'thinking' and not received: self.show_error('')

    def on_finished(self):
        """The worker ended: an analysis that never answered becomes an error in the reply."""
        w = self.window
        if self.state == 'thinking' and not w.busy() and not w.analysis_running():
            QTimer.singleShot(0, lambda: self.state == 'thinking' and not w.busy() and not w.analysis_running() and self.show_error(''))

    def new_conversation(self):
        """A clean start (the downloads go on in the queue; the conversation is cleared)."""
        self.shelve()
        for ex in self.exchanges: ex.stop(); ex.hide(); self.col.removeWidget(ex); ex.deleteLater()
        self.exchanges = []; self.ex = None; self.state = 'hero'
        self.composer.set_busy(False); self.composer.field.clear()
        self.refresh_recent(); self.set_dock(False); self.composer.field.setFocus()

    def analyse_again(self, link=None):
        link = link or getattr(self, 'last_link', '')
        if link: self.composer.field.setText(link); self.send()

    # ------------------------------------------------------------------ events from the window
    def on_event(self, item):
        if self.state != 'thinking' or self.ex is None: return
        event = item.get('event')
        if event == 'catalog': self.show_video()
        elif event == 'playlist': self.show_playlist()
        elif event == 'error': self.show_error(item.get('message') or '')

    def show_video(self):
        w = self.window; catalog = w.catalog or {}; ex = self.ex
        self.state = ex.state = 'options'; self.composer.set_busy(False)
        ex.think.vanish()
        self.leave_sticker()   # c040: a new video starts as a video (the sticker of the previous one is not carried over)
        ex.video_title.setText(catalog.get('title') or '')
        url = catalog.get('thumbnail')
        if url:
            ex.thumb.set_image(w.thumbnails.cached(url)); w.thumbnails.load(url, ex.thumb.set_image)
            self.strip.pixmap = w.thumbnails.cached(url) or None
            w.thumbnails.load(url, lambda pixmap: (setattr(self.strip, 'pixmap', pixmap if pixmap is not None and not pixmap.isNull() else None), self.strip.update()))
        for text in self.video_pills(catalog):
            pill = QLabel(text); pill.setObjectName('softPill'); ex.pills.insertWidget(ex.pills.count() - 1, pill)
        preset = self.preset
        if self.preset:
            kind, part = self.preset; self.preset = None
            index = w.kind.findData(kind)
            if index >= 0: w.kind.setCurrentIndex(index)
            w.partial_controls.mode.setCurrentIndex(part)
            if kind == 'audio':
                fmt = w.container.findText('MP3')
                if fmt >= 0: w.container.setCurrentIndex(fmt)
            elif part == 0:   # "Vídeo em 4K": the highest quality up to 2160p
                self.pick_quality(2160)
        else:
            self.apply_defaults()
            # v1.0.6.1: every new video starts whole - the clip of the previous one is not carried over
            w.partial_controls.mode.setCurrentIndex(0)
            total = self.total()
            if total: self.set_clip(0, min(60, int(total)))
        self.set_playlist_mode(False)
        self.kind_segments.set_index(w.kind.currentIndex()); self.part_segments.set_index(w.partial_controls.mode.currentIndex())
        ex.intro_label.setText(tr('Achei o vídeo. Como você quer baixar?'))
        self.refresh_summary(); self.part_changed()
        self.lend(self.options)
        ex.after_landing(lambda: (ex.intro.shown or ex.intro.appear(0), ex.video.appear(M.MICRO, kind='grow'), self.options.appear(M.MICRO + M.STAGGER, kind='grow')))   # c029: the cards after the sentence
        self.place_ticks(); self.to_bottom()
        from .settings_panel import defaults
        if defaults(w.store)['direct'] and not preset and w.partial_controls.mode.currentIndex() == 0:
            ex.after_landing(lambda: QTimer.singleShot(0 if calm() else M.SLOW + M.MICRO, lambda: self.state == 'options' and self.start(True)))   # "Baixar direto com os padrões"

    def apply_defaults(self):
        """Configurações › Baixar: the format and the quality that come marked."""
        from .settings_panel import defaults
        w = self.window; values = defaults(w.store)
        wanted = values['audio'] if w.kind.currentData() == 'audio' else values['video']
        index = w.container.findData(wanted)
        if index >= 0 and index != w.container.currentIndex(): w.container.setCurrentIndex(index)
        if w.kind.currentData() != 'audio': self.pick_quality(values['quality'])

    def pick_quality(self, limit):
        """The highest quality up to `limit` (None = the best available)."""
        w = self.window
        if not limit: w.quality.setCurrentIndex(0); return
        heights = [(w.quality.itemData(i), i) for i in range(w.quality.count()) if isinstance(w.quality.itemData(i), int)]
        below = [pair for pair in heights if pair[0] <= limit]
        if below: w.quality.setCurrentIndex(max(below)[1])
        elif heights: w.quality.setCurrentIndex(min(heights)[1])

    def video_pills(self, catalog):
        w = self.window; pills = []
        heights = [w.quality.itemData(i) for i in range(w.quality.count()) if isinstance(w.quality.itemData(i), int)]
        if heights:
            top = max(heights); pills.append(tr('Até {h}p').format(h=top) + (' (4K)' if top >= 2160 else ''))
        language = catalog.get('language') or catalog.get('audio_language')
        if language: pills.append(tr('Áudio: {l}').format(l=language))
        return pills

    def show_playlist(self):
        w = self.window; data = w.playlist or {}; ex = self.ex
        self.state = ex.state = 'options'; self.composer.set_busy(False); ex.think.vanish()
        count = data.get('count') or len(data.get('items') or [])
        ex.intro_label.setText(tr('É uma playlist com {n} vídeos. Todos já vêm marcados — toque num vídeo para tirar.').format(n=count) if count
                               else tr('É uma playlist. Toque num vídeo para tirar.'))
        w.playlist_panel.hide()   # the old table stays behind the scenes (its marks are the picker's marks)
        self.picker.load(); self.set_playlist_mode(True)
        self.kind_segments.set_index(w.kind.currentIndex()); self.refresh_summary()
        self.lend(self.playlist); self.lend(self.options)
        ex.after_landing(lambda: (ex.intro.shown or ex.intro.appear(0), self.playlist.appear(M.MICRO, kind='grow'), self.options.appear(M.MICRO + M.STAGGER, kind='grow'), self.to_bottom()))

    def set_playlist_mode(self, on):
        """The options card serves both: a playlist has no "Parte do vídeo" nor manual format."""
        self.playlist_mode = on
        if on: self.leave_sticker()
        item = self.kind_combo.model().item(2)
        if item is not None: item.setEnabled(not on)   # c040: a playlist has no sticker
        self.part_cell.setVisible(not on); self.manual_link.setVisible(False)
        if on: self.trim_card.hide(); self.window.partial_controls.mode.setCurrentIndex(0)
        else: self.start_button.setEnabled(True); self.queue_button.setEnabled(True)
        self.playlist_counted(self.playlist_marked)

    def playlist_counted(self, n):
        self.playlist_marked = n
        if not getattr(self, 'playlist_mode', False): return
        self.start_button.setText(tr('Marque ao menos um') if n == 0 else (tr('Baixar 1 vídeo') if n == 1 else tr('Baixar {n} vídeos').format(n=n)))
        self.start_button.setEnabled(n > 0); self.queue_button.setEnabled(n > 0)

    def show_error(self, text):
        from .i18n import message
        ex = self.ex
        if ex is None: return
        self.state = ex.state = 'error'; self.composer.set_busy(False); ex.think.vanish(); ex.intro.vanish()
        ex.error_label.setText(tr('Não consegui analisar este link.') + ('\n' + message(text) if text else ''))
        ex.after_landing(lambda: (ex.error_block.appear(0), self.to_bottom()))

    # ------------------------------------------------------------------ options
    def learned_duration(self, seconds):
        """c046: the sticker preview measured a duration the site did not give (Instagram Reels)."""
        catalog = self.window.catalog
        if isinstance(catalog, dict) and not catalog.get('duration'): catalog['duration'] = seconds

    def total(self):
        try: return float((self.window.catalog or {}).get('duration') or 0)
        except (TypeError, ValueError): return 0.0

    def clip_values(self):
        from .partial_download import seconds
        controls = self.window.partial_controls
        try: return float(seconds(controls.start.text())), float(seconds(controls.end.text()))
        except (ValueError, TypeError): return 0.0, min(60.0, self.total())

    def set_clip(self, start, end):
        from .partial_download import timestamp
        controls = self.window.partial_controls
        controls.start.setText(timestamp(start)); controls.end.setText(timestamp(end))

    def nudge(self, which, delta):
        total = self.total(); a, b = self.clip_values()
        if which == 'start': a = max(0, min(a + delta, b - 1))
        else: b = min(total if total > 0 else b + delta, max(b + delta, a + 1))
        self.set_clip(a, b)

    def typed(self, which, value):
        """A time typed in Início / Fim (v1.0.6.1). Kept inside the video and before/after the other end."""
        total = self.total(); a, b = self.clip_values()
        if value is not None:
            if total: value = max(0.0, min(value, total))
            if which == 'start': a = min(value, max(0.0, b - 1))
            else: b = max(value, a + 1)
            self.set_clip(a, b)
        box = self.start_box if which == 'start' else self.end_box
        a, b = self.clip_values(); box.value.setText(mmss(a if which == 'start' else b)); self.refresh_summary()

    def part_changed(self, *unused):
        w = self.window; clip = w.partial_controls.mode.currentIndex() == 1
        self.part_segments.set_index(1 if clip else 0)
        if clip:
            a, b = self.clip_values(); total = self.total()
            if total and (b <= a or b > total or (a, b) == (0.0, 10.0)): self.set_clip(0, min(60, int(total)))  # default: first minute
        # c038 (canvas "Pulos parte 2"): the editor opens and closes without squashing (it used to be squeezed
        # while opening and to vanish in one frame when closing)
        from .chat_widgets import swing
        card = self.trim_card
        if getattr(self, 'sticker_mode', False): clip = False   # c040: the sticker has its own editor
        if clip and card.isHidden(): swing(card, True)
        elif not clip and not card.isHidden(): swing(card, False)
        self.refresh_summary()

    def clip_changed(self, *unused):
        self.strip.update(); self.refresh_summary()

    def place_ticks(self):
        total = self.total(); width = max(1, self.ticks.width() or self.strip.width())
        for index, label in enumerate(self.tick_labels):
            fraction = index / 4; label.setText(mmss(total * fraction)); label.adjustSize()
            x = fraction * width - (0 if index == 0 else label.width() if index == 4 else label.width() / 2)
            label.move(int(max(0, min(width - label.width(), x))), 0)

    def refresh_summary(self):
        w = self.window; total = self.total(); clip = w.partial_controls.mode.currentIndex() == 1
        audio = w.kind.currentData() == 'audio'
        self.part_caps.setText((tr('Parte do áudio') if audio else tr('Parte do vídeo')).upper())
        a, b = self.clip_values()
        self.part_sum.setText(f'{mmss(a)} → {mmss(b)}' if clip else tr('Tudo · {t}').format(t=mmss(total)))
        self.start_box.value.set_value(mmss(a)); self.end_box.value.set_value(mmss(b))
        self.duration_label.setText(tr('{d} de trecho').format(d=human_duration(max(0, b - a))) if b > a else tr('Intervalo inválido'))
        if getattr(self, 'playlist_mode', False): self.playlist_counted(self.playlist_marked)
        elif getattr(self, 'sticker_mode', False): self.start_button.setText(tr('Criar figurinha'))
        else: self.start_button.setText(tr('Baixar trecho') if clip else tr('Baixar'))
        ex = self.ex
        if ex is not None and ex.state in ('options', 'thinking'):   # the card of a finished exchange keeps its values
            catalog = w.catalog or {}; author = catalog.get('uploader') or catalog.get('author') or catalog.get('channel') or ''
            site = source_name(w.catalog_url or '') or catalog.get('extractor') or ''
            if getattr(self, 'sticker_mode', False):
                s = self.sticker.start; e = min(total, self.sticker.end()) if total else self.sticker.end()
                ex.thumb.set_badge(mmss(e - s), (s / total, e / total) if total else None)
                from .sticker import fine
                meta = tr('figurinha de {a} a {b}').format(a=self.sticker.tc(s), b=self.sticker.tc(e))
            elif clip and total:
                ex.thumb.set_badge(mmss(max(0, b - a)), (a / total, b / total))
                meta = tr('trecho de {d} (de {t})').format(d=human_duration(b - a), t=human_duration(total))
            else:
                ex.thumb.set_badge(mmss(total) if total else '', None); meta = human_duration(total) if total else ''
            ex.video_meta.setText(' · '.join(x for x in (author, site, meta) if x))
        self.place_ticks()

    def refresh_folder(self, *unused):
        path = self.window.destination.text().strip(); name = Path(path).name or path
        self.folder_link.setText(tr('Salva em {p}').format(p=name)); self.folder_link.setToolTip(path)

    def toggle_manual(self):
        w = self.window
        if self.manual_box.indexOf(w.analysis_options) < 0: self.manual_box.addWidget(w.analysis_options)
        if self.manual.shown: self.manual.vanish(); return
        self.lend(self.manual)
        w.analysis_options.show(); w.analysis_options.set_open(True); w.advanced.show(); self.manual.appear(0)

    def watch_clip(self):
        url = self.window.catalog_url or ''; a, _ = self.clip_values()
        if not url: return
        joiner = '&' if '?' in url else '?'
        QDesktopServices.openUrl(QUrl(url + (f'{joiner}t={int(a)}s' if 'youtu' in url else '')))

    # ------------------------------------------------------------------ c040: figurinha
    def kind_picked(self, index):
        """Baixar como: Vídeo / Áudio go to the window's choice; Figurinha is a video with its own editor."""
        if index in (0, 1):
            if self.window.kind.currentIndex() != index: self.window.kind.setCurrentIndex(index)
            self.set_sticker_mode(False)
        else:
            self.set_sticker_mode(True)

    def kind_followed(self, index):
        """The window's Vídeo/Áudio changed elsewhere (presets, the hidden buttons): the menu shows it."""
        if self.sticker_mode and index == 0: return
        if self.kind_combo.currentIndex() != index:
            self.kind_combo.blockSignals(True); self.kind_combo.setCurrentIndex(index); self.kind_combo.blockSignals(False)
            self.kind_button.sync()
            if self.sticker_mode: self.set_sticker_mode(False)

    def set_sticker_mode(self, on, animated=True):
        if on == self.sticker_mode: return
        from .chat_widgets import swing
        w = self.window; self.sticker_mode = on
        if on:
            video = w.kind.findData('video')
            if video >= 0 and w.kind.currentIndex() != video: w.kind.setCurrentIndex(video)
            if w.partial_controls.mode.currentIndex() != 0: w.partial_controls.mode.setCurrentIndex(0)
            if not self.trim_card.isHidden(): self.trim_card.hide()
            if self.kind_combo.currentIndex() != 2:
                self.kind_combo.blockSignals(True); self.kind_combo.setCurrentIndex(2); self.kind_combo.blockSignals(False); self.kind_button.sync()
        for cell in self.option_cells[1:4]: cell.setVisible(not on)
        self.fit_cell.setVisible(on); self.sound_cell.setVisible(on)
        self.queue_button.setVisible(not on)
        ex = self.ex
        if on:
            self.sticker.load(w.catalog_url or '', self.total(), self.strip.pixmap)
            from .sticker import guess_fps
            self.sticker.video_fps = guess_fps(w.catalog)   # c045: the timecode's frames
            self.sticker.set_fit(self.fit_combo.currentIndex() == 1); self.sticker.set_sound(self.sound_switch.isChecked())
            if animated and self.isVisible(): swing(self.sticker, True)
            else: self.sticker.show()
            self.sticker.open_preview()
            if ex is not None and ex.state == 'options': ex.intro_label.say(tr('Escolha o trecho (até 5 segundos) e arraste o quadrado para enquadrar a figurinha.'))
            if animated:   # c052: the first time Figurinha is chosen, the invitation to its tutorial (once)
                from .tutorials import invite_sticker
                QTimer.singleShot(350, lambda: invite_sticker(w, self.kind_button) if self.sticker_mode else None)
        else:
            self.sticker.stop()
            if not self.sticker.isHidden():
                if animated and self.isVisible(): swing(self.sticker, False)
                else: self.sticker.hide()
            if ex is not None and ex.state == 'options': ex.intro_label.say(tr('Achei o vídeo. Como você quer baixar?'))
        self.refresh_summary(); self.to_bottom()

    def leave_sticker(self):
        """Back to Vídeo without animation (a new video or a playlist)."""
        if not getattr(self, 'sticker_mode', False): return
        self.kind_combo.blockSignals(True); self.kind_combo.setCurrentIndex(self.window.kind.currentIndex()); self.kind_combo.blockSignals(False)
        self.kind_button.sync(); self.set_sticker_mode(False, animated=False)

    def refresh_badge(self):
        if getattr(self, 'sticker_mode', False): self.refresh_summary()

    def prepare_sticker_download(self):
        """YouTube: only the seconds around the sticker are downloaded (the clip download that already exists).
        c046: other sites (X, TikTok, Instagram Reels...) - short videos whose servers do not always take a partial
        transfer, or that do not tell the duration - download the whole video; the sticker cuts its seconds from it and
        the video is removed afterwards, like the clip. MP4 up to 720p either way. Returns where the sticker starts in
        the downloaded file."""
        import math
        w = self.window; total = self.total(); s = self.sticker.start
        mp4 = w.container.findData('mp4')
        if mp4 >= 0: w.container.setCurrentIndex(mp4)   # c046: these two lines sat after the return (never ran)
        self.pick_quality(720)
        if not sticker_by_clip(w.catalog_url or '', total):
            w.partial_controls.mode.setCurrentIndex(0)
            return s
        end = min(total, self.sticker.end()) if total else self.sticker.end()   # c041/c044: 1 to 5 s
        # c043: the clip download takes whole seconds - the seconds around the cut; the sticker cuts the exact frames
        a = float(math.floor(s)); b = float(math.ceil(end - 1e-6))
        if total: b = min(float(total), b)
        if b <= a: b = a + 1
        w.partial_controls.mode.setCurrentIndex(1)   # part_changed keeps the clip editor closed in sticker mode
        self.set_clip(a, b)
        return s - a

    def start(self, follow):
        """Baixar (follows the progress in this exchange) or Adicionar à fila (stays on the options)."""
        w = self.window; q = w.download_queue; ex = self.ex
        if q.model is None or ex is None: return
        if self.playlist_mode: return self.start_playlist(follow)
        sticker_offset = self.prepare_sticker_download() if self.sticker_mode else 0.0
        before = {item['id'] for item in q.model.items}
        if not w.enqueue_button.isEnabled():
            w.card_controller.allow_repeat()
        w.card_controller.submit()
        new = [item['id'] for item in q.model.items if item['id'] not in before]
        if not new:
            self.options_note.setText(w.enqueue_button.toolTip() or tr('Não foi possível adicionar.')); self.options_note.show(); return
        if not follow:
            if self.tossed(): return   # c050 (user, 05/12): the chip flies to "Fila" at the top, no line of text
            position = sum(1 for item in q.model.items if item['status'] in ('pending', 'running'))
            self.options_note.setText(tr('Adicionado à fila · {n} na fila agora. Pode mudar as opções e adicionar de novo.').format(n=position))
            self.options_note.show(); return
        clip = w.partial_controls.mode.currentIndex() == 1; a, b = self.clip_values()
        values = [tr('Áudio') if w.kind.currentData() == 'audio' else tr('Vídeo'), w.container.currentText(), w.quality.currentText(),
                  f'{mmss(a)} → {mmss(b)}' if clip else tr('Inteiro')]
        if self.sticker_mode:
            from .sticker import Frame
            f = self.sticker.frame
            from .sticker import fine
            ex.sticker = {'frame': Frame(f.cx, f.cy, f.zoom, f.fit), 'sound': self.sound_switch.isChecked(),
                          'length': self.sticker.length, 'offset': sticker_offset}
            values = [tr('Figurinha'), '512 × 512', self.fit_combo.currentText(), f'{self.sticker.tc(self.sticker.start)} → {self.sticker.tc(self.sticker.end())}']
            self.sticker.stop()
        ex.intro_label.say(tr('Criando a figurinha…') if self.sticker_mode else tr('Baixando…'))   # c029: the reply's balloon follows the download (it no longer folds away)
        self.options.fold(done=lambda: self.options.parentWidget() is not self.shelf and not self.options.shown and self.shelf_box.addWidget(self.options))
        for block in (self.playlist, self.manual): block.vanish()
        ex.track(new[-1], values); self.state = 'running'; self.to_bottom()

    def tossed(self, text=None):
        """c050 (user, 05/12): "Adicionar à fila" throws a small chip from the button to "Fila · N" at the top (the same
        flight as the transcript's clips); the line of text under the buttons goes. Returns False when it cannot fly
        (reduced motion, hidden): then the line of text stays, so the add is never silent."""
        from .clip_card import fly_to_queue
        from .chat_widgets import calm
        if calm() or not self.queue_button.isVisible(): return False
        w = self.window
        if text is None:
            kind = tr('Áudio') if w.kind.currentData() == 'audio' else tr('Vídeo')
            text = '⤓ ' + kind + ' · ' + (w.quality.currentText() or w.container.currentText())
        self.options_note.hide(); self.options_note.setText('')
        fly_to_queue(w, self.queue_button, text); return True

    def start_playlist(self, follow):
        """The marked videos go to the queue as one playlist task (the window's own rules: add_current)."""
        w = self.window; q = w.download_queue; ex = self.ex; data = w.playlist or {}
        n = self.playlist_marked
        if not n: return
        before = {item['id'] for item in q.model.items}
        if data.get('url'): w.url.setText(data['url'])
        q.add_current()
        new = [item['id'] for item in q.model.items if item['id'] not in before]
        if not new:
            self.options_note.setText(tr('Não foi possível adicionar.')); self.options_note.show(); return
        if not follow:
            if self.tossed(tr('{n} vídeos').format(n=n) if n != 1 else tr('1 vídeo')): return   # c050
            position = sum(1 for item in q.model.items if item['status'] in ('pending', 'running'))
            self.options_note.setText(tr('Adicionado à fila · {n} na fila agora.').format(n=position)); self.options_note.show(); return
        values = [tr('Áudio') if w.kind.currentData() == 'audio' else tr('Vídeo'), w.container.currentText(), w.quality.currentText(),
                  tr('{n} vídeos').format(n=n) if n != 1 else tr('1 vídeo')]
        ex.intro_label.say(tr('Baixando…')); self.playlist.fold()
        self.options.fold(done=lambda: self.options.parentWidget() is not self.shelf and not self.options.shown and self.shelf_box.addWidget(self.options))
        self.manual.vanish(); ex.track(new[-1], values); self.state = 'running'; self.to_bottom()

    # ------------------------------------------------------------------ recent downloads (start screen)
    def refresh_recent(self):
        while self.recent_grid.count():
            item = self.recent_grid.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        try: records = [r for r in self.window.store.history(12, 0) if r.get('content_type') in ('video', 'audio')][:4]
        except Exception: records = []
        for index, record in enumerate(records):
            tile = RecentTile(record, self.window); tile.clicked.connect(lambda checked=False: self.window.navigate('history'))
            self.recent_grid.addWidget(tile, 0, index)
        # c026: all four places share the width - with one record, its column had no stretch and was squeezed to nothing
        for index in range(4): self.recent_grid.setColumnStretch(index, 1)
        self.recent.setVisible(bool(records) and self.dock < 0.5)
        self.has_recent = bool(records)

    def retheme(self):
        from .visuals import icon
        self.start_button.setIcon(icon('download', color=T('on_accent')))
        for ex in self.exchanges: ex.play_button.setIcon(icon('play', color=T('on_accent')))
        self.composer.refresh_send(); self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if self.state == 'hero': self.refresh_recent(); self.place(); self.composer.field.setFocus()
