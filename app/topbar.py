"""v1.0.6: one window with the sections on top (canvas "Janela única").

Left: the logo (click = light/dark, hold = pink, as before) and the name. Centre: the section
switcher (Baixar · Imagens · Transcrever · Histórico) with a pill that slides to the chosen tab and a
green dot on Histórico when something new was saved. Right: "Fila · N" (opens the download list),
new conversation and Configurações. The old sidebar stays built (hidden) so every existing call keeps
working; navigation still goes through Window.navigate().
"""
from PySide6.QtCore import QEasingCurve, QObject, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget

from .i18n import tr
from .theme import T
from . import motion as M   # c037: the motion rule

TAB_W = 118
TAB_H = 36
REFERO_NAV = True   # c035 (canvas "Refero", approved): smaller track, tabs as wide as their names, flat dark rail
R_PAD, R_TAB_H, R_SIDE = 3, 26, 11
SECTIONS = (('download', 'Baixar'), ('images', 'Imagens'), ('transcribe', 'Transcrever'), ('history', 'Histórico'))


def dock_curve():
    """iOS-like sheet move (cubic-bezier(.32,.72,0,1))."""
    curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
    curve.addCubicBezierSegment(QPointF_(0.32, 0.72), QPointF_(0.0, 1.0), QPointF_(1.0, 1.0))
    return curve


def QPointF_(x, y):
    from PySide6.QtCore import QPointF
    return QPointF(x, y)


class SectionTab(QAbstractButton):
    def __init__(self, key, title):
        super().__init__(); self.key = key; self.setText(title); self.setCheckable(True)
        self.setFixedSize(TAB_W, TAB_H); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(title); self.dot = False; self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        # c048 (canvas "Abas", option D, approved 05/12): work on this tab while you are on another one - the
        # download bar's green-to-blue passes through the letters; when it ends, a dot (green, red on error)
        self.working = False; self.phase = 0.0; self.mark = None
        self.setObjectName('sectionTab')
        if REFERO_NAV:
            font = self.font(); font.setPixelSize(13); font.setWeight(font.Weight.DemiBold)
            from PySide6.QtGui import QFontMetrics
            width = QFontMetrics(font).horizontalAdvance(title) + 2 * R_SIDE + 13   # room for the green dot
            self.setFixedSize(width, R_TAB_H)

    def set_dot(self, on):
        if self.dot != on: self.dot = on; self.update()

    def set_work(self, working=None, mark=None, tip=None):
        changed = False
        if working is not None and working != self.working: self.working = working; changed = True
        if mark is not False and mark != self.mark: self.mark = mark; changed = True
        if tip is not None and tip != self.toolTip(): self.setToolTip(tip)
        if changed: self.update()

    def ink(self, x, width):
        """The pen for the letters while working: the base colour with the green-to-blue band passing through."""
        from .completion_glow import reduce_motion
        base = QColor(T('text') if self.isChecked() else T('text_sec')); accent = QColor(T('accent')); info = QColor(T('info'))
        if reduce_motion():   # still: just a green tint
            tint = QColor(int(base.red() * .55 + accent.red() * .45), int(base.green() * .55 + accent.green() * .45), int(base.blue() * .55 + accent.blue() * .45))
            return QPen(tint)
        band = max(28.0, width * .55); centre = x - band + self.phase * (width + 2 * band)
        g = QLinearGradient(centre - band, 0, centre + band, 0)
        g.setColorAt(0, base); g.setColorAt(.35, accent); g.setColorAt(.65, info); g.setColorAt(1, base)
        return QPen(QBrush(g), 1)

    def sizeHint(self): return self.size() if REFERO_NAV else QSize(TAB_W, TAB_H)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = self.font(); font.setPixelSize(13 if REFERO_NAV else 14)
        font.setWeight(font.Weight.DemiBold if self.isChecked() or REFERO_NAV else font.Weight.Medium)
        p.setFont(font); p.setPen(QColor(T('text') if self.isChecked() or self.underMouse() else T('text_sec')))
        dotted = self.dot or self.mark in ('done', 'error')
        metrics = p.fontMetrics(); text_w = metrics.horizontalAdvance(self.text()); width = text_w + (13 if dotted else 0)
        x = (self.width() - width) / 2
        if self.working: p.setPen(self.ink(x, text_w))   # c048b (user): on its own tab too
        p.drawText(QRectF(x, 0, width, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        if dotted:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('danger') if self.mark == 'error' else T('accent')))
            p.drawEllipse(QRectF(x + width - 7, self.height() / 2 - 3.5, 7, 7))
        if self.hasFocus():
            p.setPen(QPen(QColor(T('accent')), 1.5)); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), 7 if REFERO_NAV else 16, 7 if REFERO_NAV else 16)

    def enterEvent(self, event): self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.update(); super().leaveEvent(event)


