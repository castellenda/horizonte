from .theme import C, qss, T
from .i18n import tr, message
"""Local verified-download history. Navigation never owns or stops the worker.

v1.0.6: a gallery (canvas "Janela única", aba Histórico): everything saved, grouped by day, as
cards (picture 16:9 with the kind, a "novo" mark for what arrived since the last visit, title,
details, Mostrar na pasta and a menu with the other actions). Search by title or channel and the
filters Tudo · Vídeos · Imagens · Áudios · Transcrições. The same actions as before (open, folder,
download again, remove) and the same records; nothing is scanned from disk."""
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from PySide6.QtCore import Qt, QSize, QRectF, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget, QMessageBox)
from .presentation import human_bytes
from .visuals import ElideLabel, ThumbnailBox, icon

PAGE = 60
MONTHS = ('janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro')
WEEKDAYS = ('segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo')


def when(record):
    try: return datetime.fromisoformat(str(record['completed_at'])).astimezone()
    except (TypeError, ValueError): return None


def day_label(day, today=None):
    today = today or date.today()
    if day is None: return tr('Sem data')
    if day == today: return tr('Hoje')
    if day == today - timedelta(days=1): return tr('Ontem')
    text = tr('{w}, {d} de {m}').format(w=tr(WEEKDAYS[day.weekday()]), d=day.day, m=tr(MONTHS[day.month - 1]))
    return text if day.year == today.year else text + f' {day.year}'


def kind_label(record):
    kind = record.get('content_type')
    return {'audio': tr('Áudio'), 'image': tr('Imagem'), 'transcription': tr('Transcrição')}.get(kind, tr('Vídeo'))


class TwoLineTitle(ElideLabel):
    """The title in two lines at most, the second one elided (canvas: -webkit-line-clamp: 2)."""
    def __init__(self, text=''):
        super().__init__(text); self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    def sizeHint(self): return QSize(100, self.fontMetrics().lineSpacing() * 2 + 2)
    def minimumSizeHint(self): return QSize(0, self.fontMetrics().lineSpacing() * 2 + 2)
    def paintEvent(self, event):
        p = QPainter(self); p.setFont(self.font()); p.setPen(self.palette().windowText().color())
        metrics = self.fontMetrics(); width = max(1, self.contentsRect().width()); words = self.text().split(' ')
        first = ''
        for index, word in enumerate(words):
            trial = (first + ' ' + word).strip()
            if metrics.horizontalAdvance(trial) > width:
                rest = ' '.join(words[index:]) if first else ''
                if not first:  # one very long word
                    first = metrics.elidedText(self.text(), Qt.TextElideMode.ElideRight, width); rest = ''
                break
            first = trial
        else: rest = ''
        y = self.contentsRect().top() + metrics.ascent()
        p.drawText(self.contentsRect().left(), y, first)
        if rest: p.drawText(self.contentsRect().left(), y + metrics.lineSpacing(), metrics.elidedText(rest, Qt.TextElideMode.ElideRight, width))


class Poster(QWidget):
    """16:9 picture with the kind (bottom left) and the "novo" mark (top right)."""
    clicked = None
    def __init__(self, record, callback):
        super().__init__(); self.record = record; self.callback = callback; self.pixmap = QPixmap(); self.fresh = False
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(tr('Abrir arquivo')); self.setMinimumHeight(90)
    def set_image(self, pixmap): self.pixmap = pixmap if pixmap is not None else QPixmap(); self.update()
    def hasHeightForWidth(self): return True
    def heightForWidth(self, width): return int(width * 9 / 16)
    def resizeEvent(self, event):
        super().resizeEvent(event)
        height = self.heightForWidth(self.width())
        if self.height() != height: self.setFixedHeight(height)
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()): self.callback()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath(); path.addRoundedRect(QRectF(self.rect()), 12, 12); p.setClipPath(path)
        p.fillRect(self.rect(), QColor(T('thumb')))
        if not self.pixmap.isNull():
            scaled = self.pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap((self.width() - scaled.width()) // 2, (self.height() - scaled.height()) // 2, scaled)
        else:
            glyph = {'audio': 'audio', 'image': 'image', 'transcription': 'waveform'}.get(self.record.get('content_type'), 'download')
            size = min(40, self.height() // 3); icon(glyph, color=T('text_ter')).paint(p, (self.width() - size) // 2, (self.height() - size) // 2, size, size)
        font = self.font(); font.setPixelSize(11); font.setBold(True); p.setFont(font); metrics = p.fontMetrics()
        label = kind_label(self.record); rect = QRectF(8, self.height() - 8 - 19, metrics.horizontalAdvance(label) + 14, 19)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 166)); p.drawRoundedRect(rect, 5, 5)
        p.setPen(QColor('#ffffff')); p.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
        if self.fresh:
            text = tr('novo'); rect = QRectF(self.width() - 8 - metrics.horizontalAdvance(text) - 16, 8, metrics.horizontalAdvance(text) + 16, 20)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(T('accent'))); p.drawRoundedRect(rect, 10, 10)
            p.setPen(QColor(T('on_accent'))); p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


