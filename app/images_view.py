"""v1.0.5: Imagens page — thumbnails do YouTube, fotos e vídeos de posts do Instagram.

Clean layout (r2 after review): one column, options behind a gear menu (Salvar como, pasta,
abrir ao terminar). Analysis and saving run in worker threads; history records and widgets are
only touched on the GUI thread.
"""
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QUrl, Signal
from PySide6.QtGui import QActionGroup, QColor, QDesktopServices, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QCheckBox, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QScrollArea, QSizePolicy,
                               QStackedWidget, QVBoxLayout, QWidget)

from . import images
from .i18n import tr
from .theme import T, qss
from .visuals import icon
from . import motion as M   # c037: the motion rule


class Jobs(QObject):
    finished = Signal(str, object, object)

    def __init__(self, parent=None):
        super().__init__(parent); self.closed = False
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix='horizon-images')

    def run(self, function, *args):
        token = uuid.uuid4().hex
        def work():
            try: result, error = function(*args), None
            except Exception as exc: result, error = None, exc
            if not self.closed:
                try: self.finished.emit(token, result, error)
                except RuntimeError: pass
        self.pool.submit(work); return token

    def close(self):
        self.closed = True; self.pool.shutdown(wait=False, cancel_futures=True)


def pixmap_from(data, longest=None):
    image = QImage.fromData(data)
    if image.isNull(): return QPixmap()
    if longest: image = image.scaled(QSize(longest, longest), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return QPixmap.fromImage(image)


def paint_cover(p, widget, image, radius):
    path = QPainterPath(); path.addRoundedRect(QRectF(widget.rect()), radius, radius); p.setClipPath(path)
    p.fillRect(widget.rect(), QColor(T('thumb')))
    if not image.isNull():
        scaled = image.scaled(widget.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        p.drawPixmap((widget.width() - scaled.width()) // 2, (widget.height() - scaled.height()) // 2, scaled)


class Picture(QWidget):
    """Rounded preview with a fixed aspect ratio; its size is set by the page."""
    def __init__(self, ratio=16 / 9):
        super().__init__(); self.ratio = ratio; self.image = QPixmap(); self.fit(480)

    def fit(self, width):
        width = max(160, int(width)); self.setFixedSize(width, int(width / self.ratio))

    def set_image(self, pixmap): self.image = pixmap or QPixmap(); self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        paint_cover(p, self, self.image, 10)


class Tile(QAbstractButton):
    """One item of the post (photo or video, 4:5), selectable, with its position in the post."""
    def __init__(self, number, pixmap, kind='image', side=200):
        super().__init__(); self.number = number; self.image = pixmap; self.kind = kind; self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.set_side(side)
        self.setAccessibleName((tr('Vídeo {n}') if kind == 'video' else tr('Foto {n}')).format(n=number))
        self.toggled.connect(self.update)

    def set_side(self, side): self.setFixedSize(int(side), int(side * 5 / 4))

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        p.save(); paint_cover(p, self, self.image, 10)
        if not self.isChecked(): p.fillRect(self.rect(), QColor(0, 0, 0, 90))
        if self.kind == 'video':
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 130)); c = QPointF(self.width() / 2, self.height() / 2)
            p.drawEllipse(c, 24, 24); icon('play', '#FFFFFF', 20).paint(p, int(c.x() - 8), int(c.y() - 10), 20, 20)
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(T('accent')), 3) if self.isChecked() else QPen(QColor(T('border')), 1))
        p.drawRoundedRect(rect, 10, 10)
        badge = QRectF(self.width() - 34, 10, 24, 24)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('accent')) if self.isChecked() else QColor(0, 0, 0, 110)); p.drawEllipse(badge)
        if self.isChecked():
            p.setPen(QPen(QColor('#10291e'), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([QPointF(badge.x() + 6.5, badge.y() + 12.5), QPointF(badge.x() + 10.5, badge.y() + 16.5), QPointF(badge.x() + 17.5, badge.y() + 8)])
        else:
            p.setPen(QPen(QColor(255, 255, 255, 220), 1.6)); p.drawEllipse(badge.adjusted(1, 1, -1, -1))
        font = self.font(); font.setPixelSize(11); font.setBold(True); p.setFont(font)
        label = str(self.number) if self.kind != 'video' else '{} · {}'.format(self.number, tr('Vídeo'))
        box = QRectF(10, self.height() - 30, p.fontMetrics().horizontalAdvance(label) + 14, 20)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 160)); p.drawRoundedRect(box, 5, 5)
        p.setPen(QColor('#ffffff')); p.drawText(box, Qt.AlignmentFlag.AlignCenter, label)


