"""Native combo boxes with a bounded list popup, shared by all pages."""
from .theme import C, qss
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QComboBox, QListView, QStyledItemDelegate, QAbstractItemView


class OptionDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        hint = super().sizeHint(option, index)
        return QSize(hint.width(), max(32, option.fontMetrics.height() + 12))


class ComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        view = QListView(self)
        view.setUniformItemSizes(True)
        view.setItemDelegate(OptionDelegate(view))
        view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerItem)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        view.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setView(view)
        self.setMaxVisibleItems(12)
        # Disable the menu-style popup which centers the selected item with
        # scroll arrows and can collapse to one visible entry under this QSS.
        self.setStyleSheet(qss('QComboBox { combobox-popup: 0; }'))