class HistoryPage(QWidget):
    FILTERS = ((None, 'Tudo'), ('video', 'Vídeos'), ('image', 'Imagens'), ('audio', 'Áudios'), ('transcription', 'Transcrições'))

    def __init__(self, window):
        super().__init__(); self.window=window; self.loaded=0; self.rows={}; self.kind=None; self.query=''; self.setObjectName('mainPage')
        self.seen_at = None; self.cards = []
        from .interface import compact
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); outer.addWidget(self.scroll)
        holder=QWidget(); holder.setObjectName('mainPage'); self.scroll.setWidget(holder)
        centre=QHBoxLayout(holder); centre.setContentsMargins(0,0,0,0); centre.addStretch(1)
        self.body=QWidget(); self.body.setMaximumWidth(1120); self.body.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        centre.addWidget(self.body,100); centre.addStretch(1)
        content=self.content=QVBoxLayout(self.body); content.setContentsMargins(32,20,32,40); content.setSpacing(18)

        head=QHBoxLayout(); head.setSpacing(12)
        title=QLabel(tr('Histórico')); title.setObjectName('pageTitleLarge'); head.addWidget(title)
        self.caption=QLabel(); self.caption.setObjectName('replyMuted'); self.caption.setWordWrap(False); head.addWidget(self.caption)
        head.addStretch(1)
        self.search=QLineEdit(); self.search.setObjectName('historySearch'); self.search.setPlaceholderText(tr('Buscar por título ou canal'))
        self.search.setAccessibleName(tr('Buscar no histórico')); self.search.setClearButtonEnabled(True); self.search.setFixedHeight(38)
        self.search.setMaximumWidth(320); self.search.setMinimumWidth(240); self.search.addAction(icon('search'),QLineEdit.ActionPosition.LeadingPosition)
        self.search_timer=QTimer(self); self.search_timer.setSingleShot(True); self.search_timer.setInterval(220)
        self.search_timer.timeout.connect(self.apply_search); self.search.textChanged.connect(lambda *_: self.search_timer.start())
        head.addWidget(self.search,1)
        self.clear_button=QPushButton(tr('Limpar histórico'));self.clear_button.setIcon(icon('trash'))
        self.clear_button.clicked.connect(self.clear_history); self.clear_button.setObjectName('pillSmall'); self.clear_button.setFixedHeight(34)
        self.clear_button.setCursor(Qt.CursorShape.PointingHandCursor); head.addWidget(self.clear_button)
        content.addLayout(head)

        from PySide6.QtWidgets import QButtonGroup
        self.filter_group=QButtonGroup(self); self.filter_buttons={}
        filters=QHBoxLayout(); filters.setSpacing(8)
        for key,title_text in self.FILTERS:
            item=QPushButton(tr(title_text)); item.setObjectName('filterPill'); item.setCheckable(True); item.setChecked(key is None)
            item.setFixedHeight(32); item.setCursor(Qt.CursorShape.PointingHandCursor)
            item.clicked.connect(lambda checked=False,value=key:self.set_kind(value))
            self.filter_group.addButton(item); self.filter_buttons[key]=item; filters.addWidget(item)
        filters.addStretch(1); content.addLayout(filters)

        self.items=QVBoxLayout(); self.items.setContentsMargins(0,0,0,0); self.items.setSpacing(22); content.addLayout(self.items)
        self.more=QPushButton(tr('Carregar mais')); self.more.clicked.connect(self.append_page); self.more.setObjectName('pillSmall'); self.more.setFixedHeight(34)
        content.addWidget(self.more,0,Qt.AlignmentFlag.AlignHCenter); content.addStretch(1)
        self.groups={}; self.columns=4
        self.refresh()

    # ------------------------------------------------------------------ data
    def set_kind(self, kind):
        self.kind=kind if kind in ('video','audio','image','transcription') else None
        for key,item in self.filter_buttons.items(): item.setChecked(key==self.kind)
        self.refresh()

    def apply_search(self):
        value=self.search.text().strip()
        if value!=self.query: self.query=value; self.refresh()

    def fetch(self, limit, offset):
        store=self.window.store
        if not self.query: return store.history(limit,offset,self.kind)
        # search: title or channel, case-insensitive, accents as typed
        needle=self.query.casefold(); found=[]; position=0
        while len(found)<offset+limit:
            chunk=store.history(500,position,self.kind)
            if not chunk: break
            position+=len(chunk)
            found+=[r for r in chunk if needle in str(r.get('title') or '').casefold() or needle in str(r.get('author') or '').casefold()
                    or needle in str(r.get('platform') or '').casefold()]
        return found[offset:offset+limit]

    def total(self):
        if not self.query: return self.window.store.history_count(self.kind)
        return len(self.fetch(100000,0))

    def mark_seen(self):
        """Called when the page is opened: the "novo" marks are what arrived since the last visit."""
        store=self.window.store
        self.seen_at=store.get('history_seen_at','') or None
        store.set('history_seen_at',datetime.now(timezone.utc).isoformat(timespec='microseconds'))

    def refresh(self):
        while self.items.count():
            item=self.items.takeAt(0)
            if item.widget(): item.widget().hide(); item.widget().deleteLater()
        self.loaded=0; self.rows={}; self.groups={}; self.cards=[]
        count=self.total()
        self.clear_button.setEnabled(self.window.store.history_count()>0)
        if self.kind=='image': text=tr('{count} imagem salva · Apenas arquivos verificados.' if count==1 else '{count} imagens salvas · Apenas arquivos verificados.')
        else: text=tr('{count} download registrado · Apenas arquivos concluídos e verificados.' if count==1 else '{count} downloads registrados · Apenas arquivos concluídos e verificados.')
        self.caption.setText(text.format(count=count)); self.caption.setToolTip(self.caption.text())
        if not count:
            empty=QLabel(tr('Nada encontrado para “{q}”.').format(q=self.query) if self.query else
                         tr('Seu histórico começa aqui.\nOs próximos downloads concluídos aparecerão nesta página.') if self.kind is None else
                         tr('Nenhuma imagem salva ainda.\nAs imagens baixadas na tela Imagens aparecerão aqui.') if self.kind=='image' else
                         tr('Nenhum item deste tipo no histórico.'))
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.setObjectName('replyMuted'); empty.setMinimumHeight(220)
            self.items.addWidget(empty); self.more.hide()
        else: self.append_page()

    def append_page(self):
        records=self.fetch(PAGE,self.loaded)
        for record in records:
            moment=when(record); day=moment.date() if moment else None
            group=self.groups.get(day)
            if group is None: group=self.groups[day]=self.make_group(day_label(day))
            card=self.make_row(record); group['cards'].append(card); self.cards.append(card)
        self.loaded+=len(records); self.place_cards()
        self.more.setVisible(self.loaded<self.total())

    def make_group(self, label):
        section=QWidget(); box=QVBoxLayout(section); box.setContentsMargins(0,0,0,0); box.setSpacing(10)
        title=QLabel(label.upper()); title.setObjectName('capsLabel'); box.addWidget(title)
        grid=QGridLayout(); grid.setHorizontalSpacing(16); grid.setVerticalSpacing(18); box.addLayout(grid)
        self.items.addWidget(section); section.setAccessibleName(label)
        return {'widget':section,'grid':grid,'cards':[]}

    def place_cards(self):
        width=self.body.width() or self.width() or 1000
        columns=max(1,min(4,(width-64+16)//232)); self.columns=columns
        card=max(160,int((width-64-16*(columns-1))/columns))   # same width in every day
        for group in self.groups.values():
            grid=group['grid']
            for item in group['cards']: grid.removeWidget(item)
            for index,item in enumerate(group['cards']): item.setFixedWidth(card); grid.addWidget(item,index//columns,index%columns,Qt.AlignmentFlag.AlignTop|Qt.AlignmentFlag.AlignLeft)
            for column in range(5): grid.setColumnStretch(column,1 if column==4 else 0)

    def retheme(self):
        if self.isVisible(): self.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width=self.body.width() or self.width(); columns=max(1,min(4,(width-64+16)//232))
        self.place_cards()

    def showEvent(self, event):
        super().showEvent(event); QTimer.singleShot(0,self.place_cards)

    def clear_history(self):
        if not self.window.store.history_count():return
        if QMessageBox.question(self,tr('Limpar histórico'),
                tr('Remover todos os registros do histórico? Os arquivos baixados serão mantidos.')) != QMessageBox.StandardButton.Yes:return
        try:
            self.window.store.clear_history()
        except Exception as exc:
            QMessageBox.warning(self,tr('Limpar histórico'),str(exc));return
        self.window.current_history_id=None
        self.refresh()
        self.window.download_queue.refresh()
        self.window.sync_operation_view()

    # ------------------------------------------------------------------ one card
    def make_row(self, record):
        card=QFrame(); card.setObjectName('historyCard'); box=QVBoxLayout(card); box.setContentsMargins(0,0,0,0); box.setSpacing(8)
        is_image=record.get('content_type')=='image'; is_text=record.get('content_type')=='transcription'
        file_exists=Path(record['path']).is_file()
        controls={}
        poster=Poster(record,lambda: controls['file'].isEnabled() and controls['file'].click()); box.addWidget(poster)
        if is_image: poster.set_image(local_preview(record['path'],480))
        elif record.get('thumbnail_url'):
            poster.set_image(self.window.thumbnails.cached(record.get('thumbnail_url'))); self.window.thumbnails.load(record.get('thumbnail_url'),poster.set_image)
        poster.fresh=bool(self.seen_at and str(record.get('completed_at') or '')>self.seen_at)
        title=TwoLineTitle(record['title']); title.setProperty('i18n_verbatim',True); title.setObjectName('tileTitle'); title.setToolTip(record['title'])
        box.addWidget(title)
        line=QHBoxLayout(); line.setSpacing(2)
        info=ElideLabel(self.meta(record,file_exists)); info.setObjectName('replyMuted'); info.setToolTip(message(record['path'])); info.setProperty('i18n_verbatim',True)
        line.addWidget(info,1)
        for key,label,callback in (
                ('file',tr('Abrir arquivo'),self.window.open_history_file),
                ('folder',tr('Mostrar na pasta'),self.window.open_history_folder),
                ('repeat',tr('Baixar novamente'),self.window.redownload_image if is_image and hasattr(self.window,'redownload_image') else self.window.redownload_history),
                ('trash',tr('Remover do histórico'),self.window.remove_history)):
            button=QPushButton(); button.setIcon(icon('redownload' if key=='repeat' else key)); button.setIconSize(QSize(15,15))
            button.setObjectName('historyAction'); button.setFixedSize(30,30); button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setAccessibleName(label); button.setToolTip(message(label))
            button.clicked.connect(lambda checked=False, item=record, fn=callback: fn(item))
            if key in ('file','folder'): button.setEnabled(file_exists)
            if key=='repeat': button.setEnabled(not is_text and (is_image or not self.window.busy()) and bool(record['source_url']))
            controls[key]=button
            if key=='folder': line.addWidget(button)
            else: button.setParent(card); button.hide()   # in the "…" menu
        more=QPushButton(); more.setObjectName('historyAction'); more.setFixedSize(30,30); more.setIcon(icon('more')); more.setIconSize(QSize(15,15))
        more.setAccessibleName(tr('Mais opções')); more.setToolTip(tr('Mais opções')); more.setCursor(Qt.CursorShape.PointingHandCursor)
        more.clicked.connect(lambda checked=False: self.menu(controls,more)); line.addWidget(more)
        box.addLayout(line)
        self.rows[record['id']]={'widget':card,'poster':poster,'more':more,**controls}
        return card

    def meta(self, record, file_exists=True):
        if not file_exists: return tr('Arquivo movido ou excluído')
        moment=when(record); bits=[]
        if record.get('content_type')=='image': bits.append(image_dimensions(record['path']) or tr('Imagem'))
        elif record.get('content_type')=='audio': bits.append((record.get('format') or '').upper())
        elif record.get('content_type')=='transcription': bits.append((record.get('format') or 'txt').upper())
        else:
            if record.get('resolution'): bits.append(f"{record['resolution']}p")
            bits.append((record.get('format') or '').upper())
        if record.get('partial_json'):
            import json
            from .partial_download import label
            try: bits.append(label(json.loads(record['partial_json'])['clip']))
            except (ValueError, KeyError, TypeError): pass
        if record.get('size_bytes'): bits.append(human_bytes(record['size_bytes']))
        if record.get('author'): bits.insert(0,record['author'])
        elif record.get('platform'): bits.insert(0,message(record['platform']))
        if moment: bits.append(moment.strftime('%H:%M'))
        return ' · '.join(b for b in bits if b)

    def menu(self, controls, anchor):
        menu=QMenu(self)
        for key in ('file','folder','repeat','trash'):
            button=controls[key]
            if key=='trash': menu.addSeparator()
            action=menu.addAction(button.accessibleName(),button.click); action.setEnabled(button.isEnabled())
        menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))


def image_dimensions(path):
    """v1.0.5: '1280×720' read from the image header (no full decode)."""
    from PySide6.QtGui import QImageReader
    size=QImageReader(str(path)).size()
    return f'{size.width()}×{size.height()}' if size.isValid() else ''


def local_preview(path, longest=160):
    from PySide6.QtGui import QImageReader, QPixmap
    reader=QImageReader(str(path)); size=reader.size()
    if not size.isValid(): return QPixmap()
    reader.setScaledSize(size.scaled(QSize(longest,longest),Qt.AspectRatioMode.KeepAspectRatio))
    image=reader.read()
    return QPixmap.fromImage(image) if not image.isNull() else QPixmap()
