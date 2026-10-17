"""Queue presentation and serial scheduling around the existing Window worker."""
import copy
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSize, QUrl
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox, QWidget, QLabel, QProgressBar, QButtonGroup, QPushButton)
from .download_queue import DownloadQueue
from .paths import data_dir
from .interface import label, button, compact
from .visuals import icon, ElideLabel
from .playlists import mixed_video_playlist, select_playlist_format
from .catalog import validate_url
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
        self.phase = None
        self.analysis = None
        self.active_bar = None
        self.active_badge = None
        self.filter = 'all'
        self.setObjectName('panel')
        box = QVBoxLayout(self); box.setContentsMargins(14, 12, 14, 12); box.setSpacing(8)
        head = QHBoxLayout();self.heading=label(tr('Downloads'),'queueHeading');self.heading.setProperty('i18n_verbatim',True);head.addWidget(self.heading,1)
        head.addWidget(label(tr('1 download por vez'), 'muted')); box.addLayout(head)
        self.filter_group=QButtonGroup(self);self.filter_buttons={}
        filters=QHBoxLayout();filters.setSpacing(14)
        for key,title in (('all',tr('Todos')),('active',tr('Em andamento')),('completed',tr('Concluídos'))):
            item=compact(QPushButton(title),30);item.setObjectName('queueFilter');item.setCheckable(True)
            item.setChecked(key=='all');item.clicked.connect(lambda checked=False,value=key:self.set_filter(value))
            self.filter_group.addButton(item);self.filter_buttons[key]=item;filters.addWidget(item)
        filters.addStretch();box.addLayout(filters)
        divider=QFrame();divider.setObjectName('separator');divider.setFixedHeight(1);box.addWidget(divider)
        self.batch = collapsible(tr('Colar vários links de uma vez'))
        self.batch.toggle.setMinimumHeight(32)
        self.input = QPlainTextEdit(); self.input.setMaximumHeight(80)
        self.input.setPlaceholderText(tr('Cole um ou vários links, um por linha.'))
        self.batch.body.addWidget(self.input)
        hint = label(tr('As opções atuais de conteúdo, resolução, formato e pasta serão guardadas para cada item.'), 'muted')
        hint.setWordWrap(True); self.batch.body.addWidget(hint)
        self.add_button = button(tr('Adicionar à fila'), 'download', self.add_links)
        compact(self.add_button); self.batch.body.addWidget(self.add_button,0,Qt.AlignmentFlag.AlignLeft)
        window.entry_layout.addWidget(self.batch)
        self.batch.hide()
        self.notice = label('', 'muted'); self.notice.setWordWrap(True); self.notice.hide(); box.addWidget(self.notice)
        self.empty = label(tr('Adicione um vídeo ou uma playlist para começar.'), 'muted')
        self.empty.setMinimumHeight(100); box.addWidget(self.empty)
        self.table = QTableWidget(0, 3); self.table.setHorizontalHeaderLabels([tr('Título'), tr('Status'), ''])
        self.table.setProperty('i18n_external_columns', [0])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide(); self.table.setShowGrid(False)
        self.table.setObjectName('centralQueue');self.table.horizontalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.table.setColumnWidth(1,155);self.table.setColumnWidth(2,48)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        box.addWidget(self.table)
        self.summary=label('','muted');self.summary.setProperty('i18n_verbatim',True);box.addWidget(self.summary)
        self.actions = QHBoxLayout()
        self.toggle_button = button(tr('Iniciar fila'), 'play', self.toggle)
        self.remove_button = button(tr('Remover aguardando'), 'trash', self.remove_selected)
        self.clear_button = button(tr('Limpar finalizados'), 'trash', self.clear_finished)
        for widget in (self.toggle_button, self.remove_button, self.clear_button):
            compact(widget); self.actions.addWidget(widget)
        self.actions.addStretch()
        box.addLayout(self.actions)
        self.cancel_button = compact(button(tr('Cancelar'), 'close', self.window.cancel))
        self.cancel_button.hide();self.actions.insertWidget(1,self.cancel_button)
        # The legacy playlist recovery and operation details remain available,
        # in the same compact area as the central list.
        self.secondary = QHBoxLayout()
        self.secondary.addWidget(window.resume_button)
        self.secondary.addWidget(window.operation_details.toggle)
        self.secondary.addStretch()
        box.addLayout(self.secondary)
        window.operation_details.body.insertWidget(0,window.stage)
        window.operation_details.body.insertWidget(1,window.metrics)
        box.addWidget(window.operation_details)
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

    def show_batch(self):
        self.batch.show();self.batch.set_open(True);self.input.setFocus()

    def scope(self,url):
        if not mixed_video_playlist(url): return 'auto'
        choice=QMessageBox(self);choice.setWindowTitle(tr('Vídeo ou playlist?'))
        choice.setText(tr('Este link contém um vídeo e uma playlist. O que deseja analisar?'))
        video=choice.addButton(tr('Somente este vídeo'),QMessageBox.ButtonRole.AcceptRole)
        playlist=choice.addButton(tr('Playlist completa'),QMessageBox.ButtonRole.ActionRole)
        choice.addButton(tr('Cancelar'),QMessageBox.ButtonRole.RejectRole);choice.exec()
        return 'video' if choice.clickedButton()==video else 'playlist' if choice.clickedButton()==playlist else None

    def add_current(self):
        if self.model is None:return
        window=self.window
        try:
            url=validate_url(window.url.text())
            if not window.busy() and window.catalog and window.catalog_url==url:
                self.add_analyzed();return
            job=self.policy()
            if not window.busy() and window.playlist and window.playlist['url']==url:
                selected=window.selected_playlist_indices()
                if not selected:raise ValueError(tr('Selecione pelo menos um vídeo.'))
                job.update(action='playlist_download',playlist=copy.deepcopy(window.playlist),selected=selected,
                           policy={key:job[key] for key in ('kind','container','height')})
                title=window.playlist['title']
            else:
                scope=self.scope(url)
                if scope is None:return
                job['scope']=scope;title=None
            if not self.confirm(job):return
            self.add([url],job,title)
            window.url.clear();window.auto_timer.stop()
        except (OSError,ValueError,KeyError) as exc:self.error(str(exc))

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
            # Resolve ambiguous video+playlist links with the same explicit choice
            # as the single-link entry, without partially inserting a batch.
            scopes=[]
            for url in urls:
                scope=self.scope(url)
                if scope is None:return
                scopes.append(scope)
            self.add(urls, job, scopes=scopes)
            self.input.clear()
            self.batch.set_open(False);self.batch.hide()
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
            window.url.clear();window.auto_timer.stop()
        except (OSError, ValueError, KeyError) as exc:
            self.error(str(exc))

    def add(self, urls, job, title=None, scopes=None):
        self.model.add(urls, job, title, scopes=scopes)
        self.window.store.set('destination',job['destination'])
        self.window.analysis_options.set_open(False)
        self.window.analysis_options.hide()
        if not self.user_paused: self.auto_run = True
        self.notice.hide(); self.refresh(); self.schedule()
        QTimer.singleShot(0, lambda: self.window.download_scroll.ensureWidgetVisible(self, 0, 16))

    def adopt(self,job):
        """Present existing direct-download and playlist-resume paths in this list."""
        if self.active_id or self.model is None:return
        settings=copy.deepcopy(job)
        if job['action']=='playlist_download':
            if job.get('manifest'):
                from .playlist_queue import QueueFile
                state=QueueFile.load(Path(job['manifest'])).state
                playlist=state['playlist'];policy=state['policy'];destination=state['directory']
            else:playlist=job['playlist'];policy=job['policy'];destination=job['destination']
            settings.update(url=playlist['url'],destination=destination,**policy)
            title=playlist['title']
        else:title=(self.window.catalog or {}).get('title') or job['url']
        identity=self.model.add([settings['url']],settings,title)[0]
        self.model.update(identity,status='running')
        self.active_id=identity;self.phase='downloading';self.completion=None;self.analysis=None;self.worker_error=''
        self.refresh()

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
            self.analysis=None
            self.window.queue_directory = None
            self.window.queue_label.hide(); self.window.queue_progress.hide()
            self.window.open_button.setEnabled(False); self.window.folder_button.setEnabled(False)
            self.window.stage.setText(tr('Preparando download…'))
            self.window.progress.setRange(0, 0)
            self.refresh()
            if item.get('manifest'):
                self.phase='downloading'
                self.window.start_job(dict(action='playlist_download',manifest=item['manifest']))
            elif item['job']['action']=='queued_download':
                self.phase='analyzing'
                self.window.start_job(dict(action='analyze',url=item['url'],scope=item['job'].get('scope','auto')))
            else:
                self.phase='downloading'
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
        if self.phase=='analyzing' and name in ('catalog','playlist'):
            self.analysis=event
            title=event[name]['title']
            try:self.model.update(self.active_id,title=title)
            except OSError as exc:self.error(str(exc))
            self.refresh()
            return True
        if name == 'queue_metadata':
            try: self.model.update(self.active_id, title=event['title'])
            except OSError as exc: self.error(str(exc))
            self.refresh()
        elif name == 'progress':
            item['percent'] = event.get('percent')
            self.update_progress()
        elif name == 'complete':
            self.completion = event
        elif name == 'queue_created':
            try:self.model.update(self.active_id,manifest=event['manifest'],path=event['directory'])
            except OSError as exc:self.error(str(exc))
        elif name == 'queue_progress':
            item['percent']=event['percent'];self.update_progress()
        elif name == 'queue_complete':
            if event['failed']:
                self.worker_error=tr('Playlist finalizada com erros. Os demais itens foram preservados.')
            else:self.completion=dict(event,path=event['directory'])
        elif name == 'error':
            self.worker_error = event['message']

    def start_prepared(self,identity,job):
        if self.active_id!=identity or self.window._closing:return
        self.phase='downloading';self.analysis=None
        try:self.window.start_job(job)
        except (OSError,ValueError,KeyError) as exc:
            self.worker_error=str(exc);self.worker_finished(-1,False)

    def worker_finished(self, code, cancelled):
        if self.active_id and self.model:
            if self.phase=='analyzing' and self.analysis and not cancelled and code==0 and not self.worker_error:
                try:
                    item=self.model.get(self.active_id);job=copy.deepcopy(item['job'])
                    if self.analysis['event']=='playlist':
                        playlist=self.analysis['playlist']
                        selected=[entry['index'] for entry in playlist['items'] if entry['available']]
                        if not selected:raise ValueError(tr('Selecione pelo menos um vídeo.'))
                        job.update(action='playlist_download',playlist=playlist,selected=selected,
                                   policy={key:job[key] for key in ('kind','container','height')})
                    else:
                        catalog=self.analysis['catalog']
                        selected,plan=select_playlist_format(catalog,job['kind'],job['container'],job.get('height'))
                        job.update(action='download',plan=plan,selected_has_video=selected['has_video'])
                    self.phase='prepared'
                    identity=self.active_id
                    QTimer.singleShot(0,lambda:self.start_prepared(identity,job))
                    return
                except (OSError,ValueError,KeyError) as exc:self.worker_error=str(exc)
            status = 'completed' if self.completion else 'cancelled' if cancelled else 'failed'
            values = dict(status=status, percent=100 if self.completion else None,
                          error='' if status != 'failed' else self.worker_error or tr('Processo encerrado sem resultado.'))
            if self.completion: values['path'] = self.completion['path']
            try: self.model.update(self.active_id, **values)
            except OSError as exc:
                self.auto_run = False; self.user_paused = True; self.error(str(exc))
            self.active_id = None; self.completion = None;self.phase=None;self.analysis=None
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

    def set_filter(self,value):
        self.filter=value;self.filter_buttons[value].setChecked(True);self.refresh()

    def visible_items(self):
        items=self.model.items if self.model else []
        if self.filter=='active':return [item for item in items if item['status'] in ('pending','running')]
        if self.filter=='completed':return [item for item in items if item['status']=='completed']
        return items

    def update_progress(self):
        for row, item in enumerate(self.visible_items()):
            if item['id'] == self.active_id:
                self.table.item(row, 1).setText(self.status_text(item))
                if self.active_badge:self.active_badge.setText(self.status_text(item))
                if self.active_bar:
                    percent=item.get('percent')
                    self.active_bar.setRange(0,100 if percent is not None else 0)
                    if percent is not None:self.active_bar.setValue(min(99,int(percent)))
                break

    def row_action(self,identity):
        item=self.model.get(identity) if self.model else None
        if not item:return
        if item['status']=='pending':
            try:self.model.remove(identity)
            except OSError as exc:self.error(str(exc))
            self.refresh()
        elif item['status']=='running':self.window.cancel()
        elif item.get('path'):
            path=Path(item['path'])
            if path.is_dir():
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
            else:self.window.open_history_file(item)
        else:
            self.error(item.get('error') or tr('Cancelado'))
            self.window.operation_details.set_open(True)

    def update_actions(self):
        selected = self.model.get(self.selected_id()) if self.model else None
        self.remove_button.setEnabled(bool(selected and selected['status']=='pending'))

    def refresh(self):
        if not hasattr(self, 'model'): return
        selected = self.selected_id()
        all_items = self.model.items if self.model else []
        items=self.visible_items()
        self.active_bar=None
        self.active_badge=None
        self.heading.setText(tr('Downloads')+f' ({len(all_items)})')
        counts={status:sum(item['status']==status for item in all_items) for status in ('running','pending','completed','failed','cancelled')}
        summary=tr('{running} baixando · {pending} aguardando · {completed} concluídos').format(**counts)
        if counts['failed']:summary+=' · '+tr('{count} com erro').format(count=counts['failed'])
        if counts['cancelled']:summary+=' · '+tr('{count} cancelados').format(count=counts['cancelled'])
        self.summary.setText(summary);self.summary.setVisible(bool(all_items))
        self.table.setColumnWidth(1,max([125]+[self.fontMetrics().horizontalAdvance(self.status_text(item))+36 for item in items]))
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            title = QTableWidgetItem(item['title']); title.setData(Qt.ItemDataRole.UserRole, item['id'])
            title.setToolTip(item['url']); status = QTableWidgetItem(self.status_text(item))
            status.setToolTip(message(item.get('error') or ''))
            if item['id'] == self.active_id:
                title.setForeground(QColor('#62e9ad'));status.setForeground(QColor('#62e9ad'))
            self.table.setItem(row, 0, title); self.table.setItem(row, 1, status)
            cell=QWidget();cell.setObjectName('queueCell');cell.setStyleSheet('QWidget#queueCell { background:#192330; border-bottom:1px solid #304151; }')
            line=QHBoxLayout(cell);line.setContentsMargins(0,7,10,7);line.setSpacing(12)
            glyph=QLabel();glyph.setObjectName('queueIcon');glyph.setFixedSize(46,38);glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
            glyph.setPixmap(icon('audio' if item['job']['kind']=='audio' else 'download').pixmap(22,22));line.addWidget(glyph)
            text=QVBoxLayout();text.setSpacing(2)
            heading=ElideLabel(item['title']);heading.setObjectName('queueTitle');heading.setProperty('i18n_verbatim',True);heading.setToolTip(item['url'])
            text.addWidget(heading)
            job=item['job'];quality=(str(job['height'])+'p') if job.get('height') else tr('Melhor disponível')
            summary=(' · '.join((tr('Somente áudio') if job['kind']=='audio' else quality,job.get('container','').upper())))
            meta=ElideLabel(summary);meta.setObjectName('muted');meta.setToolTip(job['destination']);text.addWidget(meta)
            if item['id']==self.active_id:
                self.active_bar=QProgressBar();self.active_bar.setTextVisible(False);text.addWidget(self.active_bar)
            line.addLayout(text,1);self.table.setCellWidget(row,0,cell)
            status_cell=QWidget();status_cell.setObjectName('queueCell');status_cell.setStyleSheet(cell.styleSheet())
            status_layout=QHBoxLayout(status_cell);status_layout.setContentsMargins(6,0,10,0)
            badge=label(self.status_text(item),'queueStatus');badge.setProperty('status',item['status']);badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setToolTip(message(item.get('error') or ''));badge.setWordWrap(False);status_layout.addWidget(badge,0,Qt.AlignmentFlag.AlignCenter)
            self.table.setCellWidget(row,1,status_cell)
            if item['id']==self.active_id:self.active_badge=badge
            glyph,tip=('trash',tr('Remover aguardando')) if item['status']=='pending' else ('close',tr('Cancelar')) if item['status']=='running' else ('folder',tr('Abrir pasta')) if item.get('path') and Path(item['path']).is_dir() else ('play',tr('Abrir arquivo')) if item.get('path') else ('info',tr('Detalhes da operação'))
            action=compact(button('',glyph,lambda checked=False,identity=item['id']:self.row_action(identity)),30)
            action.setObjectName('ghost');action.setToolTip(tip);action.setAccessibleName(tip)
            self.table.setCellWidget(row,2,action)
            self.table.setRowHeight(row,70 if item['id']==self.active_id else 66)
            if item['id'] == selected: self.table.selectRow(row)
        self.empty.setVisible(not bool(items))
        self.empty.setText(tr('Nenhum item neste filtro.') if all_items else tr('Adicione um vídeo ou uma playlist para começar.'))
        self.table.setVisible(bool(items)); self.table.setFixedHeight(sum(self.table.rowHeight(row) for row in range(min(3,len(items))))+2)
        self.table.verticalHeader().setDefaultSectionSize(66)
        pending = any(item['status']=='pending' for item in all_items)
        self.toggle_button.setText(tr('Pausar fila') if self.auto_run else tr('Iniciar fila'))
        self.toggle_button.setVisible(bool(all_items)); self.toggle_button.setEnabled(pending or self.active_id is not None)
        self.clear_button.setVisible(any(item['status'] not in ('pending','running') for item in all_items))
        self.remove_button.hide(); self.add_button.setEnabled(self.model is not None)
        self.cancel_button.setVisible(bool(self.active_id));self.cancel_button.setEnabled(self.window.busy())
        self.window.add_url_button.setEnabled(self.model is not None)
        self.update_actions()
        if self.model:self.update_progress()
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
