from .theme import C, qss
from .i18n import tr, message
"""Local verified-download history. Navigation never owns or stops the worker."""
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget, QMessageBox
from .presentation import human_bytes
from .visuals import ElideLabel, ThumbnailBox, icon


class HistoryPage(QWidget):
    def __init__(self, window):
        super().__init__(); self.window=window; self.loaded=0; self.rows={}; self.kind=None; self.setObjectName('mainPage')
        from .interface import page_header, compact
        layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        self.clear_button=QPushButton(tr('Limpar histórico'));self.clear_button.setIcon(icon('trash'))
        self.clear_button.clicked.connect(self.clear_history); compact(self.clear_button,28)
        # v1.0.5: filter Todos / Vídeos / Áudios / Imagens (images saved by the Imagens page)
        from PySide6.QtWidgets import QButtonGroup
        self.filter_group=QButtonGroup(self); self.filter_buttons={}; filters=[]
        for key,title in ((None,tr('Todos')),('video',tr('Vídeos')),('audio',tr('Áudios')),('image',tr('Imagens'))):
            item=compact(QPushButton(title),24); item.setObjectName('queueFilter'); item.setCheckable(True); item.setChecked(key is None)
            item.clicked.connect(lambda checked=False,value=key:self.set_kind(value))
            self.filter_group.addButton(item); self.filter_buttons[key]=item; filters.append(item)
        self.header=page_header(tr('Histórico'),self.clear_button); layout.addWidget(self.header)
        for item in filters: self.header.extra.addWidget(item)
        self.header.extra.insertSpacing(0,12); self.header.extra.addStretch(1)
        content=QVBoxLayout(); content.setContentsMargins(24,14,24,16); content.setSpacing(8); layout.addLayout(content,1)
        self.caption=QLabel(); self.caption.setWordWrap(True); self.caption.setObjectName('muted'); content.addWidget(self.caption)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True)
        self.body=QWidget(); self.items=QVBoxLayout(self.body); self.items.setContentsMargins(0,4,0,0); self.items.setSpacing(0)
        self.scroll.setWidget(self.body); content.addWidget(self.scroll,1)
        self.more=QPushButton(tr('Carregar mais')); self.more.clicked.connect(self.append_page); compact(self.more,28); content.addWidget(self.more,0,Qt.AlignmentFlag.AlignHCenter)
        self.refresh()

    def set_kind(self, kind):
        self.kind=kind if kind in ('video','audio','image') else None
        for key,item in self.filter_buttons.items(): item.setChecked(key==self.kind)
        self.refresh()

    def refresh(self):
        while self.items.count():
            item=self.items.takeAt(0)
            if item.widget(): item.widget().hide(); item.widget().deleteLater()
        self.loaded=0; self.rows={}
        count=self.window.store.history_count(self.kind)
        self.clear_button.setEnabled(self.window.store.history_count()>0)
        self.caption.setText(tr('{count} download registrado · Apenas arquivos concluídos e verificados.' if count==1 else '{count} downloads registrados · Apenas arquivos concluídos e verificados.').format(count=count))
        if self.kind=='image': self.caption.setText(tr('{count} imagem salva · Apenas arquivos verificados.' if count==1 else '{count} imagens salvas · Apenas arquivos verificados.').format(count=count))
        if not count:
            empty=QLabel(tr('Seu histórico começa aqui.\nOs próximos downloads concluídos aparecerão nesta página.') if self.kind is None else
                         tr('Nenhuma imagem salva ainda.\nAs imagens baixadas na tela Imagens aparecerão aqui.') if self.kind=='image' else
                         tr('Nenhum item deste tipo no histórico.'))
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.setObjectName('muted')
            self.items.addWidget(empty,1); self.more.hide()
        else: self.append_page()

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

    def append_page(self):
        if self.items.count() and self.items.itemAt(self.items.count()-1).spacerItem(): self.items.takeAt(self.items.count()-1)
        records=self.window.store.history(50,self.loaded,self.kind)
        for record in records: self.items.addWidget(self.make_row(record))
        self.loaded+=len(records); self.items.addStretch(1)
        self.more.setVisible(self.loaded<self.window.store.history_count(self.kind))

    def make_row(self, record):
        row=QFrame(); row.setObjectName('historyItem')
        box=QHBoxLayout(row); box.setContentsMargins(4,10,4,10); box.setSpacing(14)
        image=ThumbnailBox(80,45); is_image=record.get('content_type')=='image'
        if is_image: image.set_image(local_preview(record['path'],160))  # v1.0.5: the saved picture itself
        else: image.set_image(self.window.thumbnails.cached(record.get('thumbnail_url')));self.window.thumbnails.load(record.get('thumbnail_url'),image.set_image)
        box.addWidget(image)
        text=QVBoxLayout(); text.setSpacing(2)
        title=ElideLabel(record['title']); title.setProperty('i18n_verbatim',True); title.setObjectName('queueTitle'); title.setToolTip(record['title']); title.setMinimumHeight(18)
        text.addWidget(title)
        try: date=datetime.fromisoformat(record['completed_at']).astimezone().strftime('%d/%m/%Y %H:%M')
        except ValueError: date=record['completed_at']
        meta=QLabel(f"{message(record['platform'])} · {date}"); meta.setObjectName('muted'); meta.setWordWrap(False)
        resolution=f"{record['resolution']}p" if record.get('resolution') else tr('Áudio') if record['content_type']=='audio' else tr('Resolução não informada')
        if is_image: resolution=image_dimensions(record['path']) or tr('Imagem')
        info=QLabel(f"{record['format'].upper()} · {resolution} · {human_bytes(record['size_bytes'])}")
        if record.get('partial_json'):
            import json
            from .partial_download import label
            info.setText(info.text()+' · '+label(json.loads(record['partial_json'])['clip']))
        info.setObjectName('muted'); info.setToolTip(message(record['path']))
        line=QHBoxLayout(); line.setSpacing(0); info.setText(meta.text()+' · '+info.text()); line.addWidget(info,1); text.addLayout(line)
        meta.hide()
        box.addLayout(text,1)
        actions=QVBoxLayout(); actions.setAlignment(Qt.AlignmentFlag.AlignVCenter); buttons=QHBoxLayout(); buttons.setSpacing(2)
        file_exists=Path(record['path']).is_file()
        controls={}
        for key,label,callback in (
                ('file',tr('Abrir arquivo'),self.window.open_history_file),
                ('folder',tr('Abrir pasta'),self.window.open_history_folder),
                ('repeat',tr('Baixar novamente'),self.window.redownload_image if is_image and hasattr(self.window,'redownload_image') else self.window.redownload_history),
                ('trash',tr('Remover do histórico'),self.window.remove_history)):
            button=QPushButton(); button.setIcon(icon('redownload' if key=='repeat' else key)); button.setIconSize(QSize(15,15))
            button.setObjectName('historyAction'); button.setFixedSize(28,28)
            button.setAccessibleName(label); button.setToolTip(message(label))
            button.clicked.connect(lambda checked=False, item=record, fn=callback: fn(item))
            if key in ('file','folder'): button.setEnabled(file_exists)
            if key=='repeat': button.setEnabled((is_image or not self.window.busy()) and bool(record['source_url']))
            if key=='trash': buttons.addSpacing(8)
            controls[key]=button; buttons.addWidget(button)
        actions.addLayout(buttons)
        if not file_exists:
            missing=QLabel(tr('Arquivo movido ou excluído')); missing.setObjectName('muted')
            missing.setStyleSheet(qss('color:#d2a49c;font-size:11px;')); actions.addWidget(missing)
        box.addLayout(actions)
        self.rows[record['id']]={'widget':row,**controls}
        return row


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