class StatusLabel(QLabel):
    """One line that shrinks with an ellipsis (full text in the tooltip) instead of wrapping."""
    def minimumSizeHint(self): return QSize(0, super().minimumSizeHint().height())
    def setText(self, text): super().setText(text); self.setToolTip(text)
    def paintEvent(self, event):
        p = QPainter(self); p.setFont(self.font()); p.setPen(self.palette().windowText().color())
        p.drawText(self.contentsRect(), self.alignment() | Qt.AlignmentFlag.AlignVCenter,
                   self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.contentsRect().width()))


def chips(options, checked, on_pick):
    row = QHBoxLayout(); row.setSpacing(6); group = QButtonGroup(row); group.setExclusive(True)
    for key, text in options:
        chip = QCheckBox(text); chip.setObjectName('chip'); chip.setCursor(Qt.CursorShape.PointingHandCursor)
        chip.setProperty('key', key); chip.setChecked(key == checked); group.addButton(chip); row.addWidget(chip)
        chip.clicked.connect(lambda checked=False, value=key: on_pick(value))
    row.addStretch(1); return row, group


class ImagesPage(QWidget):
    FORMATS = (('original', 'Original (como o site entrega)'), ('jpg', 'JPG'), ('png', 'PNG'))

    def __init__(self, window):
        super().__init__(); self.window = window; self.setObjectName('mainPage')
        self.analysis = None; self.pending = {}; self.batches = {}; self.last_folder = None; self.tiles = []; self._columns = None
        self.jobs = Jobs(self); self.jobs.finished.connect(self.job_finished)
        from .interface import page_header, compact
        self.output = self.window.store.get('images_format', 'original')
        if self.output not in images.FORMATS: self.output = 'original'
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)

        # Options live behind the gear (Salvar como, pasta, abrir ao terminar)
        self.options_button = compact(QPushButton(), 28); self.options_button.setIcon(icon('settings'))
        self.options_button.setObjectName('ghost'); self.options_button.setToolTip(tr('Opções de salvamento'))
        self.options_button.setAccessibleName(tr('Opções de salvamento'))
        self.menu = QMenu(self); self.options_button.setMenu(self.menu); self.menu.aboutToShow.connect(self.fill_menu)
        self.options_button.setStyleSheet(qss('QPushButton::menu-indicator{width:0;image:none;}'))
        self.header = page_header(tr('Imagens'), self.options_button); outer.addWidget(self.header)

        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget(); body.setObjectName('mainPage'); self.scroll.setWidget(body); outer.addWidget(self.scroll, 1)
        # spacing 0 + explicit gaps: no row of the layout disappears at the end of the animation (no "pop")
        main = QVBoxLayout(body); main.setContentsMargins(24, 18, 24, 20); main.setSpacing(0)
        # r5 (review): AI-assistant style start — a smaller link bar centred on the page with a short
        # headline; on Analisar it rises to the top and widens, then the result fades in below it.
        self.hero = True
        self.hero_space = QWidget(); self.hero_space.setFixedHeight(0); main.addWidget(self.hero_space)
        self.headline = QLabel(tr('Qual imagem você quer hoje?')); self.headline.setObjectName('heroTitle')
        self.headline.setAlignment(Qt.AlignmentFlag.AlignCenter); self.headline.setStyleSheet(qss('font-size:26px;font-weight:600;'))
        self.headline_box = QWidget(); headline_layout = QVBoxLayout(self.headline_box); headline_layout.setContentsMargins(0, 0, 0, 14)
        headline_layout.addWidget(self.headline); main.addWidget(self.headline_box)

        bar = QFrame(); bar.setObjectName('panel'); self.bar = bar; row = QHBoxLayout(bar); row.setContentsMargins(12, 10, 12, 10); row.setSpacing(8)
        self.source_badge = QLabel(); self.source_badge.setObjectName('platform'); self.source_badge.hide(); row.addWidget(self.source_badge)
        self.url = QLineEdit(); self.url.setPlaceholderText(tr('Cole o link de um vídeo do YouTube ou de um post do Instagram'))
        self.url.setFixedHeight(32); self.url.textChanged.connect(self.url_changed); self.url.returnPressed.connect(self.analyze)
        row.addWidget(self.url, 1)
        self.analyze_button = compact(QPushButton(tr('Analisar')), 32); self.analyze_button.setObjectName('primary')
        self.analyze_button.setIcon(icon('search', template='#10291e')); self.analyze_button.clicked.connect(self.analyze); self.analyze_button.setEnabled(False)
        row.addWidget(self.analyze_button); main.addWidget(bar, 0, Qt.AlignmentFlag.AlignHCenter)
        self.hero_hint = QWidget(); hint_box = QVBoxLayout(self.hero_hint); hint_box.setContentsMargins(0, 16, 0, 0); hint_box.setSpacing(8)
        hint = QLabel(tr('Thumbnails do YouTube e fotos ou vídeos de posts do Instagram.')); hint.setObjectName('muted'); hint.setAlignment(Qt.AlignmentFlag.AlignCenter); hint_box.addWidget(hint)
        main.addWidget(self.hero_hint)

        # r3 (review): "Analisando…" is only the green light gliding along the bottom of the link bar
        # (same element as the queue/transcription cards); nothing is inserted above the result.
        from .completion_glow import ActivityOverlay
        self.activity = ActivityOverlay(bar, lambda: bar.rect() if bar.isVisible() else None, radius=9)
        # Feedback (saved / copied / errors) sits next to the actions of the visible result.
        status_row = QHBoxLayout(); status_row.setContentsMargins(0, 0, 0, 0); status_row.setSpacing(6)
        self.status = StatusLabel(); self.status.setObjectName('muted')
        self.status.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred); status_row.addWidget(self.status)
        self.status_folder = compact(QPushButton(tr('Abrir pasta')), 26); self.status_folder.setObjectName('ghost'); self.status_folder.setIcon(icon('folder')); self.status_folder.hide()
        self.status_folder.clicked.connect(lambda: self.open_folder(self.last_folder)); status_row.addWidget(self.status_folder)
        status_row.addStretch(1)
        self.status_host = QWidget(); self.status_host.setLayout(status_row); self.status_host.hide()
        self.status_slots = {}

        self.stack_gap = QWidget(); self.stack_gap.setFixedHeight(12); main.addWidget(self.stack_gap)
        self.stack = QStackedWidget(); main.addWidget(self.stack); main.addStretch(1)
        self.stack.currentChanged.connect(self.page_changed)
        # 0 — nothing analysed yet (the hero hint, under the bar, carries messages)
        empty = QWidget(); self.stack.addWidget(empty)
        slot = QHBoxLayout(); slot.setContentsMargins(0, 0, 0, 0); slot.addStretch(1); slot.addStretch(1); hint_box.addLayout(slot); self.status_slots[0] = slot
        # 1 — YouTube
        # r4 (review): only the picture, the size and the download — centred, no video title.
        youtube = QFrame(); youtube.setObjectName('panel'); box = QVBoxLayout(youtube); box.setContentsMargins(20, 20, 20, 18); box.setSpacing(14)
        self.preview = Picture(16 / 9); box.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignHCenter)
        self.size_key = None
        actions = QHBoxLayout(); actions.setSpacing(8); actions.addStretch(1)
        # resolution: one button that opens the list (r5 review)
        from .chat_widgets import MenuPill   # c035: room on both sides of the text
        self.size_button = compact(MenuPill(), 32); self.size_menu = QMenu(self); self.size_button.setMenu(self.size_menu)
        self.size_button.setToolTip(tr('Resolução')); self.size_button.setAccessibleName(tr('Resolução')); actions.addWidget(self.size_button)
        self.yt_save = compact(QPushButton(tr('Baixar thumbnail')), 32); self.yt_save.setObjectName('primary')
        self.yt_save.setIcon(icon('download', template='#10291e')); self.yt_save.clicked.connect(self.save_youtube)
        self.yt_copy = compact(QPushButton(), 32); self.yt_copy.setIcon(icon('copy')); self.yt_copy.clicked.connect(self.copy_youtube)
        self.yt_copy.setToolTip(tr('Copiar imagem')); self.yt_copy.setAccessibleName(tr('Copiar imagem'))
        actions.addWidget(self.yt_save); actions.addWidget(self.yt_copy); actions.addStretch(1); box.addLayout(actions)
        slot = QHBoxLayout(); slot.setContentsMargins(0, 0, 0, 0); slot.addStretch(1); slot.addStretch(1); box.addLayout(slot); self.status_slots[1] = slot
        self.stack.addWidget(youtube)
        # 2 — Instagram
        insta = QFrame(); insta.setObjectName('panel'); box = QVBoxLayout(insta); box.setContentsMargins(16, 14, 16, 16); box.setSpacing(12)
        from PySide6.QtWidgets import QBoxLayout
        self.ig_head = QBoxLayout(QBoxLayout.Direction.LeftToRight); self.ig_head.setSpacing(8)
        self.ig_title = QLabel(); self.ig_title.setObjectName('settingTitle'); self.ig_title.setProperty('i18n_verbatim', True); self.ig_head.addWidget(self.ig_title, 1)
        controls = QWidget(); head = QHBoxLayout(controls); head.setContentsMargins(0, 0, 0, 0); head.setSpacing(4)
        slot = QHBoxLayout(); slot.setContentsMargins(0, 0, 0, 0); head.addLayout(slot, 1); self.status_slots[2] = slot
        self.ig_head.addWidget(controls)
        self.pick_buttons = {}
        for key, text in (('all', tr('Todos')), ('image', tr('Só fotos')), ('video', tr('Só vídeos')), ('none', tr('Nenhum'))):
            button = compact(QPushButton(text), 24); button.setObjectName('queueFilter')
            button.clicked.connect(lambda checked=False, value=key: self.select_kind(value)); self.pick_buttons[key] = button; head.addWidget(button)
        self.ig_copy = compact(QPushButton(tr('Copiar imagem')), 30); self.ig_copy.setIcon(icon('copy')); self.ig_copy.clicked.connect(self.copy_instagram)
        self.ig_copy.setToolTip(tr('Selecione uma única foto para copiar.'))
        self.ig_save = compact(QPushButton(tr('Baixar')), 30); self.ig_save.setObjectName('primary')
        self.ig_save.setIcon(icon('download', template='#10291e')); self.ig_save.clicked.connect(self.save_instagram)
        head.addSpacing(10); head.addWidget(self.ig_copy); head.addWidget(self.ig_save)
        box.addLayout(self.ig_head)
        self.grid_host = QWidget(); self.grid = QGridLayout(self.grid_host); self.grid.setContentsMargins(0, 0, 0, 0); self.grid.setSpacing(12)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop); box.addWidget(self.grid_host)
        note = QLabel(tr('Baixe só o que você tem permissão para usar. Fotos vão para “Imagens”; vídeos, para a pasta de downloads.')); note.setObjectName('muted'); note.setWordWrap(True)
        note.setToolTip(tr('Posts privados ou que pedem login: abra o post no navegador e use “Baixar imagens” no Horizonte Companion.'))
        box.addWidget(note); self.ig_note = note   # c029: hidden in the conversation (kept, not removed)
        self.stack.addWidget(insta); self.page_changed(0); self.stack.hide()
        self.chat = None
        from . import images_chat   # v1.0.6: the page as a conversation
        images_chat.attach(self)

    # ------------------------------------------------------------ options (gear)
    def fill_menu(self):
        self.menu.clear()
        self.menu.addSection(tr('Salvar imagens como'))
        group = QActionGroup(self.menu); group.setExclusive(True)
        for key, text in self.FORMATS:
            action = self.menu.addAction(tr(text)); action.setCheckable(True); action.setChecked(key == self.output); group.addAction(action)
            action.triggered.connect(lambda checked=False, value=key: self.set_output(value))
        self.menu.addSeparator()
        opener = self.menu.addAction(tr('Abrir a pasta ao terminar')); opener.setCheckable(True); opener.setChecked(self.open_after())
        opener.toggled.connect(lambda value: self.window.store.set('images_open_folder', '1' if value else '0'))
        self.menu.addSeparator()
        self.menu.addAction(icon('folder'), tr('Abrir pasta “Imagens”'), lambda: self.open_folder(self.folder()))
        self.menu.addAction(icon('history'), tr('Ver imagens no histórico'), self.show_history)

    def open_after(self): return self.window.store.get('images_open_folder', '0') == '1'

    def set_output(self, value):
        if value in images.FORMATS: self.output = value; self.window.store.set('images_format', value)

    # ------------------------------------------------------------ helpers
    def destination(self):
        field = getattr(self.window, 'destination', None)
        value = field.text().strip() if field is not None else ''
        if not value: value = self.window.store.get('destination', '')
        if not value:
            from .paths import default_download_dir
            value = str(default_download_dir())
        return value

    def folder(self): return images.images_folder(self.destination())

    def refresh(self): self.layout_content()

    def resizeEvent(self, event):
        super().resizeEvent(event); self.layout_content()

    def content_width(self):
        if getattr(self, 'chat', None) is not None: return self.chat.reply_width() - 34   # v1.0.6: inside the reply
        return max(320, self.scroll.viewport().width() - 48 - 34)

    def bar_width(self, hero):
        return min(self.content_width() + 34, 680) if hero else self.content_width() + 34

    def hero_height(self):
        free = self.scroll.viewport().height() - self.headline_box.sizeHint().height() - self.bar.sizeHint().height() - 140
        return max(0, int(free / 2))

    def set_hero(self, hero, animate=True):
        """Centre stage (hero) ⇄ bar at the top. Animated unless the system asks for reduced motion."""
        from .completion_glow import reduce_motion
        from PySide6.QtCore import QVariantAnimation, QEasingCurve
        if hero == self.hero and not getattr(self, '_moving', None): return
        self.hero = hero
        if getattr(self, 'chat', None) is not None: return   # v1.0.6: the conversation moves the box
        start = (self.hero_space.height(), self.bar.width() or self.bar_width(not hero))
        end = (self.hero_height() if hero else 0, self.bar_width(hero)); self._hero_end = end
        if hero: self.stack.hide(); self.headline_box.show(); self.hero_hint.show()
        else: self.hero_hint.hide()
        if not animate or reduce_motion() or not self.isVisible():
            self._apply_hero(end, 1.0 if hero else 0.0); self._hero_done(); return
        animation = QVariantAnimation(self); animation.setDuration(M.SLOW); animation.setEasingCurve(M.smooth())
        animation.setStartValue(0.0); animation.setEndValue(1.0)
        def step(t):
            t = float(t)
            self._apply_hero((start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t), t if hero else 1 - t)
        animation.valueChanged.connect(step); animation.finished.connect(self._hero_done)
        if getattr(self, '_moving', None): self._moving.stop()
        self._moving = animation; animation.start()

    def _apply_hero(self, geometry, headline):
        self.hero_space.setFixedHeight(round(geometry[0])); self.bar.setFixedWidth(round(geometry[1]))
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        from .chat_widgets import fades
        if fades():
            effect = self.headline.graphicsEffect() or QGraphicsOpacityEffect(self.headline)
            if self.headline.graphicsEffect() is None: self.headline.setGraphicsEffect(effect)
            effect.setOpacity(max(0.0, min(1.0, headline)))
        elif self.headline.graphicsEffect() is not None: self.headline.setGraphicsEffect(None)
        full = self.headline_box.sizeHint().height()
        self.headline_box.setMaximumHeight(round(full * max(0.0, min(1.0, headline))))

    def _hero_done(self):
        self._moving = None
        self.headline_box.setVisible(self.hero)
        end = getattr(self, '_hero_end', None) or (self.hero_height() if self.hero else 0, self.bar_width(self.hero))
        self._apply_hero(end, 1.0 if self.hero else 0.0)   # the animation's own end: no final correction
        if not self.hero and self.analysis is not None: self.stack.show()

    def reveal(self):
        """The analysed result fades in and slides up a little under the bar."""
        from .completion_glow import reduce_motion
        from PySide6.QtCore import QVariantAnimation, QEasingCurve
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        if not getattr(self, '_moving', None): self.stack.show()
        if getattr(self, 'chat', None) is not None: return   # v1.0.6: the reply has its own entrance
        from .chat_widgets import fades
        if reduce_motion() or not self.isVisible() or not fades(): self.stack.setGraphicsEffect(None); return
        effect = QGraphicsOpacityEffect(self.stack); effect.setOpacity(0.0); self.stack.setGraphicsEffect(effect)
        animation = QVariantAnimation(self); animation.setDuration(M.FAST); animation.setEasingCurve(M.smooth())
        animation.setStartValue(0.0); animation.setEndValue(1.0)
        def step(t):
            t = float(t); effect.setOpacity(t)
            self.stack.setContentsMargins(0, int(18 * (1 - t)), 0, 0)
        def done():
            self.stack.setGraphicsEffect(None); self.stack.setContentsMargins(0, 0, 0, 0)
        animation.valueChanged.connect(step); animation.finished.connect(done)
        self._reveal = animation; animation.start()

    def layout_content(self):
        if not getattr(self, '_moving', None):
            self._apply_hero((self.hero_height() if self.hero else 0, self.bar_width(self.hero)), 1.0 if self.hero else 0.0)
        width = self.content_width()
        inside = 36 if getattr(self, 'chat', None) is not None else 8   # c028: in the conversation the card's own margins (16 + 16 + border)
        self.preview.fit(min(760, width - inside))
        self.ig_head.setDirection(self.ig_head.Direction.LeftToRight if width >= 820 or getattr(self, 'chat', None) is not None else self.ig_head.Direction.TopToBottom)
        if not self.tiles: return
        columns = max(2, min(5, (width + 12) // 212))
        side = min(260, (width - (columns - 1) * 12) // columns)
        key = (columns, side, len(self.tiles), id(self.tiles))
        if key == self._columns: return
        self._columns = key
        for index, tile in enumerate(self.tiles):
            tile.set_side(side); self.grid.addWidget(tile, index // columns, index % columns)
        self.grid_host.adjustSize()

    def page_changed(self, index):
        # The stack takes the height of the visible result only (no empty band under a thumbnail).
        for number in range(self.stack.count()):
            page = self.stack.widget(number)
            page.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred if number == index else QSizePolicy.Policy.Ignored)
        self.stack.adjustSize(); self.place_status()

    def place_status(self):
        slot = self.status_slots.get(self.stack.currentIndex())
        if slot is not None and slot.indexOf(self.status_host) < 0:
            if self.stack.currentIndex() in (0, 1): slot.insertWidget(1, self.status_host)
            else: slot.addWidget(self.status_host)
        self.status.setAlignment(Qt.AlignmentFlag.AlignHCenter if self.stack.currentIndex() in (0, 1) else Qt.AlignmentFlag.AlignLeft)

    def set_status(self, text, error=False, folder=None):
        self.place_status()
        self.status.setText(text); self.status_host.setVisible(bool(text))
        self.status.setStyleSheet(qss('color:#e07a6b;') if error else '')
        self.last_folder = folder; self.status_folder.setVisible(bool(folder))

    def url_changed(self, text):
        if not text.strip() and not self.hero and not self.busy():
            self.analysis = None; self.stack.setCurrentIndex(0); self.set_status(''); self.set_hero(True)
        kind = images.detect(text)
        self.source_badge.setText({'youtube': 'YouTube', 'instagram': 'Instagram'}.get(kind, ''))
        self.source_badge.setVisible(bool(kind)); self.analyze_button.setEnabled(bool(kind) and not self.busy())

    def busy(self): return any(job[0] == 'analyze' for job in self.pending.values())

    def show_history(self):
        self.window.navigate('history')
        if hasattr(self.window, 'history_page'): self.window.history_page.set_kind('image')

    def open_folder(self, folder):
        folder = Path(folder or self.folder())
        if not folder.is_dir():
            try: folder.mkdir(parents=True, exist_ok=True)
            except OSError: return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def open_link(self, url):
        """History 'Baixar novamente': fill the link and analyze again (nothing is saved by itself)."""
        self.window.navigate('images'); self.url.setText(url); self.analyze()

    # ------------------------------------------------------------ analysis
    def analyze(self):
        url = self.url.text().strip()
        if not images.detect(url):
            self.set_status(tr('Cole um link de vídeo do YouTube ou de um post do Instagram.'), True)
            if getattr(self, 'chat', None) is not None and self.chat.state == 'hero': self.chat.warn(tr('Cole um link de vídeo do YouTube ou de um post do Instagram.'))
            return
        if self.busy(): return
        self.analyze_button.setEnabled(False); self.set_status(''); self.activity.set_state('processing')
        self.set_hero(False)
        token = self.jobs.run(images.analyze, url); self.pending[token] = ('analyze', url)
        if getattr(self, 'chat', None) is not None:
            from . import images_chat
            images_chat.started(self, url)

    def show_analysis(self, analysis):
        self.analysis = analysis
        if self.hero: self.set_hero(False)
        if not getattr(self, '_moving', None): self.stack.show()
        if analysis['source'] == 'youtube':
            for size in analysis['sizes']: size['pixmap'] = pixmap_from(size['data'])
            self.size_menu.clear(); group = QActionGroup(self.size_menu); group.setExclusive(True)
            for size in analysis['sizes']:
                action = self.size_menu.addAction('{} · {}×{}'.format(tr(size['label']), size['width'], size['height']))
                action.setCheckable(True); group.addAction(action); action.setData(size['key'])
                action.triggered.connect(lambda checked=False, key=size['key']: self.pick_size(key))
            preferred = self.window.store.get('images_default_size', 'maxresdefault')   # v1.0.6: Configurações › Imagens
            keys = [size['key'] for size in analysis['sizes']]
            order = ('maxresdefault', 'sddefault', 'hqdefault', 'mqdefault'); start = order.index(preferred) if preferred in order else 0
            self.pick_size(next((key for key in order[start:] if key in keys), keys[0]))
            self.stack.setCurrentIndex(1); self.set_status('')
        else:
            for tile in self.tiles: tile.deleteLater()
            self.tiles = []; self._columns = None
            for item in analysis['images']:
                tile = Tile(item['index'], pixmap_from(item['data'], 640), item.get('kind', 'image'))
                tile.setChecked(self.window.store.get('images_select_all', '0') == '1' or len(analysis['images']) == 1)   # v1.0.6 setting (c028: off by default)
                tile.toggled.connect(self.selection_changed); self.tiles.append(tile)
            photos = sum(item.get('kind', 'image') == 'image' for item in analysis['images']); videos = len(analysis['images']) - photos
            parts = []
            if photos: parts.append(tr('1 foto') if photos == 1 else tr('{n} fotos').format(n=photos))
            if videos: parts.append(tr('1 vídeo') if videos == 1 else tr('{n} vídeos').format(n=videos))
            self.ig_title.setText('@{}  ·  {}'.format(analysis.get('author') or 'instagram', ', '.join(parts)))
            many = len(self.tiles) > 1; in_chat = getattr(self, 'chat', None) is not None   # c028: the conversation has Selecionar tudo / Desmarcar tudo
            self.pick_buttons['all'].setVisible(many); self.pick_buttons['none'].setVisible(many)
            kinds = bool(many and photos and videos and not in_chat)
            self.pick_buttons['image'].setVisible(kinds); self.pick_buttons['video'].setVisible(kinds)
            self.stack.setCurrentIndex(2); self.layout_content(); self.selection_changed(); self.set_status('')
        if getattr(self, 'chat', None) is not None:
            from . import images_chat
            images_chat.answered(self, analysis)

    def pick_size(self, key):
        size = self.current_size(key)
        if not size: return
        self.size_key = size['key']; self.preview.set_image(size['pixmap'])
        self.size_button.setText('{} · {}×{}'.format(tr(size['label']), size['width'], size['height']))
        for action in self.size_menu.actions(): action.setChecked(action.data() == size['key'])

    def current_size(self, key=None):
        if not self.analysis or self.analysis['source'] != 'youtube': return None
        key = key or self.size_key
        return next((size for size in self.analysis['sizes'] if size['key'] == key), self.analysis['sizes'][0])

    def selected(self):
        if not self.analysis or self.analysis['source'] != 'instagram': return []
        return [item for item, tile in zip(self.analysis['images'], self.tiles) if tile.isChecked()]

    def select_kind(self, kind):
        for tile in self.tiles: tile.setChecked(kind == 'all' or tile.kind == kind)
        self.selection_changed()

    def selection_changed(self, *unused):
        chosen = self.selected(); photos = sum(item.get('kind', 'image') == 'image' for item in chosen); videos = len(chosen) - photos
        if not chosen: text = tr('Baixar')   # c028: nothing marked yet (the photos come unmarked)
        elif videos and photos: text = tr('Baixar {n} itens').format(n=len(chosen))
        elif videos: text = tr('Baixar 1 vídeo') if videos == 1 else tr('Baixar {n} vídeos').format(n=videos)
        else: text = tr('Baixar 1 imagem') if photos == 1 else tr('Baixar {n} imagens').format(n=photos)
        self.ig_save.setText(text); self.ig_save.setEnabled(bool(chosen) and not any(job[0] == 'save' for job in self.pending.values()))
        self.ig_copy.setEnabled(len(chosen) == 1 and photos == 1)

    # ------------------------------------------------------------ copy / save
    def copy_data(self, data):
        image = QImage.fromData(data)
        if image.isNull(): return
        QApplication.clipboard().setImage(image); self.set_status(tr('Imagem copiada. Cole onde quiser (⌘V).'))

    def copy_youtube(self):
        size = self.current_size()
        if size: self.copy_data(size['data'])

    def copy_instagram(self):
        chosen = self.selected()
        if len(chosen) == 1 and chosen[0].get('kind', 'image') == 'image': self.copy_data(chosen[0]['data'])

    def save_youtube(self):
        size = self.current_size()
        if not size: return
        analysis = self.analysis
        self.start_save([dict(kind='image', data=size['data'], stem=images.youtube_stem(analysis, size), thumb=size['url'])],
                        analysis['url'], analysis['title'], analysis.get('author'))

    def save_instagram(self):
        chosen = self.selected(); analysis = self.analysis
        if not chosen: return
        items = [dict(kind=item.get('kind', 'image'), data=item['data'], url=item.get('url'),
                      stem=images.instagram_stem(analysis, item['index'])) for item in chosen]
        self.start_save(items, analysis['url'], analysis['title'], analysis.get('author'))

    def start_save(self, items, source_url, title, author, batch=None):
        folder = self.folder(); videos_folder = Path(self.destination()); output = self.output
        self.yt_save.setEnabled(False); self.ig_save.setEnabled(False)
        self.set_status(''); self.activity.set_state('processing')
        if batch is None and getattr(getattr(self, 'chat', None), 'turn', None) is not None:   # c029: Horizon "types" while it saves
            from . import images_chat
            images_chat.saving(self)
        def work():
            saved = []; failed = 0
            for item in items:
                try:
                    if item['kind'] == 'video':
                        saved.append((images.save_video(item['url'], videos_folder, item['stem']), None))
                    else:
                        data = item.get('data') if item.get('data') is not None else images.fetch(item['url'])
                        saved.append((images.save(data, folder, item['stem'], output), item.get('thumb')))
                except Exception: failed += 1
            return dict(saved=saved, failed=failed, folder=str(folder), videos_folder=str(videos_folder))
        token = self.jobs.run(work); self.pending[token] = ('save', source_url, title, author, batch)
        work_watch = getattr(getattr(self.window, 'topbar', None), 'work', None)
        if work_watch is not None: work_watch.kick('images')   # c048c: the Imagens tab shows it, even a quick save
        return token

    def job_finished(self, token, result, error):
        job = self.pending.pop(token, None)
        if not job: return
        if not self.pending: self.activity.clear()
        if job[0] == 'analyze':
            self.analyze_button.setEnabled(bool(images.detect(self.url.text())))
            if error is not None:
                text = str(error) if isinstance(error, images.ImageError) else tr('Não foi possível analisar este link.')
                if self.analysis is None: self.stack.setCurrentIndex(0); self.set_hero(True)
                self.set_status(tr(text), True)
                if getattr(self, 'chat', None) is not None:
                    from . import images_chat
                    images_chat.failed(self, tr(text))
                return
            self.show_analysis(result); self.reveal(); return
        _, source_url, title, author, batch = job
        self.yt_save.setEnabled(True); self.selection_changed()
        result = result or {}
        saved = result.get('saved', []); failed = result.get('failed', 0) + (1 if error else 0)
        self.last_save_saved, self.last_save_failed = len(saved), failed   # c048c: the tab's dot (green / red)
        for item, thumb in saved:
            try: images.record(self.window.store, item, source_url, title, author, thumb)
            except Exception: pass
        if saved and hasattr(self.window, 'mark_history_new'): self.window.mark_history_new()  # v1.0.6
        photos = [item for item, _ in saved if not item.get('video')]; videos = [item for item, _ in saved if item.get('video')]
        folder = result.get('folder') if photos else result.get('videos_folder') if videos else None
        if batch and batch in self.batches:
            self.batches[batch].update(done=True, saved=len(saved), failed=failed, folder=folder or str(self.folder()),
                                       paths=[item['path'] for item, _ in saved])
        if saved:
            parts = []
            if photos: parts.append(tr('1 imagem salva em “Imagens”') if len(photos) == 1 else tr('{n} imagens salvas em “Imagens”').format(n=len(photos)))
            if videos: parts.append(tr('1 vídeo salvo na pasta de downloads') if len(videos) == 1 else tr('{n} vídeos salvos na pasta de downloads').format(n=len(videos)))
            text = ' · '.join(parts) + '.'
            if failed: text += ' ' + tr('{n} não puderam ser salvas.').format(n=failed)
            if batch is None and getattr(getattr(self, 'chat', None), 'turn', None) is not None:   # c029: the answer comes in the conversation
                from . import images_chat
                images_chat.saved(self, len(photos), len(videos), failed, result.get('folder'), result.get('videos_folder'))
            else: self.set_status(text, False, folder)
            if self.open_after(): self.open_folder(folder)
        else:
            if batch is None and getattr(getattr(self, 'chat', None), 'turn', None) is not None:
                from . import images_chat
                images_chat.save_failed(self, tr('Nenhuma imagem pôde ser salva. Verifique a pasta de downloads e tente de novo.'))
            else: self.set_status(tr('Nenhuma imagem pôde ser salva. Verifique a pasta de downloads e tente de novo.'), True)
        if getattr(self.window, 'pages', None) is not None and hasattr(self.window, 'history_page') and self.window.pages.currentWidget() is self.window.history_page:
            self.window.history_page.refresh()

    # ------------------------------------------------------------ Companion
    def companion_save(self, addresses, author, post_url, code, video_indexes=()):
        """Items collected by the Companion in the user's browser: fetched (allow-listed CDN) and saved
        in the background — photos in “Imagens”, videos in the downloads folder."""
        batch = uuid.uuid4().hex
        self.batches[batch] = dict(done=False, saved=0, failed=0, total=len(addresses), folder=str(self.folder()), paths=[])
        analysis = dict(author=author or 'instagram', id=code)
        videos = set(video_indexes or ())
        items = [dict(kind='video' if index in videos else 'image', url=address, data=None,
                      stem=images.instagram_stem(analysis, index)) for index, address in enumerate(addresses, 1)]
        self.start_save(items, post_url, '{} – post {}'.format(author or 'instagram', code), author, batch)
        return batch

    def new_conversation(self):
        from . import images_chat
        if getattr(self, 'chat', None) is not None: images_chat.new_conversation(self)

    def closeEvent(self, event):
        self.jobs.close(); super().closeEvent(event)
