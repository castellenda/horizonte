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

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

from .chat_widgets import (Block, BotAvatar, Bubble, Chip, ComboMenuButton, Composer, DOCK, EASE, GradientProgress,
                           Segments, ShimmerText, Skeleton, StatusMark, animate, calm)
from .i18n import tr
from .theme import T

COLUMN = 760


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


def source_name(url):
    from urllib.parse import urlsplit
    host = (urlsplit(url if '://' in url else 'https://' + url).hostname or '').lower()
    for key, name in (('youtu', 'YouTube'), ('instagram', 'Instagram'), ('vimeo', 'Vimeo'), ('tiktok', 'TikTok'),
                      ('twitter', 'X'), ('x.com', 'X'), ('facebook', 'Facebook'), ('soundcloud', 'SoundCloud')):
        if key in host: return name
    return host.replace('www.', '') if host else ''


def caps(text):
    item = QLabel(text.upper()); item.setObjectName('capsLabel'); return item


def text_label(text, name='replyText', wrap=True):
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


class TimeBox(QFrame):
    def __init__(self, title, minus, plus):
        super().__init__(); self.setObjectName('timeBox'); row = QHBoxLayout(self); row.setContentsMargins(4, 3, 4, 3); row.setSpacing(4)
        caption = QLabel(title); caption.setObjectName('replyMuted'); row.addWidget(caption)
        for text, callback, tip in (('−', minus, tr('{t} 5 segundos antes').format(t=title)), (None, None, None), ('+', plus, tr('{t} 5 segundos depois').format(t=title))):
            if text is None:
                self.value = QLabel('0:00'); self.value.setObjectName('monoSmall'); self.value.setMinimumWidth(44)
                self.value.setAlignment(Qt.AlignmentFlag.AlignCenter); row.addWidget(self.value); continue
            button = QPushButton(text); button.setObjectName('stepButton'); button.setAccessibleName(tip); button.setToolTip(tip)
            button.setCursor(Qt.CursorShape.PointingHandCursor); button.clicked.connect(callback); row.addWidget(button)


class RecentTile(QPushButton):
    def __init__(self, record, window):
        super().__init__(); self.setObjectName('recentTile'); self.record = record; self.setCursor(Qt.CursorShape.PointingHandCursor)
        box = QVBoxLayout(self); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(6)
        self.thumb = Thumb(160, 90); box.addWidget(self.thumb)
        kind = tr('Áudio') if record.get('content_type') == 'audio' else tr('Imagem') if record.get('content_type') == 'image' else tr('Vídeo')
        self.thumb.set_badge(kind)
        title = QLabel(record.get('title') or Path(record.get('path') or '').stem); title.setObjectName('tileTitle'); title.setWordWrap(True)
        title.setMaximumHeight(36); title.setProperty('i18n_verbatim', True); box.addWidget(title)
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