class SectionSwitcher(QWidget):
    """Rounded track with the four tabs; the selected pill slides (DOCK curve, 500 ms)."""
    picked = Signal(str)

    def __init__(self):
        super().__init__(); self.setObjectName('sectionSwitcher')
        self.tabs = {}; self.current = 'download'; self.pill_x = 4.0; self.pill_w = float(TAB_W); self.animation = None
        pad = R_PAD if REFERO_NAV else 4; x = pad; self.slots = {}
        for index, (key, title) in enumerate(SECTIONS):
            tab = SectionTab(key, tr(title)); tab.setParent(self); tab.move(x, pad)
            tab.clicked.connect(lambda checked=False, name=key: self.picked.emit(name))
            self.tabs[key] = tab; self.slots[key] = (float(x), float(tab.width()))
            x += tab.width() + (2 if REFERO_NAV else 0)
        height = (R_TAB_H if REFERO_NAV else TAB_H) + 2 * pad
        self.setFixedSize(x - (2 if REFERO_NAV else 0) + pad, height)
        self.pill_x, self.pill_w = self.slots['download']
        self.tabs['download'].setChecked(True)

    def select(self, key, animate=True):
        if key not in self.tabs: return
        for name, tab in self.tabs.items(): tab.setChecked(name == key)
        target, target_w = self.slots[key]
        self.current = key
        from .completion_glow import reduce_motion
        if self.animation is not None: self.animation.stop(); self.animation = None
        if not animate or reduce_motion() or not self.isVisible():
            self.pill_x, self.pill_w = target, target_w; self.update(); return
        animation = QVariantAnimation(self); animation.setDuration(M.FAST); animation.setEasingCurve(M.smooth())   # c037
        animation.setStartValue(0.0); animation.setEndValue(1.0); x0, w0 = self.pill_x, self.pill_w
        animation.valueChanged.connect(lambda k: (setattr(self, 'pill_x', x0 + (target - x0) * k), setattr(self, 'pill_w', w0 + (target_w - w0) * k), self.update()))
        self.animation = animation; animation.start()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if REFERO_NAV:   # c035: the Refero rail - dark, a fine ring, the pill a flat lighter grey
            dark = T('window').lower() == '#111214'
            ring = QColor(255, 255, 255, 18) if dark else QColor(T('border'))
            p.setPen(QPen(ring, 1)); p.setBrush(QColor('#0F1012') if dark else QColor(T('surface'))); p.drawRoundedRect(rect, 10, 10)
            if self.current is None: return
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#2A2B30') if dark else QColor(T('raised')))
            p.drawRoundedRect(QRectF(self.pill_x, R_PAD, self.pill_w, R_TAB_H), 7, 7); return
        p.setPen(QPen(QColor(T('border')), 1)); p.setBrush(QColor(T('surface'))); p.drawRoundedRect(rect, 22, 22)
        if self.current is None: return   # Configurações: no section is selected
        p.setBrush(QColor(T('raised'))); p.drawRoundedRect(QRectF(self.pill_x, 4, self.pill_w, TAB_H).adjusted(0.5, 0.5, -0.5, -0.5), 18, 18)


