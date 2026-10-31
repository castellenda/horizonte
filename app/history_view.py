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
        layout=QVBoxLayout(self); layout.setContentsMargins(30,26,30,24); layout.setSpacing(14)
        head=QHBoxLayout()
        title=QLabel(tr('Histórico')); title.setObjectName('pageTitle'); head.addWidget(title,1)
        self.clear_button=QPushButton(tr('Limpar histórico'));self.clear_button.setIcon(icon('trash'))
        self.clear_button.clicked.connect(self.clear_history)
        layout.addLayout(head)
        self.caption=QLabel(); self.caption.setWordWrap(True); self.caption.setObjectName('pageSubtitle'); info=QHBoxLayout();info.addWidget(self.caption,1);info.addWidget(self.clear_button,0,Qt.AlignmentFlag.AlignVCenter);layout.addLayout(info)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True)
        self.body=QWidget(); self.items=QVBoxLayout(self.body); self.items.setContentsMargins(0,12,0,0); self.items.setSpacing(12)
        self.scroll.setWidget(self.body); layout.addWidget(self.scroll,1)
        self.more=QPushButton(tr('Carregar mais')); self.more.clicked.connect(self.append_page); layout.addWidget(self.more)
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
        row=QFrame(); row.setObjectName('historyRow')
        box=QHBoxLayout(row); box.setContentsMargins(16,14,16,14); box.setSpacing(16)
        image=ThumbnailBox(96,64); image.set_image(self.window.thumbnails.cached(record.get('thumbnail_url')));self.window.thumbnails.load(record.get('thumbnail_url'),image.set_image)
        box.addWidget(image)
        text=QVBoxLayout(); text.setSpacing(5)
        title=ElideLabel(record['title']); title.setProperty('i18n_verbatim',True); title.setObjectName('title'); title.setToolTip(record['title']); title.setMinimumHeight(26)
        text.addWidget(title)
        try: date=datetime.fromisoformat(record['completed_at']).astimezone().strftime('%d/%m/%Y %H:%M')
        except ValueError: date=record['completed_at']
        meta=QLabel(f"{message(record['platform'])} · {date}"); meta.setObjectName('muted'); meta.setWordWrap(True); text.addWidget(meta)
        resolution=f"{record['resolution']}p" if record.get('resolution') else tr('Áudio') if record['content_type']=='audio' else tr('Resolução não informada')
        info=QLabel(f"{record['format'].upper()} · {resolution} · {human_bytes(record['size_bytes'])}")
        if record.get('partial_json'):
            import json
            from .partial_download import label
            info.setText(info.text()+' · '+label(json.loads(record['partial_json'])['clip']))
        info.setObjectName('muted'); info.setToolTip(message(record['path'])); text.addWidget(info)
        box.addLayout(text,1)
        actions=QVBoxLayout(); buttons=QHBoxLayout(); buttons.setSpacing(7)
        file_exists=Path(record['path']).is_file()
        controls={}
        for key,label,callback in (
                ('file',tr('Abrir arquivo'),self.window.open_history_file),
                ('folder',tr('Abrir pasta'),self.window.open_history_folder),
                ('repeat',tr('Baixar novamente'),self.window.redownload_history),
                ('trash',tr('Remover do histórico'),self.window.remove_history)):
            button=QPushButton(); button.setIcon(icon('redownload' if key=='repeat' else key)); button.setIconSize(QSize(20,20))
            button.setObjectName('historyAction'); button.setFixedSize(36,36)
            button.setAccessibleName(label); button.setToolTip(message(label))
            button.clicked.connect(lambda checked=False, item=record, fn=callback: fn(item))
            if key in ('file','folder'): button.setEnabled(file_exists)
            if key=='repeat': button.setEnabled(not self.window.busy() and bool(record['source_url']))
            controls[key]=button; buttons.addWidget(button)
        actions.addLayout(buttons)
        if not file_exists:
            missing=QLabel(tr('Arquivo movido ou excluído')); missing.setObjectName('muted')
            missing.setStyleSheet('color:#d2a49c;font-size:11px;'); actions.addWidget(missing)
        box.addLayout(actions)
        self.rows[record['id']]={'widget':row,**controls}
        return row