class ChatDownloadPage(QWidget):
    CHIPS = (('Vídeo em 4K', 'video', 0), ('Só o áudio em MP3', 'audio', 0), ('Cortar um trecho', 'video', 1))

    def __init__(self, window):
        super().__init__(); self.window = window; self.setObjectName('mainPage')
        self.state = 'hero'; self.dock = 0.0; self.item_id = None; self.preset = None; self._moving = None
        self.poll = QTimer(self); self.poll.setInterval(250); self.poll.timeout.connect(self.follow)

        # thread (above the docked composer)
        self.thread = QScrollArea(self); self.thread.setWidgetResizable(True); self.thread.setFrameShape(QFrame.Shape.NoFrame)
        self.thread.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QWidget(); holder.setObjectName('mainPage'); self.thread.setWidget(holder)
        centre = QHBoxLayout(holder); centre.setContentsMargins(0, 0, 0, 0); centre.addStretch(1)
        self.column = QWidget(); self.column.setMaximumWidth(COLUMN); self.column.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        centre.addWidget(self.column, 100); centre.addStretch(1)
        col = self.col = QVBoxLayout(self.column); col.setContentsMargins(24, 32, 24, 24); col.setSpacing(22)
        self.build_thread(); col.addStretch(1)

        # start screen
        self.headline = QLabel(tr('O que você quer baixar?'), self); self.headline.setObjectName('heroTitle'); self.headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.composer = Composer(tr('Cole o link de um vídeo ou de uma playlist'), tr('Colar vários links')); self.composer.setParent(self)
        self.composer.sent.connect(self.send); self.composer.plus.connect(lambda: window.download_queue.show_batch())
        self.chips = QWidget(self); chips = QHBoxLayout(self.chips); chips.setContentsMargins(0, 0, 0, 0); chips.setSpacing(8); chips.addStretch(1)
        for title, kind, part in self.CHIPS:
            chips.addWidget(Chip(tr(title), lambda checked=False, k=kind, p=part: self.use_preset(k, p)))
        chips.addStretch(1)
        self.hint = QLabel(tr('Vídeos, playlists e músicas do YouTube, Instagram, Vimeo e outros sites.'), self)
        self.hint.setObjectName('replyMuted'); self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.recent = QWidget(self); recent = QVBoxLayout(self.recent); recent.setContentsMargins(0, 0, 0, 0); recent.setSpacing(10)
        head = QHBoxLayout(); title = QLabel(tr('Baixados recentemente')); title.setObjectName('sectionMuted'); head.addWidget(title); head.addStretch(1)
        more = QPushButton(tr('Ver todos →')); more.setObjectName('linkButton'); more.setCursor(Qt.CursorShape.PointingHandCursor)
        more.clicked.connect(lambda: window.navigate('history')); head.addWidget(more); recent.addLayout(head)
        self.recent_grid = QGridLayout(); self.recent_grid.setHorizontalSpacing(12); recent.addLayout(self.recent_grid)
        from .chat_widgets import animate as _a  # noqa
        self.fade = {}
        self.refresh_recent(); self.place()

    # ------------------------------------------------------------------ building the reply
    def build_thread(self):
        w = self.window; col = self.col
        row = QHBoxLayout(); row.addStretch(1); self.bubble = Bubble(); row.addWidget(self.bubble)
        holder = QWidget(); holder.setLayout(row); self.user_block = Block(holder); col.addWidget(self.user_block)

        bot = QWidget(); bot_row = QHBoxLayout(bot); bot_row.setContentsMargins(0, 0, 0, 0); bot_row.setSpacing(14)
        self.avatar = BotAvatar(); bot_row.addWidget(self.avatar, 0, Qt.AlignmentFlag.AlignTop)
        reply = QWidget(); self.reply = QVBoxLayout(reply); self.reply.setContentsMargins(0, 5, 0, 0); self.reply.setSpacing(14)
        bot_row.addWidget(reply, 1); self.bot_block = Block(bot); col.addWidget(self.bot_block)

        think = QWidget(); box = QVBoxLayout(think); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(9)
        self.think_text = ShimmerText(tr('Analisando o link…')); box.addWidget(self.think_text)
        for fraction in (.92, .76, .54): box.addWidget(Skeleton(fraction))
        self.think = Block(think); self.reply.addWidget(self.think)

        self.intro_label = text_label(tr('Achei o vídeo. Como você quer baixar?')); self.intro = Block(self.intro_label); self.reply.addWidget(self.intro)

        card = QFrame(); card.setObjectName('chatCard'); row = QHBoxLayout(card); row.setContentsMargins(14, 14, 14, 14); row.setSpacing(16)
        self.thumb = Thumb(); row.addWidget(self.thumb)
        info = QVBoxLayout(); info.setSpacing(6); info.addStretch(1)
        self.video_title = text_label('', 'cardTitle'); self.video_title.setProperty('i18n_verbatim', True); info.addWidget(self.video_title)
        self.video_meta = text_label('', 'cardMeta'); self.video_meta.setProperty('i18n_verbatim', True); info.addWidget(self.video_meta)
        self.pills = QHBoxLayout(); self.pills.setSpacing(6); self.pills.addStretch(1); info.addLayout(self.pills); info.addStretch(1)
        row.addLayout(info, 1); self.video = Block(card); self.reply.addWidget(self.video)

        options = QWidget(); box = QVBoxLayout(options); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(12)
        grid = QFrame(); grid.setObjectName('chatCard'); cells = QHBoxLayout(grid); cells.setContentsMargins(0, 0, 0, 0); cells.setSpacing(0)
        self.kind_segments = Segments([tr('Vídeo'), tr('Áudio')]); self.kind_segments.changed.connect(lambda i: w.kind.setCurrentIndex(i))
        w.kind.currentIndexChanged.connect(lambda i: (self.kind_segments.set_index(i), self.refresh_summary()))
        self.quality_button = ComboMenuButton(w.quality); self.format_button = ComboMenuButton(w.container)
        for index, (title, control) in enumerate(((tr('Baixar como'), self.kind_segments), (tr('Qualidade'), self.quality_button), (tr('Formato'), self.format_button))):
            cell = QFrame(); cell.setObjectName('chatCardCell' if index else 'plainCell'); lay = QVBoxLayout(cell); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(8)
            lay.addWidget(caps(title)); lay.addWidget(control); cells.addWidget(cell, 1)
        box.addWidget(grid)

        part = QFrame(); part.setObjectName('chatCard'); part_box = QVBoxLayout(part); part_box.setContentsMargins(14, 10, 14, 10); part_box.setSpacing(8)
        head = QHBoxLayout(); head.setSpacing(14); self.part_caps = caps(tr('Parte do vídeo')); head.addWidget(self.part_caps)
        self.part_segments = Segments([tr('Inteiro'), tr('Só um trecho')], 270); self.part_segments.changed.connect(lambda i: w.partial_controls.mode.setCurrentIndex(i))
        w.partial_controls.mode.currentIndexChanged.connect(self.part_changed); head.addWidget(self.part_segments); head.addStretch(1)
        self.part_sum = QLabel(); self.part_sum.setObjectName('monoSmall'); head.addWidget(self.part_sum); part_box.addLayout(head)
        trim = QWidget(); tb = QVBoxLayout(trim); tb.setContentsMargins(0, 4, 0, 4); tb.setSpacing(8)
        self.strip = FilmStrip(self); tb.addWidget(self.strip)
        self.ticks = QWidget(); self.ticks.setFixedHeight(16); tb.addWidget(self.ticks); self.tick_labels = []
        for _ in range(5):
            label = QLabel(self.ticks); label.setObjectName('monoTick'); self.tick_labels.append(label)
        controls = QHBoxLayout(); controls.setSpacing(10)
        self.start_box = TimeBox(tr('Início'), lambda: self.nudge('start', -5), lambda: self.nudge('start', 5)); controls.addWidget(self.start_box)
        arrow = QLabel('→'); arrow.setObjectName('replyMuted'); controls.addWidget(arrow)
        self.end_box = TimeBox(tr('Fim'), lambda: self.nudge('end', -5), lambda: self.nudge('end', 5)); controls.addWidget(self.end_box)
        self.duration_label = QLabel(); self.duration_label.setObjectName('cardMeta'); controls.addWidget(self.duration_label); controls.addStretch(1)
        self.preview_button = QPushButton(tr('Assistir trecho')); self.preview_button.setObjectName('pillSmall'); self.preview_button.setFixedHeight(32)
        from .visuals import icon
        self.preview_button.setIcon(icon('play')); self.preview_button.clicked.connect(self.watch_clip); controls.addWidget(self.preview_button)
        tb.addLayout(controls); self.trim = trim; trim.hide(); part_box.addWidget(trim)
        for field in (w.partial_controls.start, w.partial_controls.end): field.textChanged.connect(self.clip_changed)
        box.addWidget(part)

        actions = QHBoxLayout(); actions.setSpacing(10)
        self.start_button = QPushButton(tr('Baixar')); self.start_button.setObjectName('pillPrimary'); self.start_button.setFixedHeight(42)
        self.start_button.setIcon(icon('download', color=T('on_accent'))); self.start_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_button.clicked.connect(lambda: self.start(True)); actions.addWidget(self.start_button)
        self.queue_button = QPushButton(tr('Adicionar à fila')); self.queue_button.setObjectName('pillGhost'); self.queue_button.setFixedHeight(42)
        self.queue_button.setCursor(Qt.CursorShape.PointingHandCursor); self.queue_button.clicked.connect(lambda: self.start(False)); actions.addWidget(self.queue_button)
        self.folder_link = QPushButton(); self.folder_link.setObjectName('linkMuted'); self.folder_link.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_link.setToolTip(tr('Escolher pasta')); self.folder_link.clicked.connect(w.choose_destination); actions.addWidget(self.folder_link)
        actions.addStretch(1)
        self.manual_link = QPushButton(tr('Formato manual')); self.manual_link.setObjectName('linkMuted'); self.manual_link.setCursor(Qt.CursorShape.PointingHandCursor)
        self.manual_link.setToolTip(tr('Escolher um formato manualmente (opções avançadas)')); self.manual_link.clicked.connect(self.toggle_manual)
        actions.addWidget(self.manual_link)
        box.addLayout(actions)
        self.options_note = text_label('', 'replyMuted'); self.options_note.hide(); box.addWidget(self.options_note)
        w.destination.textChanged.connect(self.refresh_folder); self.refresh_folder()
        self.options = Block(options); self.reply.addWidget(self.options)

        # playlist: the existing selection table, inside the reply
        self.playlist_holder = QWidget(); self.playlist_box = QVBoxLayout(self.playlist_holder); self.playlist_box.setContentsMargins(0, 0, 0, 0); self.playlist_box.setSpacing(10)
        self.playlist_actions = QHBoxLayout(); self.playlist_actions.setSpacing(10)
        self.playlist_start = QPushButton(tr('Baixar os selecionados')); self.playlist_start.setObjectName('pillPrimary'); self.playlist_start.setFixedHeight(42)
        self.playlist_start.clicked.connect(lambda: w.download_queue.add_current()); self.playlist_actions.addWidget(self.playlist_start); self.playlist_actions.addStretch(1)
        self.playlist = Block(self.playlist_holder); self.reply.addWidget(self.playlist)

        # the advanced (manual format) panel of the previous screen, when asked for
        self.manual_holder = QWidget(); self.manual_box = QVBoxLayout(self.manual_holder); self.manual_box.setContentsMargins(0, 0, 0, 0)
        self.manual = Block(self.manual_holder); self.reply.addWidget(self.manual)

        progress = QWidget(); pbox = QVBoxLayout(progress); pbox.setContentsMargins(0, 2, 0, 0); pbox.setSpacing(12)
        line = QHBoxLayout(); line.setSpacing(10); self.mark = StatusMark(); line.addWidget(self.mark)
        self.run_text = ShimmerText('', 14); line.addWidget(self.run_text)
        self.done_text = QLabel(); self.done_text.setObjectName('doneText'); self.done_text.hide(); line.addWidget(self.done_text)
        line.addStretch(1); self.pct = QLabel(); self.pct.setObjectName('monoSmall'); line.addWidget(self.pct); pbox.addLayout(line)
        self.bar = GradientProgress(); pbox.addWidget(self.bar)
        tail = QHBoxLayout(); tail.setSpacing(8); self.summary_pills = []
        for _ in range(4):
            pill = QLabel(); pill.setObjectName('greyPill'); tail.addWidget(pill); self.summary_pills.append(pill)
        tail.addStretch(1)
        self.play_button = QPushButton(tr('Reproduzir')); self.play_button.setObjectName('pillSmallPrimary'); self.play_button.setFixedHeight(34)
        self.play_button.setIcon(icon('play', color=T('on_accent'))); self.play_button.clicked.connect(self.play)
        self.reveal_button = QPushButton(tr('Mostrar na pasta')); self.reveal_button.setObjectName('pillSmall'); self.reveal_button.setFixedHeight(34); self.reveal_button.clicked.connect(self.reveal)
        self.all_button = QPushButton(tr('Ver todos os downloads')); self.all_button.setObjectName('pillSmall'); self.all_button.setFixedHeight(34)
        self.all_button.setIcon(icon('grid')); self.all_button.clicked.connect(lambda: w.navigate('history'))
        self.retry_button = QPushButton(tr('Tentar de novo')); self.retry_button.setObjectName('pillSmall'); self.retry_button.setFixedHeight(34); self.retry_button.clicked.connect(self.retry)
        self.done_buttons = []
        for button in (self.play_button, self.reveal_button, self.all_button, self.retry_button):
            button.setCursor(Qt.CursorShape.PointingHandCursor); button.hide(); tail.addWidget(button); self.done_buttons.append(button)
        pbox.addLayout(tail); self.progress = Block(progress); self.reply.addWidget(self.progress)

        follow = QWidget(); fl = QHBoxLayout(follow); fl.setContentsMargins(0, 0, 0, 0)
        self.follow_label = QLabel(); self.follow_label.setObjectName('replyText'); self.follow_label.setWordWrap(True)
        self.follow_label.setTextFormat(Qt.TextFormat.RichText); self.follow_label.linkActivated.connect(lambda *_: w.navigate('history'))
        fl.addWidget(self.follow_label); self.follow_block = Block(follow); self.reply.addWidget(self.follow_block)

        self.error_label = text_label('', 'replyText'); error = QWidget(); el = QVBoxLayout(error); el.setContentsMargins(0, 0, 0, 0); el.setSpacing(10)
        el.addWidget(self.error_label); again = QPushButton(tr('Tentar de novo')); again.setObjectName('pillSmall'); again.setFixedHeight(34)
        again.clicked.connect(self.analyse_again); row = QHBoxLayout(); row.addWidget(again); row.addStretch(1); el.addLayout(row)
        self.error_block = Block(error); self.reply.addWidget(self.error_block)

        busy = QWidget(); bl = QVBoxLayout(busy); bl.setContentsMargins(0, 0, 0, 0); bl.setSpacing(10)
        self.busy_label = text_label('', 'replyText'); bl.addWidget(self.busy_label)
        row = QHBoxLayout(); row.setSpacing(10)
        add = QPushButton(tr('Colocar na fila')); add.setObjectName('pillSmallPrimary'); add.setFixedHeight(34); add.clicked.connect(self.queue_link)
        look = QPushButton(tr('Ver a fila')); look.setObjectName('pillSmall'); look.setFixedHeight(34); look.clicked.connect(lambda: w.show_queue_sheet())
        for button in (add, look): button.setCursor(Qt.CursorShape.PointingHandCursor); row.addWidget(button)
        row.addStretch(1); bl.addLayout(row); self.busy_block = Block(busy); self.reply.addWidget(self.busy_block)

    # ------------------------------------------------------------------ geometry (hero ⇄ docked)
    def resizeEvent(self, event):
        super().resizeEvent(event); self.place()

    def composer_width(self, t):
        return min(self.width() - 48, int(680 + (COLUMN - 680) * t))

    def place(self):
        w, h = self.width(), self.height(); t = self.dock
        width = self.composer_width(t); ch = self.composer.sizeHint().height(); self.composer.setFixedHeight(max(ch, 96))
        ch = self.composer.height()
        hero_top = max(150, int(h * 0.34)); docked_top = h - ch - 22
        top = int(hero_top + (docked_top - hero_top) * t)
        self.composer.setGeometry(int((w - width) / 2), top, width, ch)
        self.headline.setGeometry(0, hero_top - 76 - int(20 * t), w, 44)
        self.chips.setGeometry(int((w - 680) / 2), top + ch + 16 + int(10 * t), 680, 34)
        self.hint.setGeometry(0, top + ch + 60 + int(10 * t), w, 20)
        rw = min(COLUMN, w - 48); self.recent.setGeometry(int((w - rw) / 2), top + ch + 104 + int(16 * t), rw, max(0, h - (top + ch + 104) - 12))
        self.thread.setGeometry(0, 0, w, max(0, docked_top - 8))
        for widget, base in ((self.headline, 1 - t), (self.chips, 1 - t), (self.hint, 1 - t), (self.recent, (1 - t) if getattr(self, 'has_recent', False) else 0), (self.thread, t)):
            self.set_opacity(widget, base)
        self.composer.raise_()

    def set_opacity(self, widget, value):
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        widget.setVisible(value > 0.01)
        if value >= 0.999:
            if widget.graphicsEffect() is not None and widget is not self.thread: widget.setGraphicsEffect(None)
            if widget is self.thread and widget.graphicsEffect() is not None: widget.setGraphicsEffect(None)
            return
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect): effect = QGraphicsOpacityEffect(widget); widget.setGraphicsEffect(effect)
        effect.setOpacity(max(0.0, value))

    def set_dock(self, docked, animate_it=True):
        target = 1.0 if docked else 0.0
        if self._moving is not None: self._moving.stop(); self._moving = None
        self.composer.hero = not docked; self.composer.update()
        if not animate_it or calm() or not self.isVisible():
            self.dock = target; self.place(); return
        start = self.dock
        self._moving = animate(self, 750, lambda t: (setattr(self, 'dock', start + (target - start) * t), self.place()), DOCK(),
                               done=lambda: setattr(self, '_moving', None))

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
        self.last_link = text
        if w.busy():
            if not w.download_queue.active_id: return   # another analysis is still running
            # downloading something else: the worker is busy, so this link goes to the queue as it is
            self.begin(text, think=False); self.state = 'busy'
            self.busy_label.setText(tr('Estou baixando outro item agora. Quer colocar este link na fila com as opções de sempre ({k}, {q}, {f})? Ele começa assim que o atual terminar.')
                                    .format(k=w.kind.currentText(), q=w.quality.currentText(), f=w.container.currentText()))
            self.busy_block.appear(200); return
        w.url.setText(text)
        w.analyze()   # analysis_started() turns the link into a message

    def begin(self, link, think=True):
        """A new exchange: the link becomes a message, the reply starts thinking."""
        self.reset_reply(); self.state = 'thinking'; self.item_id = None
        self.bubble.set_link(source_name(link), link); self.composer.field.clear()
        self.set_dock(True); self.composer.set_busy(think); self.avatar.set_busy(think)
        self.user_block.appear(150, 40); self.bot_block.appear(300)
        if think: self.think.appear(380)

    def analysis_started(self, url):
        """Any analysis of the window (the box here, Histórico → baixar de novo, …) becomes an exchange."""
        self.last_link = url; self.begin(url)

    def offer(self, url):
        """A link sent by the Companion ("abrir no Horizonte"): it waits in the box, nothing starts."""
        if self.state in ('thinking', 'running'): self.composer.field.setText(url)
        else: self.new_conversation(); self.composer.field.setText(url)
        self.composer.field.setFocus()

    def queue_link(self):
        w = self.window; q = w.download_queue
        if q.model is None or not getattr(self, 'last_link', ''): return
        before = {item['id'] for item in q.model.items}
        w.url.setText(self.last_link); q.add_current()
        new = [item['id'] for item in q.model.items if item['id'] not in before]
        if not new: return
        self.busy_block.vanish(); self.item_id = new[-1]; self.state = 'running'
        values = [w.kind.currentText(), w.container.currentText(), w.quality.currentText(), tr('Inteiro')]
        for pill, text in zip(self.summary_pills, values): pill.setText(text); pill.setVisible(bool(text))
        self.mark.set_state('busy'); self.bar.set_value(0, True); self.progress.appear(60); self.poll.start(); self.follow()

    def on_finished(self):
        """The worker ended: an analysis that never answered becomes an error in the reply."""
        if self.state == 'thinking' and not self.window.busy():
            QTimer.singleShot(0, lambda: self.state == 'thinking' and not self.window.busy() and self.show_error(''))

    def reset_reply(self):
        self.poll.stop()
        for block in (self.think, self.intro, self.video, self.options, self.playlist, self.manual, self.progress, self.follow_block, self.error_block, self.busy_block):
            block.vanish()
        self.options_note.hide(); self.mark.set_state('busy'); self.done_text.hide(); self.run_text.show(); self.bar.show()
        for button in self.done_buttons: button.hide()

    def new_conversation(self):
        self.reset_reply(); self.user_block.vanish(); self.bot_block.vanish(); self.state = 'hero'; self.item_id = None
        self.composer.set_busy(False); self.avatar.set_busy(False); self.composer.field.clear()
        self.refresh_recent(); self.set_dock(False); self.composer.field.setFocus()

    def analyse_again(self):
        if getattr(self, 'last_link', ''):
            self.composer.field.setText(self.last_link); self.send()

    # ------------------------------------------------------------------ events from the window
    def on_event(self, item):
        if self.state != 'thinking': return
        event = item.get('event')
        if event == 'catalog': self.show_video()
        elif event == 'playlist': self.show_playlist()
        elif event == 'error': self.show_error(item.get('message') or '')

    def show_video(self):
        w = self.window; catalog = w.catalog or {}
        self.state = 'options'; self.composer.set_busy(False); self.avatar.set_busy(False)
        self.think.vanish()
        self.video_title.setText(catalog.get('title') or '')
        url = catalog.get('thumbnail')
        if url:
            self.thumb.set_image(w.thumbnails.cached(url)); w.thumbnails.load(url, self.thumb.set_image)
            self.strip.pixmap = w.thumbnails.cached(url) or None
            w.thumbnails.load(url, lambda pixmap: (setattr(self.strip, 'pixmap', pixmap if pixmap is not None and not pixmap.isNull() else None), self.strip.update()))
        while self.pills.count() > 1:
            item = self.pills.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        for text in self.video_pills(catalog):
            pill = QLabel(text); pill.setObjectName('softPill'); self.pills.insertWidget(self.pills.count() - 1, pill)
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
        else: self.apply_defaults()
        self.kind_segments.set_index(w.kind.currentIndex()); self.part_segments.set_index(w.partial_controls.mode.currentIndex())
        self.intro_label.setText(tr('Achei o vídeo. Como você quer baixar?'))
        self.refresh_summary(); self.part_changed()
        self.intro.appear(0); self.video.appear(90); self.options.appear(180)
        self.place_ticks()
        from .settings_panel import defaults
        if defaults(w.store)['direct'] and not preset and w.partial_controls.mode.currentIndex() == 0:
            QTimer.singleShot(0 if calm() else 450, lambda: self.state == 'options' and self.start(True))   # "Baixar direto com os padrões"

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
        w = self.window; data = w.playlist or {}
        self.state = 'options'; self.composer.set_busy(False); self.avatar.set_busy(False); self.think.vanish()
        count = len(data.get('entries') or [])
        self.intro_label.setText(tr('É uma playlist com {n} vídeos. Marque quais baixar.').format(n=count) if count else tr('É uma playlist. Marque quais baixar.'))
        if self.playlist_box.indexOf(w.playlist_panel) < 0:
            self.playlist_box.addWidget(w.playlist_panel); self.playlist_box.addLayout(self.playlist_actions)
        w.playlist_panel.show(); self.intro.appear(0); self.playlist.appear(90); self.options.vanish()

    def show_error(self, text):
        from .i18n import message
        self.state = 'error'; self.composer.set_busy(False); self.avatar.set_busy(False); self.think.vanish()
        self.error_label.setText(tr('Não consegui analisar este link.') + ('\n' + message(text) if text else ''))
        self.error_block.appear(0)

    # ------------------------------------------------------------------ options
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

    def part_changed(self, *unused):
        w = self.window; clip = w.partial_controls.mode.currentIndex() == 1
        self.part_segments.set_index(1 if clip else 0)
        if clip:
            a, b = self.clip_values(); total = self.total()
            if total and (b <= a or b > total or (a, b) == (0.0, 10.0)): self.set_clip(0, min(60, int(total)))  # default: first minute
        if clip and not self.trim.isVisible():
            self.trim.show(); self.trim.setMaximumHeight(0)
            animate(self, 550, lambda t: self.trim.setMaximumHeight(int(190 * t) if t < 1 else 16777215), DOCK())
        elif not clip: self.trim.hide()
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
        self.start_box.value.setText(mmss(a)); self.end_box.value.setText(mmss(b))
        self.duration_label.setText(tr('{d} de trecho').format(d=human_duration(max(0, b - a))) if b > a else tr('Intervalo inválido'))
        self.start_button.setText(tr('Baixar trecho') if clip else tr('Baixar'))
        catalog = w.catalog or {}; author = catalog.get('uploader') or catalog.get('author') or catalog.get('channel') or ''
        site = source_name(w.catalog_url or '') or catalog.get('extractor') or ''
        if clip and total:
            self.thumb.set_badge(mmss(max(0, b - a)), (a / total, b / total))
            meta = tr('trecho de {d} (de {t})').format(d=human_duration(b - a), t=human_duration(total))
        else:
            self.thumb.set_badge(mmss(total) if total else '', None); meta = human_duration(total) if total else ''
        self.video_meta.setText(' · '.join(x for x in (author, site, meta) if x))
        self.place_ticks()

    def refresh_folder(self, *unused):
        path = self.window.destination.text().strip(); name = Path(path).name or path
        self.folder_link.setText(tr('Salva em {p}').format(p=name)); self.folder_link.setToolTip(path)

    def toggle_manual(self):
        w = self.window
        if self.manual_box.indexOf(w.analysis_options) < 0: self.manual_box.addWidget(w.analysis_options)
        if self.manual.shown: self.manual.vanish(); return
        w.analysis_options.show(); w.analysis_options.set_open(True); w.advanced.show(); self.manual.appear(0)

    def watch_clip(self):
        url = self.window.catalog_url or ''; a, _ = self.clip_values()
        if not url: return
        joiner = '&' if '?' in url else '?'
        QDesktopServices.openUrl(QUrl(url + (f'{joiner}t={int(a)}s' if 'youtu' in url else '')))

    def start(self, follow):
        """Baixar (follows the progress here) or Adicionar à fila (stays on the options)."""
        w = self.window; q = w.download_queue
        if q.model is None: return
        before = {item['id'] for item in q.model.items}
        if not w.enqueue_button.isEnabled():
            w.card_controller.allow_repeat()
        w.card_controller.submit()
        new = [item['id'] for item in q.model.items if item['id'] not in before]
        if not new:
            self.options_note.setText(w.enqueue_button.toolTip() or tr('Não foi possível adicionar.')); self.options_note.show(); return
        if not follow:
            position = sum(1 for item in q.model.items if item['status'] in ('pending', 'running'))
            self.options_note.setText(tr('Adicionado à fila · {n} na fila agora. Pode mudar as opções e adicionar de novo.').format(n=position))
            self.options_note.show(); return
        self.item_id = new[-1]; self.state = 'running'; self.options.vanish(); self.intro.vanish()
        self.fill_summary(); self.mark.set_state('busy'); self.bar.set_value(0, True)
        self.composer.set_busy(True); self.avatar.set_busy(True)
        self.progress.appear(60); self.poll.start(); self.follow()

    def fill_summary(self):
        w = self.window; clip = w.partial_controls.mode.currentIndex() == 1; a, b = self.clip_values()
        values = [tr('Áudio') if w.kind.currentData() == 'audio' else tr('Vídeo'), w.container.currentText(), w.quality.currentText(),
                  f'{mmss(a)} → {mmss(b)}' if clip else tr('Inteiro')]
        for pill, text in zip(self.summary_pills, values): pill.setText(text); pill.setVisible(bool(text))

    # ------------------------------------------------------------------ progress of the download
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
        self.poll.stop(); self.state = 'done'; self.composer.set_busy(False); self.avatar.set_busy(False)
        self.bar.set_value(1.0); self.mark.set_state('done'); self.run_text.hide(); self.pct.setText('')
        path = item.get('path') or ''; size = ''
        try: size = human_size(Path(path).stat().st_size) if path and Path(path).is_file() else ''
        except OSError: size = ''
        bits = [tr('Concluído')] + [x for x in (self.summary_pills[1].text(), self.summary_pills[2].text(), size) if x]
        self.done_text.setText(' · '.join(bits)); self.done_text.show()
        for pill in self.summary_pills: pill.hide()
        QTimer.singleShot(0 if calm() else 650, self.bar.hide)
        self.done_path = path
        for button in (self.play_button, self.reveal_button, self.all_button): button.show()
        self.retry_button.hide()
        self.follow_label.setText(self.follow_text())
        self.follow_block.appear(450)
        if hasattr(self.window, 'topbar'): self.window.mark_history_new()

    @staticmethod
    def follow_text():
        return tr('Ficou salvo no <a href="h" style="color:{c};text-decoration:none;font-weight:600">Histórico</a>, junto com tudo que você já baixou. Quer baixar mais alguma coisa? É só colar outro link aqui embaixo.').format(c=T('accent_text'))

    def failed(self, item):
        self.poll.stop(); self.state = 'failed'; self.composer.set_busy(False); self.avatar.set_busy(False)
        self.mark.set_state('error'); self.run_text.hide(); self.pct.setText('')
        from .i18n import message
        reason = message(item.get('error') or '') if item.get('status') == 'failed' else tr('Cancelado.')
        self.done_text.setText(tr('Não deu certo') + (' · ' + reason if reason else '')); self.done_text.show()
        for pill in self.summary_pills: pill.hide()
        self.retry_button.show(); self.all_button.show()

    def play(self):
        if getattr(self, 'done_path', None): QDesktopServices.openUrl(QUrl.fromLocalFile(self.done_path))

    def reveal(self):
        path = getattr(self, 'done_path', None)
        if not path: return
        try:
            from .desktop import reveal_file
            reveal_file(path)
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent)))

    def retry(self):
        q = self.window.download_queue
        if self.item_id and q.model is not None:
            try: q.model.retry(self.item_id)
            except (OSError, ValueError, KeyError): return
            q.auto_run = True; q.user_paused = False; q.refresh(); q.schedule()
            self.state = 'running'; self.mark.set_state('busy'); self.done_text.hide(); self.run_text.show(); self.bar.show()
            for button in self.done_buttons: button.hide()
            self.poll.start()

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
        for index in range(len(records), 4): self.recent_grid.setColumnStretch(index, 1)
        self.recent.setVisible(bool(records) and self.dock < 0.5)
        self.has_recent = bool(records)

    def retheme(self):
        from .visuals import icon
        self.start_button.setIcon(icon('download', color=T('on_accent'))); self.play_button.setIcon(icon('play', color=T('on_accent')))
        self.composer.refresh_send()
        if self.state == 'done': self.follow_label.setText(self.follow_text())
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if self.state == 'hero': self.refresh_recent(); self.place(); self.composer.field.setFocus()
