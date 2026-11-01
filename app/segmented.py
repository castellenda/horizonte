"""Compact source selector, with the same small selection API used by the page."""
from PySide6.QtCore import Signal, QSize
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QButtonGroup, QSizePolicy
from .i18n import tr
from .visuals import icon


class SourceSwitch(QFrame):
    currentIndexChanged = Signal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName('sourceSwitch')
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self._index = 0
        self.buttons = []
        self.group = QButtonGroup(self)
        row = QHBoxLayout(self); row.setContentsMargins(2, 2, 2, 2); row.setSpacing(2)
        for index, (text, glyph) in enumerate((('Link de vídeo', 'link'), ('Arquivo local', 'file'))):
            button = QPushButton(tr(text)); button.setObjectName('sourceSegment')
            button.setCheckable(True); button.setIcon(icon(glyph)); button.setIconSize(QSize(14, 14))
            button.setFixedHeight(26)
            self.group.addButton(button, index); self.buttons.append(button); row.addWidget(button)
        self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self.setCurrentIndex)
        self.update_size()

    def update_size(self,compact=False,max_width=None):
        """r3: with max_width the switch follows its card's width (never overflows)."""
        needed=[]
        for button in self.buttons:
            button.ensurePolished();button.setToolTip(button.text())
            needed.append(button.fontMetrics().horizontalAdvance(button.text())+button.iconSize().width()+30)
        if max_width:
            for button,width in zip(self.buttons,needed):
                button.setMinimumWidth(0);button.setMaximumWidth(16777215)
                button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            self.setMinimumWidth(0);self.setMaximumWidth(16777215)
            self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            return
        for button,width in zip(self.buttons,needed):button.setFixedWidth(width)
        self.setFixedWidth(sum(button.width() for button in self.buttons) + 6)

    def currentIndex(self): return self._index
    def currentData(self): return ('url', 'local')[self._index]
    def count(self): return 2
    def itemData(self, index): return ('url', 'local')[index]
    def itemText(self, index): return self.buttons[index].text()
    def currentText(self): return self.buttons[self._index].text()
    def findData(self, value): return ('url', 'local').index(value) if value in ('url', 'local') else -1

    def setCurrentIndex(self, index):
        if index not in (0, 1): return
        self.buttons[index].setChecked(True)
        if index != self._index:
            self._index = index
            self.currentIndexChanged.emit(index)