class WorkWatch(QObject):
    """c048: looks at the download queue and the transcription twice a second; the tab of the work that runs shows it
    (c048b, user 05/12: on its own tab as well - it vanished there and seemed to restart oddly when you left), and when it ends leaves a dot until you open that tab. The colour passes
    through the letters in 2.5 s, again and again (option D, "passa e recomeça")."""
    SWEEP_S = 2.5

    def __init__(self, window, switcher):
        super().__init__(switcher); self.window = window; self.switcher = switcher; self.was = {}; self.last = {}
        self.forced = {}   # c048c: a job too quick for the half-second look still shows for a moment (kick)
        self.poll = QTimer(self); self.poll.setInterval(500); self.poll.timeout.connect(self.check); self.poll.start()
        self.frame = QTimer(self); self.frame.setInterval(33); self.frame.timeout.connect(self.step)
        import time; self.clock = time.monotonic

    def download_state(self):
        """c048c (user, 05/12): only a real download - not the link being looked at or the options being asked."""
        w = self.window; model = getattr(getattr(w, 'download_queue', None), 'model', None)
        item = model.active if model is not None else None
        if item is not None:
            self.last['download'] = item['id']
            waiting = sum(1 for i in model.items if i['status'] == 'pending')
            percent = item.get('percent'); title = item.get('title') or ''
            tip = tr('Baixando: ') + title + (f' · {round(percent)}%' if isinstance(percent, (int, float)) else '') + (f' · +{waiting} na fila' if waiting else '')
            return True, tip
        if callable(getattr(w, 'busy', None)) and w.busy() and getattr(w, 'operation_state', '') in ('downloading', 'processing'):
            return True, tr('Baixando…')
        return False, ''

    def download_outcome(self):
        w = self.window; model = getattr(getattr(w, 'download_queue', None), 'model', None)
        identity = self.last.get('download')
        if model is not None and identity:
            item = model.get(identity)
            if item is not None: return {'completed': 'done', 'failed': 'error'}.get(item['status'])
        state = getattr(w, 'operation_state', '')
        return {'success': 'done', 'error': 'error'}.get(state)

    def transcription_state(self):
        """c048c: only a transcription that runs - not the link's audio being looked up."""
        page = getattr(self.window, 'transcription_page', None)
        if page is not None and callable(getattr(page, 'busy', None)) and page.busy() and getattr(page, 'current_action', 'transcribe') != 'analyze':
            return True, tr('Transcrevendo…')
        return False, ''

    def images_state(self):
        """c048c: images being saved (not the link being looked at)."""
        page = getattr(self.window, 'images_page', None); pending = getattr(page, 'pending', None) or {}
        saving = sum(1 for job in pending.values() if job and job[0] == 'save')
        return (True, tr('Salvando imagens…')) if saving else (False, '')

    def images_outcome(self):
        page = getattr(self.window, 'images_page', None)
        return 'error' if getattr(page, 'last_save_failed', 0) and not getattr(page, 'last_save_saved', 0) else 'done'

    def kick(self, key, seconds=1.6):
        """A job just started: show it now (and for a moment even if it ends before the next look)."""
        self.forced[key] = self.clock() + seconds; self.check()

    def transcription_outcome(self):
        page = getattr(self.window, 'transcription_page', None)
        return {'completed': 'done', 'finished': 'done', 'failed': 'error'}.get(getattr(page, 'terminal', None))

    def check(self):
        current = self.switcher.current
        for key, state, outcome in (('download', self.download_state, self.download_outcome),
                                    ('images', self.images_state, self.images_outcome),
                                    ('transcribe', self.transcription_state, self.transcription_outcome)):
            tab = self.switcher.tabs.get(key)
            if tab is None: continue
            try: busy, tip = state()
            except Exception: busy, tip = False, ''
            if not busy and self.forced.get(key, 0) > self.clock(): busy, tip = True, tip or tab.toolTip()
            ended = self.was.get(key) and not busy
            self.was[key] = busy
            mark = False   # unchanged
            if ended and current != key:
                try: mark = outcome()
                except Exception: mark = None
            if busy: note = tip
            elif mark == 'done': note = {'download': tr('Download concluído'), 'images': tr('Imagens salvas')}.get(key, tr('Transcrição concluída'))
            elif mark == 'error': note = {'download': tr('O download falhou'), 'images': tr('Algumas imagens não foram salvas')}.get(key, tr('A transcrição falhou'))
            else: note = None if tab.mark else ''
            tab.set_work(busy, mark, note)
        running = any(t.working for t in self.switcher.tabs.values())
        if running and not self.frame.isActive(): self.frame.start()
        elif not running and self.frame.isActive(): self.frame.stop()

    def step(self):
        phase = (self.clock() % self.SWEEP_S) / self.SWEEP_S   # from the clock: switching tabs never restarts it
        for tab in self.switcher.tabs.values():
            if tab.working: tab.phase = phase; tab.update()

    def opened(self, key):
        """You opened the tab: its dot has been seen."""
        tab = self.switcher.tabs.get(key)
        if tab is not None and tab.mark: tab.set_work(None, None, '')


