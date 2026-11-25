"""v1.0.6: one window with the sections on top (canvas "Janela única").

Left: the logo (click = light/dark, hold = pink, as before) and the name. Centre: the section
switcher (Baixar · Imagens · Transcrever · Histórico) with a pill that slides to the chosen tab and a
green dot on Histórico when something new was saved. Right: "Fila · N" (opens the download list),
new conversation and Configurações. The old sidebar stays built (hidden) so every existing call keeps
working; navigation still goes through Window.navigate().
"""
from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget

from .i18n import tr
from .theme import T

TAB_W = 118
TAB_H = 36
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
        self.setObjectName('sectionTab')

    def set_dot(self, on):
        if self.dot != on: self.dot = on; self.update()

    def sizeHint(self): return QSize(TAB_W, TAB_H)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = self.font(); font.setPixelSize(14); font.setWeight(font.Weight.DemiBold if self.isChecked() else font.Weight.Medium)
        p.setFont(font); p.setPen(QColor(T('text') if self.isChecked() or self.underMouse() else T('text_sec')))
        metrics = p.fontMetrics(); width = metrics.horizontalAdvance(self.text()) + (13 if self.dot else 0)
        x = (self.width() - width) / 2
        p.drawText(QRectF(x, 0, width, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        if self.dot:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('accent')))
            p.drawEllipse(QRectF(x + width - 7, self.height() / 2 - 3.5, 7, 7))
        if self.hasFocus():
            p.setPen(QPen(QColor(T('accent')), 1.5)); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), 16, 16)

    def enterEvent(self, event): self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.update(); super().leaveEvent(event)


class SectionSwitcher(QWidget):
    """Rounded track with the four tabs; the selected pill slides (DOCK curve, 500 ms)."""
    picked = Signal(str)

    def __init__(self):
        super().__init__(); self.setObjectName('sectionSwitcher')
        self.setFixedSize(4 * TAB_W + 8, TAB_H + 8)
        self.tabs = {}; self.current = 'download'; self.pill_x = 4.0; self.animation = None
        for index, (key, title) in enumerate(SECTIONS):
            tab = SectionTab(key, tr(title)); tab.setParent(self); tab.move(4 + index * TAB_W, 4)
            tab.clicked.connect(lambda checked=False, name=key: self.picked.emit(name))
            self.tabs[key] = tab
        self.tabs['download'].setChecked(True)

    def select(self, key, animate=True):
        if key not in self.tabs: return
        for name, tab in self.tabs.items(): tab.setChecked(name == key)
        target = 4.0 + [k for k, _ in SECTIONS].index(key) * TAB_W
        self.current = key
        from .completion_glow import reduce_motion
        if self.animation is not None: self.animation.stop(); self.animation = None
        if not animate or reduce_motion() or not self.isVisible():
            self.pill_x = target; self.update(); return
        animation = QVariantAnimation(self); animation.setDuration(500); animation.setEasingCurve(dock_curve())
        animation.setStartValue(float(self.pill_x)); animation.setEndValue(float(target))
        animation.valueChanged.connect(lambda value: (setattr(self, 'pill_x', float(value)), self.update()))
        self.animation = animation; animation.start()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(QColor(T('border')), 1)); p.setBrush(QColor(T('surface'))); p.drawRoundedRect(rect, 22, 22)
        if self.current is None: return   # Configurações: no section is selected
        p.setBrush(QColor(T('raised'))); p.drawRoundedRect(QRectF(self.pill_x, 4, TAB_W, TAB_H).adjusted(0.5, 0.5, -0.5, -0.5), 18, 18)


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
        self.new_button = self.round_button('edit', tr('Nova conversa'), lambda: window.new_conversation())
        self.settings_button = self.round_button('settings', tr('Configurações'), lambda: window.navigate('settings'))
        row.addWidget(self.new_button); row.addWidget(self.settings_button)
        self.switcher = SectionSwitcher(); self.switcher.setParent(self)
        self.switcher.picked.connect(lambda key: window.navigate(key))

    def round_button(self, glyph, title, callback):
        from .visuals import icon
        item = QPushButton(); item.setObjectName('roundIcon'); item.setIcon(icon(glyph)); item.setIconSize(QSize(17, 17))
        item.setFixedSize(36, 36); item.setToolTip(title); item.setAccessibleName(title)
        item.setCursor(Qt.CursorShape.PointingHandCursor); item.clicked.connect(callback)
        return item

    def resizeEvent(self, event):
        super().resizeEvent(event)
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
