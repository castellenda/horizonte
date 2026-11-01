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
        super().__init__(); self.window=window; self.loaded=0; self.rows={}; self.setObjectName('mainPage')
        from .interface import page_header, compact
        layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        self.clear_button=QPushButton(tr('Limpar histórico'));self.clear_button.setIcon(icon('trash'))
        self.clear_button.clicked.connect(self.clear_history); compact(self.clear_button,28)
        self.header=page_header(tr('Histórico'),self.clear_button); layout.addWidget(self.header)
        content=QVBoxLayout(); content.setContentsMargins(24,14,24,16); content.setSpacing(8); layout.addLayout(content,1)
        self.caption=QLabel(); self.caption.setWordWrap(True); self.caption.setObjectName('muted'); content.addWidget(self.caption)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True)
        self.body=QWidget(); self.items=QVBoxLayout(self.body); self.items.setContentsMargins(0,4,0,0); self.items.setSpacing(0)
        self.scroll.setWidget(self.body); content.addWidget(self.scroll,1)
        self.more=QPushButton(tr('Carregar mais')); self.more.clicked.connect(self.append_page); compact(self.more,28); content.addWidget(self.more,0,Qt.AlignmentFlag.AlignHCenter)
        self.refresh()

    def refresh(self):
        while self.items.count():
            item=self.items.takeAt(0)
            if item.widget(): item.widget().hide(); item.widget().deleteLater()
        self.loaded=0; self.rows={}
        count=self.window.store.history_count()
        self.clear_button.setEnabled(count>0)
        self.caption.setText(tr('{count} download registrado · Apenas arquivos concluídos e verificados.' if count==1 else '{count} downloads registrados · Apenas arquivos concluídos e verificados.').format(count=count))
        if not count:
            empty=QLabel(tr('Seu histórico começa aqui.\nOs próximos downloads concluídos aparecerão nesta página.'))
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
        records=self.window.store.history(50,self.loaded)
        for record in records: self.items.addWidget(self.make_row(record))
        self.loaded+=len(records); self.items.addStretch(1)
        self.more.setVisible(self.loaded<self.window.store.history_count())

    def make_row(self, record):
        row=QFrame(); row.setObjectName('historyItem')
        box=QHBoxLayout(row); box.setContentsMargins(4,10,4,10); box.setSpacing(14)
        image=ThumbnailBox(80,45); image.set_image(self.window.thumbnails.cached(record.get('thumbnail_url')));self.window.thumbnails.load(record.get('thumbnail_url'),image.set_image)
        box.addWidget(image)
        text=QVBoxLayout(); text.setSpacing(2)
        title=ElideLabel(record['title']); title.setProperty('i18n_verbatim',True); title.setObjectName('queueTitle'); title.setToolTip(record['title']); title.setMinimumHeight(18)
        text.addWidget(title)
        try: date=datetime.fromisoformat(record['completed_at']).astimezone().strftime('%d/%m/%Y %H:%M')
        except ValueError: date=record['completed_at']
        meta=QLabel(f"{message(record['platform'])} · {date}"); meta.setObjectName('muted'); meta.setWordWrap(False)
        resolution=f"{record['resolution']}p" if record.get('resolution') else tr('Áudio') if record['content_type']=='audio' else tr('Resolução não informada')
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
                ('repeat',tr('Baixar novamente'),self.window.redownload_history),
                ('trash',tr('Remover do histórico'),self.window.remove_history)):
            button=QPushButton(); button.setIcon(icon('redownload' if key=='repeat' else key)); button.setIconSize(QSize(15,15))
            button.setObjectName('historyAction'); button.setFixedSize(28,28)
            button.setAccessibleName(label); button.setToolTip(message(label))
            button.clicked.connect(lambda checked=False, item=record, fn=callback: fn(item))
            if key in ('file','folder'): button.setEnabled(file_exists)
            if key=='repeat': button.setEnabled(not self.window.busy() and bool(record['source_url']))
            if key=='trash': buttons.addSpacing(8)
            controls[key]=button; buttons.addWidget(button)
        actions.addLayout(buttons)
        if not file_exists:
            missing=QLabel(tr('Arquivo movido ou excluído')); missing.setObjectName('muted')
            missing.setStyleSheet(qss('color:#d2a49c;font-size:11px;')); actions.addWidget(missing)
        box.addLayout(actions)
        self.rows[record['id']]={'widget':row,**controls}
        return row