class TopBar(QFrame):
    def __init__(self, window):
        super().__init__(); self.window = window; self.setObjectName('topBar'); self.setFixedHeight(60)
        row = QHBoxLayout(self); row.setContentsMargins(20, 0, 20, 0); row.setSpacing(10)
        from .visuals import BrandMark, icon
        self.brand = QWidget(); brand = QHBoxLayout(self.brand); brand.setContentsMargins(8, 0, 8, 0); brand.setSpacing(10)
        self.brand_mark = BrandMark(26, on_click=lambda: window.toggle_theme(), on_hold=lambda: window.hold_theme())
        self.brand_mark.setToolTip(tr('Alternar tema claro/escuro')); brand.addWidget(self.brand_mark)
        name = QLabel('Horizonte'); name.setObjectName('topBrand'); brand.addWidget(name)
        row.addWidget(self.brand); row.addStretch(1)
        self.queue_pill = QPushButton(); self.queue_pill.setObjectName('queuePill'); self.queue_pill.setIcon(icon('list'))
        self.queue_pill.setCursor(Qt.CursorShape.PointingHandCursor); self.queue_pill.setFixedHeight(30)
        self.queue_pill.setToolTip(tr('Itens na fila de downloads')); self.queue_pill.clicked.connect(lambda: window.show_queue_sheet())
        self.queue_pill.setText(tr('Fila · {n}').format(n=0)); row.addWidget(self.queue_pill)
        self.queue_pill.setFocusPolicy(Qt.FocusPolicy.NoFocus)   # c045 (02/12): no focus frame left on it after a click
        self.new_button = self.round_button('edit', tr('Nova conversa'), lambda: window.new_conversation())
        self.settings_button = self.round_button('settings', tr('Configurações'), lambda: window.navigate('settings'))
        # c052: the tutorials, from here only (after the first time)
        self.help_button = self.round_button('help', tr('Tutoriais'), lambda: self.open_help())
        row.addWidget(self.new_button); row.addWidget(self.help_button); row.addWidget(self.settings_button)
        self.new_button.hide()   # c045 (user, 02/12): the pen (Nova conversa) is switched off - kept, hidden
        self.switcher = SectionSwitcher(); self.switcher.setParent(self)
        self.work = WorkWatch(window, self.switcher)   # c048
        self.switcher.picked.connect(lambda key: window.navigate(key))

    def open_help(self):
        from .tutorials import help_menu
        help_menu(self.window, self.help_button)

    def set_integrated(self, on):
        """macOS: the window buttons are inside this bar (mac_titlebar), so it leaves them room on the left
        and works as the title bar (drag to move, double-click to zoom)."""
        from .mac_titlebar import BAND, LEFT_ROOM
        self.integrated = bool(on)
        if on:
            self.setFixedHeight(BAND); self.layout().setContentsMargins(LEFT_ROOM, 0, 16, 0)
            self.resizeEvent(None)

    # v1.0.6.1: dragging the bar moves the window (the system move did not start from here on macOS)
    def mousePressEvent(self, event):
        if getattr(self, 'integrated', False) and event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.window.frameGeometry().topLeft(); event.accept(); return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        drag = getattr(self, '_drag', None)
        if drag is not None and event.buttons() & Qt.MouseButton.LeftButton and not self.window.isMaximized():
            self.window.move(event.globalPosition().toPoint() - drag); event.accept(); return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag = None; super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if getattr(self, 'integrated', False) and event.button() == Qt.MouseButton.LeftButton:
            self.window.showNormal() if self.window.isMaximized() else self.window.showMaximized(); return
        super().mouseDoubleClickEvent(event)

    def round_button(self, glyph, title, callback):
        from .visuals import icon
        item = QPushButton(); item.setObjectName('roundIcon'); item.setIcon(icon(glyph)); item.setIconSize(QSize(17, 17))
        item.setFixedSize(36, 36); item.setToolTip(title); item.setAccessibleName(title)
        item.setCursor(Qt.CursorShape.PointingHandCursor); item.clicked.connect(callback)
        item.setFocusPolicy(Qt.FocusPolicy.NoFocus)   # c045: no focus frame after a click
        return item

    def resizeEvent(self, event):
        if event is not None: super().resizeEvent(event)
        # centred on the window, whatever the widths on the sides
        self.switcher.move(int((self.width() - self.switcher.width()) / 2), int((self.height() - self.switcher.height()) / 2))

    def set_queue(self, count):
        self.queue_pill.setText(tr('Fila · {n}').format(n=count))  # always there: it is the way to the download list

    def set_section(self, key, animate=True):
        if key in self.switcher.tabs: self.switcher.select(key, animate)
        else:
            for tab in self.switcher.tabs.values(): tab.setChecked(False)
            self.switcher.current = None; self.switcher.update()
        self.settings_button.setProperty('active', key == 'settings'); self.settings_button.style().unpolish(self.settings_button); self.settings_button.style().polish(self.settings_button)
