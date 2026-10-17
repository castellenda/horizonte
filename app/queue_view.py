"""Queue presentation and serial scheduling around the existing Window worker."""
import copy
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox)
from .download_queue import DownloadQueue
from .paths import data_dir
from .interface import label, button
from .i18n import tr, message


class DownloadQueueView(QFrame):
    def __init__(self, window, collapsible):
        super().__init__()
        self.window = window
        self.auto_run = False
        self.user_paused = False
        self.active_id = None
        self.completion = None
        self.worker_error = ''
        self.setObjectName('panel')
        box = QVBoxLayout(self); box.setContentsMargins(20, 18, 20, 18); box.setSpacing(10)
        head = QHBoxLayout(); head.addWidget(label(tr('Fila de downloads'), 'fieldLabel'), 1)
        head.addWidget(label(tr('1 download por vez'), 'muted')); box.addLayout(head)
        self.batch = collapsible(tr('Adicionar links'))
        self.batch.toggle.setMinimumHeight(32)
        self.input = QPlainTextEdit(); self.input.setMaximumHeight(80)
        self.input.setPlaceholderText(tr('Cole um ou vários links, um por linha.'))
        self.batch.body.addWidget(self.input)
        hint = label(tr('As opções atuais de conteúdo, resolução, formato e pasta serão guardadas para cada item.'), 'muted')
        hint.setWordWrap(True); self.batch.body.addWidget(hint)
        self.add_button = button(tr('Adicionar à fila'), 'download', self.add_links)
        self.add_button.setMinimumHeight(40); self.batch.body.addWidget(self.add_button)
        box.addWidget(self.batch)
        self.notice = label('', 'muted'); self.notice.setWordWrap(True); self.notice.hide(); box.addWidget(self.notice)
        self.table = QTableWidget(0, 2); self.table.setHorizontalHeaderLabels([tr('Título'), tr('Status')])
        self.table.setProperty('i18n_external_columns', [0])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide(); self.table.setShowGrid(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        box.addWidget(self.table)
        self.actions = QHBoxLayout()
        self.toggle_button = button(tr('Iniciar fila'), 'play', self.toggle)
        self.remove_button = button(tr('Remover aguardando'), 'trash', self.remove_selected)
        self.clear_button = button(tr('Limpar finalizados'), 'trash', self.clear_finished)
        for widget in (self.toggle_button, self.remove_button, self.clear_button):
            widget.setMinimumHeight(40); self.actions.addWidget(widget)
        box.addLayout(self.actions)
        self.table.itemSelectionChanged.connect(self.update_actions)
        self.model = None
        try:
            self.model = DownloadQueue(data_dir() / 'multi-downloads.json')
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.error(str(exc))  # Never overwrite a corrupt or unfamiliar queue.
        self.refresh()

    def policy(self):
        window = self.window
        destination = window.destination.text().strip()
        if not destination:
            raise ValueError(tr('Escolha uma pasta de destino.'))
        return dict(action='queued_download', kind=window.kind.currentData(),
                    container=window.container.currentData(), height=window.quality.currentData(),
                    destination=str(Path(destination).expanduser().resolve()))

    def confirm(self, job):
        if job['kind'] == 'audio' and job['container'] != 'original':
            return QMessageBox.question(self, tr('Processamento de áudio'),
                tr('O áudio poderá ser convertido para ') + job['container'].upper() +
                tr('. A conversão não aumenta a qualidade da fonte. Continuar?')) == QMessageBox.StandardButton.Yes
        return True

    def error(self, text):
        self.notice.setText(message(text)); self.notice.show()

    def add_links(self):
        if self.model is None: return
        try:
            urls = DownloadQueue.links(self.input.toPlainText())
            job = self.policy()
            if not self.confirm(job): return
            self.add(urls, job)
            self.input.clear()
        except (OSError, ValueError, KeyError) as exc:
            self.error(str(exc))

    def add_analyzed(self):
        window = self.window
        if window.busy() or window.playlist or self.model is None: return
        try:
            selected, plan = window.selected_download()
            job = self.policy()
            job.update(action='download', plan=copy.deepcopy(plan), selected_has_video=selected['has_video'])
            if not self.confirm(job): return
            self.add([window.catalog_url], job, window.catalog['title'])
        except (OSError, ValueError, KeyError) as exc:
            self.error(str(exc))

    def add(self, urls, job, title=None):
        self.model.add(urls, job, title)
        if not self.user_paused: self.auto_run = True
        self.notice.hide(); self.refresh(); self.schedule()
        QTimer.singleShot(0, lambda: self.window.download_scroll.ensureWidgetVisible(self, 0, 16))

    def schedule(self):
        QTimer.singleShot(0, self.kick)

    def kick(self):
        if (self.model is None or not self.auto_run or self.window.busy()
                or self.window._closing or self.active_id): return
        try:
            item = self.model.begin()
            if not item:
                self.auto_run = False; self.refresh(); return
            self.active_id = item['id']; self.completion = None; self.worker_error = ''
            self.window.queue_directory = None
            self.window.queue_label.hide(); self.window.queue_progress.hide()
            self.window.open_button.setEnabled(False); self.window.folder_button.setEnabled(False)
            self.window.stage.setText(tr('Preparando download…'))
            self.window.progress.setRange(0, 0)
            self.refresh()
            self.window.start_job(copy.deepcopy(item['job']))
        except (OSError, ValueError, KeyError) as exc:
            advance = False
            if self.active_id and not self.window.busy():
                try:
                    self.model.update(self.active_id, status='failed', error=str(exc))
                    advance = True
                except OSError: pass
                self.active_id = None
            if not advance:
                self.auto_run = False; self.user_paused = True
            self.error(str(exc)); self.refresh()
            if advance: self.schedule()

    def observe(self, event):
        if not self.active_id or self.model is None: return
        item = self.model.get(self.active_id)
        name = event['event']
        if name == 'queue_metadata':
            try: self.model.update(self.active_id, title=event['title'])
            except OSError as exc: self.error(str(exc))
            self.refresh()
        elif name == 'progress':
            item['percent'] = event.get('percent')
            self.update_progress()
        elif name == 'complete':
            self.completion = event
        elif name == 'error':
            self.worker_error = event['message']

    def worker_finished(self, code, cancelled):
        if self.active_id and self.model:
            status = 'completed' if self.completion else 'cancelled' if cancelled else 'failed'
            values = dict(status=status, percent=100 if self.completion else None,
                          error='' if status != 'failed' else self.worker_error or tr('Processo encerrado sem resultado.'))
            if self.completion: values['path'] = self.completion['path']
            try: self.model.update(self.active_id, **values)
            except OSError as exc:
                self.auto_run = False; self.user_paused = True; self.error(str(exc))
            self.active_id = None; self.completion = None
        self.refresh(); self.schedule()

    def toggle(self):
        self.auto_run = not self.auto_run; self.user_paused = not self.auto_run
        self.refresh(); self.schedule()

    def selected_id(self):
        item = self.table.item(self.table.currentRow(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def remove_selected(self):
        if self.model:
            try: self.model.remove(self.selected_id())
            except OSError as exc: self.error(str(exc))
            self.refresh()

    def clear_finished(self):
        if self.model:
            try: self.model.clear_finished()
            except OSError as exc: self.error(str(exc))
            self.refresh()

    def status_text(self, item):
        titles = dict(pending=tr('Aguardando'), running=tr('Baixando'), completed=tr('Concluído'),
                      failed=tr('Falhou'), cancelled=tr('Cancelado'))
        return titles[item['status']] + (f" · {min(99, int(item['percent']))}%" if item['status']=='running' and item.get('percent') is not None else '')

    def update_progress(self):
        for row, item in enumerate(self.model.items):
            if item['id'] == self.active_id:
                self.table.item(row, 1).setText(self.status_text(item)); break

    def update_actions(self):
        selected = self.model.get(self.selected_id()) if self.model else None
        self.remove_button.setEnabled(bool(selected and selected['status']=='pending'))

    def refresh(self):
        if not hasattr(self, 'model'): return
        selected = self.selected_id()
        items = self.model.items if self.model else []
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            title = QTableWidgetItem(item['title']); title.setData(Qt.ItemDataRole.UserRole, item['id'])
            title.setToolTip(item['url']); status = QTableWidgetItem(self.status_text(item))
            status.setToolTip(message(item.get('error') or ''))
            if item['id'] == self.active_id:
                title.setForeground(QColor('#62e9ad'));status.setForeground(QColor('#62e9ad'))
            self.table.setItem(row, 0, title); self.table.setItem(row, 1, status)
            if item['id'] == selected: self.table.selectRow(row)
        self.table.setVisible(bool(items)); self.table.setFixedHeight(min(5, len(items))*34 + 38)
        self.table.verticalHeader().setDefaultSectionSize(34)
        pending = any(item['status']=='pending' for item in items)
        self.toggle_button.setText(tr('Pausar fila') if self.auto_run else tr('Iniciar fila'))
        self.toggle_button.setVisible(bool(items)); self.toggle_button.setEnabled(pending or self.active_id is not None)
        self.clear_button.setVisible(any(item['status'] not in ('pending','running') for item in items))
        self.remove_button.setVisible(bool(items)); self.add_button.setEnabled(self.model is not None)
        self.update_actions()
        if self.active_id:
            row=next((row for row,item in enumerate(items) if item['id']==self.active_id),None)
            if row is not None:self.table.scrollToItem(self.table.item(row,0))
        self.update_layout()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_layout()

    def update_layout(self):
        if not hasattr(self, 'actions'): return
        from PySide6.QtWidgets import QBoxLayout
        needed=sum(widget.fontMetrics().horizontalAdvance(widget.text())+72
                   for widget in (self.toggle_button,self.remove_button,self.clear_button) if not widget.isHidden())+48
        self.actions.setDirection(QBoxLayout.Direction.TopToBottom if self.width()<needed else QBoxLayout.Direction.LeftToRight)
