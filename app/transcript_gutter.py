"""v1.0.4 (redesign): the transcript shows time and speaker in a left column (gutter).

Presentation only. The document text is unchanged - the inline headers that the
"Locutores" / "Timecodes" toggles put in the text stay there (copy, export, search,
selection and every offset keep working), but they are drawn almost invisibly and the
same information is painted in the gutter, next to the first line of each speech.
"""
from PySide6.QtCore import Qt, QEvent, QRect, QRectF, QSize, QMimeData
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPalette, QTextCursor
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
        y = event.position().y(); row = self.editor.row_at(y)
        if row and row.get('name') and self.editor.pick_speaker and self.editor.on_name(row, y):
            # c036 (canvas "Transcrição v2"): a click on the speaker's name changes the speaker of that speech
            self.editor.pick_speaker(row, event.globalPosition().toPoint()); return
        if row and self.editor.select_group: self.editor.select_group(row['group_ids'])

    def mouseMoveEvent(self, event):
        y = event.position().y(); row = self.editor.row_at(y)
        on = bool(row and row.get('name') and self.editor.pick_speaker and self.editor.on_name(row, y))
        self.setToolTip('Trocar o locutor desta fala' if on else 'Selecionar a fala inteira')


class TranscriptEdit(QPlainTextEdit):
    """QPlainTextEdit with a time/speaker gutter. `rows` is set by render_review."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows = []; self.select_group = None; self.copy_prefix = None; self.pick_speaker = None
        self.gutter = Gutter(self); self.gutter.setMouseTracking(True)
        self.setViewportMargins(GUTTER, 0, 0, 0)
        self.updateRequest.connect(self._scrolled)
        self.selectionChanged.connect(self.gutter.update)   # c046: the speeches under the selection are marked in the gutter

    def event(self, event):
        """c046: selected letters keep their own colour (HighlightedText without a brush). Otherwise the selection
        repaints the hidden time/speaker headers in white and they show up, tiny, in the middle of the text. The style
        sheet ('selection-color: none') and this palette both say so; the style re-polishes, so it is kept here."""
        result = super().event(event)
        if event.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange, QEvent.Type.PaletteChange) and not getattr(self, '_keeping', False):
            palette = self.palette()
            if palette.brush(QPalette.ColorRole.HighlightedText).style() != Qt.BrushStyle.NoBrush:
                self._keeping = True
                palette.setBrush(QPalette.ColorGroup.All, QPalette.ColorRole.HighlightedText, QBrush(Qt.BrushStyle.NoBrush))
                self.setPalette(palette); self._keeping = False
        return result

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

    def _top_end(self):
        """Where the last block ends (for the bar of the last speech)."""
        block = self.document().lastBlock()
        if not block.isValid(): return None
        g = self.blockBoundingGeometry(block).translated(self.contentOffset())
        return g.bottom() + self.viewport().y() - self.contentsRect().top()

    def row_at(self, y):
        best = None
        for row in self.rows:
            top = self._top(row['position'])
            if top is None: continue
            if top - 4 <= y: best = row
            else: break
        return best

    def on_name(self, row, y):
        top = self._top(row['position']); line = self.fontMetrics().height()
        return top is not None and top + line - 2 <= y <= top + 2 * line + 2

    def paint_gutter(self, event):
        from .theme import T
        painter = QPainter(self.gutter); painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        base = QFont(self.font()); line = self.fontMetrics().height()
        mono = QFont(base); mono.setFamilies(['JetBrains Mono', 'SF Mono', 'Menlo', 'Consolas', 'monospace']); mono.setPixelSize(12)
        bold = QFont(base); bold.setPixelSize(12); bold.setWeight(QFont.Weight.DemiBold)
        height = self.gutter.height(); left = 14; width = GUTTER - left - 8
        cursor = self.textCursor(); chosen = cursor.hasSelection()
        a, b = (cursor.selectionStart(), cursor.selectionEnd()) if chosen else (0, 0)
        blue = QColor('#62C5E8')
        for n, row in enumerate(self.rows):
            top = self._top(row['position'])
            if top is None or top > height: continue
            after = self.rows[n + 1]['position'] if n + 1 < len(self.rows) else self.document().characterCount()
            # c046 (canvas "Transcrição · seleção", approved 02/12): a speech the selection touches gets a blue bar
            marked = chosen and a < after and b > row['position']
            if marked:
                below = self._top(after) if n + 1 < len(self.rows) else None
                bottom = (below - 6) if below is not None else (self._top_end() if self._top_end() is not None else top + line * 2)
                painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(blue)
                painter.drawRoundedRect(QRectF(0, top + 2, 3, max(line, bottom - top - 2)), 1.5, 1.5)
            if top + line * 2 < 0 and not marked: continue
            painter.setFont(mono); painter.setPen(blue if marked else QColor(T('text_ter')))
            painter.drawText(QRectF(left, top + 1, width, line), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, row['time'])
            if row.get('name'):
                painter.setFont(bold); painter.setPen(QColor(row['color']))
                text = painter.fontMetrics().elidedText(row['name'] + (' ▾' if self.pick_speaker else ''), Qt.TextElideMode.ElideRight, width)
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
