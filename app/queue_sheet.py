"""v1.0.6: "Fila · N" in the top bar opens the download list as a panel sliding in from the right.

The list is the same DownloadQueueView as before (same rows, filters, Limpar tudo, Remover
selecionados, Cancelar, details); while the panel is open it lives inside it and goes back to its
place afterwards, so nothing about the queue changes."""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .chat_widgets import DOCK, EASE, animate, calm
from .i18n import tr


class Scrim(QWidget):
    def __init__(self, parent, sheet):
        super().__init__(parent); self.sheet = sheet; self.alpha = 0.0
    def paintEvent(self, event):
        p = QPainter(self); p.fillRect(self.rect(), QColor(0, 0, 0, int(110 * self.alpha)))
    def mousePressEvent(self, event): self.sheet.close_sheet()


class QueueSheet(QFrame):
    WIDTH = 600

    def __init__(self, window):
        host = window.centralWidget(); super().__init__(host); self.window = window; self.setObjectName('queueSheet')
        self.scrim = Scrim(host, self); self.scrim.hide(); self.hide(); self.t = 0.0; self.motion = None; self.open = False
        box = QVBoxLayout(self); box.setContentsMargins(0, 14, 0, 8); box.setSpacing(4)
        head = QHBoxLayout(); head.setContentsMargins(22, 0, 14, 0)
        title = QLabel(tr('Fila de downloads')); title.setObjectName('sheetTitle'); head.addWidget(title); head.addStretch(1)
        close = QPushButton('✕'); close.setObjectName('roundIcon'); close.setFixedSize(30, 30); close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setAccessibleName(tr('Fechar a fila')); close.setToolTip(tr('Fechar')); close.clicked.connect(self.close_sheet); head.addWidget(close)
        box.addLayout(head); self.body = box
        host.installEventFilter(self)

    # the list is borrowed from the classic page while the panel is open
    def borrow(self):
        q = self.window.download_queue; layout = q.parentWidget().layout() if q.parentWidget() else None
        if q.parentWidget() is self: return
        self.home = (layout, layout.indexOf(q) if layout is not None else -1)
        q.in_sheet = self; q.heading.hide(); self.body.addWidget(q, 1); q.show(); q.refresh()

    def give_back(self):
        q = self.window.download_queue
        if q.parentWidget() is not self: return
        q.in_sheet = None; q.heading.show(); layout, index = getattr(self, 'home', (None, -1))
        if layout is not None: layout.insertWidget(max(0, index), q)

    def table_room(self, q):
        other = q.height() - q.table.height() if q.table.isVisible() else q.sizeHint().height()
        return max(120, self.height() - 60 - other)

    def geometry_for(self, t):
        host = self.parentWidget(); top = self.window.topbar.height() if hasattr(self.window, 'topbar') else 0
        width = min(self.WIDTH, host.width() - 40); x = host.width() - int((width + 16) * t)
        return QRect(x, top + 8, width, host.height() - top - 16)

    def place(self):
        host = self.parentWidget(); top = self.window.topbar.height() if hasattr(self.window, 'topbar') else 0
        self.scrim.setGeometry(0, top, host.width(), host.height() - top); self.scrim.alpha = self.t; self.scrim.update()
        self.setGeometry(self.geometry_for(self.t))

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.Type.Resize and (self.isVisible() or self.open): self.place()
        return False

    def toggle(self):
        self.close_sheet() if self.open else self.open_sheet()

    def open_sheet(self):
        self.open = True; self.borrow(); self.scrim.show(); self.show(); self.scrim.raise_(); self.raise_()
        self.run(1.0)

    def close_sheet(self):
        if not self.open: return
        self.open = False; self.run(0.0, done=self.finish_close)

    def finish_close(self):
        if self.open: return
        self.hide(); self.scrim.hide(); self.give_back()

    def run(self, target, done=None):
        if self.motion is not None: self.motion.stop(); self.motion = None
        if calm() or not self.window.isVisible():
            self.t = target; self.place()
            if done: done()
            return
        start = self.t
        def step(t): self.t = start + (target - start) * t; self.place()
        def end():
            self.motion = None
            if done: done()
        self.motion = animate(self, 420, step, DOCK() if target else EASE(), done=end)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape: self.close_sheet(); return
        super().keyPressEvent(event)
