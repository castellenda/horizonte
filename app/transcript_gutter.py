"""v1.0.4 (redesign): the transcript shows time and speaker in a left column (gutter).

Presentation only. The document text is unchanged - the inline headers that the
"Locutores" / "Timecodes" toggles put in the text stay there (copy, export, search,
selection and every offset keep working), but they are drawn almost invisibly and the
same information is painted in the gutter, next to the first line of each speech.
"""
from PySide6.QtCore import Qt, QRect, QRectF, QSize, QMimeData
from PySide6.QtGui import QColor, QFont, QPainter, QTextCursor
from PySide6.QtWidgets import QPlainTextEdit, QWidget

GUTTER = 120


class Gutter(QWidget):
    def __init__(self, editor):
        super().__init__(editor); self.editor = editor
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip('Selecionar a fala inteira')

    def sizeHint(self): return QSize(GUTTER, 0)
    def paintEvent(self, event): self.editor.paint_gutter(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton: return
        row = self.editor.row_at(event.position().y())
        if row and self.editor.select_group: self.editor.select_group(row['group_ids'])


class TranscriptEdit(QPlainTextEdit):
    """QPlainTextEdit with a time/speaker gutter. `rows` is set by render_review."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows = []; self.select_group = None; self.copy_prefix = None
        self.gutter = Gutter(self)
        self.setViewportMargins(GUTTER, 0, 0, 0)
        self.updateRequest.connect(self._scrolled)

    def set_rows(self, rows):
        self.rows = list(rows); self.gutter.update()

    def _scrolled(self, rect, dy):
        if dy: self.gutter.scroll(0, dy)
        else: self.gutter.update(0, rect.y(), self.gutter.width(), rect.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        area = self.contentsRect()
        self.gutter.setGeometry(QRect(area.left(), area.top(), GUTTER, area.height()))

    def _top(self, position):
        block = self.document().findBlock(position)
        if not block.isValid(): return None
        return self.blockBoundingGeometry(block).translated(self.contentOffset()).top() + self.viewport().y() - self.contentsRect().top()

    def row_at(self, y):
        best = None
        for row in self.rows:
            top = self._top(row['position'])
            if top is None: continue
            if top - 4 <= y: best = row
            else: break
        return best

    def paint_gutter(self, event):
        from .theme import T
        painter = QPainter(self.gutter); painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        base = QFont(self.font()); line = self.fontMetrics().height()
        mono = QFont(base); mono.setFamilies(['JetBrains Mono', 'SF Mono', 'Menlo', 'Consolas', 'monospace']); mono.setPixelSize(12)
        bold = QFont(base); bold.setPixelSize(12); bold.setWeight(QFont.Weight.DemiBold)
        height = self.gutter.height(); left = 14; width = GUTTER - left - 8
        for row in self.rows:
            top = self._top(row['position'])
            if top is None or top > height: continue
            if top + line * 2 < 0: continue
            painter.setFont(mono); painter.setPen(QColor(T('text_ter')))
            painter.drawText(QRectF(left, top + 1, width, line), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, row['time'])
            if row.get('name'):
                painter.setFont(bold); painter.setPen(QColor(row['color']))
                text = painter.fontMetrics().elidedText(row['name'], Qt.TextElideMode.ElideRight, width)
                painter.drawText(QRectF(left, top + line, width, line), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        painter.setPen(QColor(T('separator'))); painter.drawLine(GUTTER - 1, 0, GUTTER - 1, height)

    def createMimeDataFromSelection(self):
        """Copy follows the Locutores/Timecodes toggles also for a partial selection:
        the hidden header of the first speech is prefixed when the selection starts after it."""
        data = super().createMimeDataFromSelection()
        try:
            prefix = self.copy_prefix(self.textCursor()) if self.copy_prefix else ''
        except Exception:
            prefix = ''
        if prefix:
            text = prefix + data.text(); data = QMimeData(); data.setText(text)
        return data
