"""Queue presentation and serial scheduling around the existing Window worker."""
import copy
from datetime import datetime, timezone
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSize, QUrl
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox, QWidget, QLabel, QProgressBar, QButtonGroup, QPushButton, QCheckBox, QMenu)
from .download_queue import DownloadQueue
from .paths import data_dir
from .interface import label, button, compact
from .visuals import icon, ElideLabel, ThumbnailBox
from .selectors import ComboBox
from .presentation import human_bytes, duration_label
from .playlists import mixed_video_playlist, select_playlist_format
from .catalog import validate_url
from .i18n import tr, message
from .status_palette import display_state,colorize


class DownloadQueueView(QFrame):
    def __init__(self, window, collapsible):
        super().__init__()
        self.window = window
        self.auto_run = False
        # r6 revisão: no "Iniciar fila" any more - the queue always starts by itself. A pause
        # saved by an older version would leave tasks waiting forever, so it is not restored.
        self.user_paused = False
        if window.store.get('queue_user_paused','0')=='1':window.store.set('queue_user_paused','0')
        self.retry_after = 0.0
        self.active_id = None
        self.completion = None
        self.worker_error = ''
        self.phase = None; self.download_started = False; self.tail = False
        self.transfer={}
        self.analysis = None
        self.active_bar = None
        self.active_badge = None
        self.filter = 'all'
        self.selected_ids=set()
        self.order='recent'
        self.row_checks={}
        self.setObjectName('panel')
        box = QVBoxLayout(self); box.setContentsMargins(16, 12, 16, 12); box.setSpacing(6)
        head = QHBoxLayout();self.heading=label(tr('Downloads'),'queueHeading');self.heading.setWordWrap(False);self.heading.setProperty('i18n_verbatim',True);head.addWidget(self.heading);head.addSpacing(8)
        pace=label(tr('1 download por vez'), 'muted');pace.setWordWrap(False);pace.hide();head.addWidget(pace)
        self.filter_group=QButtonGroup(self);self.filter_buttons={}
        filters=head;head.setSpacing(4)
        for key,title in (('all',tr('Todos')),('active',tr('Em andamento')),('completed',tr('Concluídos'))):
            item=compact(QPushButton(title),24);item.setObjectName('queueFilter');item.setCheckable(True)
            item.setChecked(key=='all');item.clicked.connect(lambda checked=False,value=key:self.set_filter(value))
            self.filter_group.addButton(item);self.filter_buttons[key]=item;filters.addWidget(item)
        filters.addStretch()
        self.sort_combo=ComboBox();self.sort_combo.setProperty('compact',True);self.sort_combo.setFixedHeight(26)
        self.sort_combo.addItem(tr('Recentes primeiro'),'recent');self.sort_combo.addItem(tr('Ordem de execução'),'fifo')
        self.sort_combo.setToolTip(tr('A ordem visual não altera o processamento FIFO.'))
        self.sort_combo.currentIndexChanged.connect(self.change_order);filters.addWidget(self.sort_combo)
        box.addLayout(head)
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
        self.empty.setMinimumHeight(72); self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter); box.addWidget(self.empty)
        self.table = QTableWidget(0, 3); self.table.setHorizontalHeaderLabels([tr('Título'), tr('Status'), ''])
        self.table.setProperty('i18n_external_columns', [0])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide(); self.table.setShowGrid(False)
        self.table.setObjectName('centralQueue');self.table.horizontalHeader().hide()
        self.table.verticalScrollBar().valueChanged.connect(self.sync_marks)  # r6: failed-row marks follow scrolling
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.table.setColumnWidth(1,210);self.table.setColumnWidth(2,68)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        box.addWidget(self.table)
        self.summary=label('','muted');self.summary.setProperty('i18n_verbatim',True);self.summary.setParent(self);self.summary.hide()  # r6: kept for the counts, not shown
        self.actions = QHBoxLayout()
        self.toggle_button = button(tr('Iniciar fila'), 'play', self.toggle)
        self.remove_button = button(tr('Remover aguardando'), 'trash', self.remove_selected)
        # v1.0.5: one "Limpar tudo"; "Remover selecionados" appears beside it only while boxes are checked
        self.clear_button = button(tr('Limpar tudo'), 'trash', self.clear_all)
        compact(self.toggle_button);self.toggle_button.hide()  # r6: removed from the interface (automatic start)
        for widget in (self.clear_button, self.remove_button):
            compact(widget); self.actions.addWidget(widget)
        self.remove_button.hide()
        self.clear_button.setToolTip(tr('Remove da lista tudo o que já terminou (concluídos, com erro e cancelados). O que está baixando ou aguardando continua. Os arquivos baixados não são apagados.'))
        self.actions.addStretch()
        self.selection_count=label('','muted');self.selection_count.setProperty('i18n_verbatim',True);self.selection_count.setParent(self);self.selection_count.hide()  # r6: not shown (duplicate counters)
        box.addLayout(self.actions)
        self.cancel_button = compact(button(tr('Cancelar'), 'close', self.window.cancel))
        self.cancel_button.hide();self.actions.insertWidget(1,self.cancel_button)
        # The legacy playlist recovery and operation details remain available,
        # in the same compact area as the central list.
        self.secondary = QHBoxLayout()
        self.secondary.addWidget(window.resume_button)
        self.secondary.addStretch()
        self.secondary.addWidget(window.operation_details.toggle)  # r6: bottom-right corner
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
        return dict(**({'audio_language':window.store.get('audio_language')} if window.store.get('audio_language') else {}),action='queued_download', kind=window.kind.currentData(),
                    container=window.container.currentData(), height=window.quality.currentData(),
                    destination=str(Path(destination).expanduser().resolve()))

    def show_batch(self):
        if hasattr(self.window,'leave_download_hero'):self.window.leave_download_hero()  # v1.0.5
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
            if window.catalog and window.catalog_url==url:
                window.analyze();return
            job=self.policy()
            if not window.busy() and window.playlist and window.playlist['url']==url:
                selected=window.selected_playlist_indices()
                if not selected:raise ValueError(tr('Selecione pelo menos um vídeo.'))
                job.update(action='playlist_download',playlist=copy.deepcopy(window.playlist),selected=selected,
                           policy={key:job[key] for key in ('kind','container','height','audio_language') if key in job})
                title=window.playlist['title']
            else:
                scope=self.scope(url)
                if scope is None:return
                job['scope']=scope;title=None
            if not self.confirm(job):return
            self.add([url],job,title,metadata=window.playlist if job['action']=='playlist_download' else None)
            window.auto_timer.stop()
            window.url.clear()  # r5 (decisão 01/11): o link sai do campo ao entrar na fila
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
        if hasattr(self.window,'card_controller'):self.window.card_controller.submit()

    def add(self, urls, job, title=None, scopes=None, metadata=None, external_request=None, start=True, hold=False):
        if hasattr(self.window,'leave_download_hero'):self.window.leave_download_hero()  # v1.0.5
        identities=self.model.add(urls, job, title, scopes=scopes,external_request=external_request,hold=hold)
        if metadata:
            for identity in identities:self.save_metadata(identity,metadata)
        self.window.store.set('destination',job['destination'])
        self.window.analysis_options.set_open(False)
        self.window.analysis_options.hide()
        self.window.clear_operation_feedback()
        if start is False:
            self.user_paused = True
            self.auto_run = False
        elif start and not self.user_paused: self.auto_run = True
        self.notice.hide(); self.refresh(); self.table.scrollToTop(); self.schedule()
        QTimer.singleShot(0, lambda: self.window.download_scroll.ensureWidgetVisible(self, 0, 16))
        return identities

    def save_metadata(self, identity, metadata):
        # Only presentation fields persist; no signed format URLs or raw catalog.
        values={key:metadata.get(key) for key in ('thumbnail','author','duration','extractor')}
        values['title']=metadata.get('title') or self.model.get(identity)['title']
        job=self.model.get(identity)['job'];parts=job.get('plan',{}).get('parts',[])
        if job.get('selected_height'):values['resolution']=job['selected_height']
        if parts and all(p.get('size') for p in parts):values['size_bytes']=sum(p['size'] for p in parts)
        self.model.update(identity,**values)
        if not self.window.catalog and not self.window.playlist and not self.window.url.text().strip():self.window.display_preview(metadata,self.model.get(identity)['url'])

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
        self.active_id=identity;self.phase='starting';self.completion=None;self.analysis=None;self.worker_error='';self.download_started=False;self.tail=False
        self.refresh()

    def schedule(self):
        QTimer.singleShot(0, self.kick)

    def ensure_running(self, items=None):
        """r6: waiting tasks always start by themselves (one at a time, as before)."""
        import time
        if self.model is None or self.user_paused or self.window._closing or self.active_id:return
        items=self.model.items if items is None else items
        if not any(item['status']=='pending' for item in items):return
        if time.monotonic()<self.retry_after:
            QTimer.singleShot(int((self.retry_after-time.monotonic())*1000)+50,lambda:self.ensure_running());return
        if not self.auto_run:self.auto_run=True;self.schedule()

    def kick(self):
        if (self.model is None or not self.auto_run or self.window.busy()
                or self.window._closing or self.active_id): return
        try:
            item = self.model.begin()
            if not item:
                self.auto_run = False; self.refresh(); return
            self.active_id = item['id']; self.completion = None; self.worker_error = ''
            self.phase='analyzing' if item['job']['action']=='queued_download' and not item.get('manifest') else 'starting'
            self.transfer={};self.download_started=False;self.tail=False
            self.analysis=None
            self.window.queue_directory = None
            self.window.queue_label.hide(); self.window.queue_progress.hide()
            self.window.open_button.setEnabled(False); self.window.folder_button.setEnabled(False)
            self.window.stage.setText(tr('Preparando download…'))
            self.window.progress.setRange(0, 0)
            self.refresh()
            if item.get('manifest'):
                self.phase='starting'
                self.window.start_job(dict(action='playlist_download',manifest=item['manifest']))
            elif item['job']['action']=='queued_download':
                self.phase='analyzing'
                self.window.start_job(dict(action='analyze',url=item['url'],scope=item['job'].get('scope','auto'),**({'audio_language':item['job']['audio_language']} if item['job'].get('audio_language') else {}),**({'mix_limit':item['job']['mix_limit']} if item['job'].get('scope')=='mix' else {})))
            else:
                self.phase='starting'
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
                import time
                self.auto_run = False; self.retry_after = time.monotonic() + 10  # try again later, never stall for good
            self.error(str(exc)); self.refresh()
            if advance: self.schedule()

    def observe(self, event):
        if not self.active_id or self.model is None: return
        item = self.model.get(self.active_id)
        name = event['event']
        if self.phase=='analyzing' and name in ('catalog','playlist'):
            self.analysis=event
            title=event[name]['title']
            try:self.save_metadata(self.active_id,event[name])
            except OSError as exc:self.error(str(exc))
            self.refresh()
            return True
        if name == 'queue_metadata':
            try: self.model.update(self.active_id, title=event['title'])
            except OSError as exc: self.error(str(exc))
            self.refresh()
        elif name == 'progress':
            # v1.0.3: once the transfer has started, the row only shows the download: the work after it
            # (merge/convert/cut/verification) runs underneath a full green card, then the green pass.
            # A cut's first FFmpeg step may still show "Processando…" until its transfer report arrives.
            self.download_started=True
            value=event.get('percent')   # whole download (all streams), not the current part
            done=event.get('status')=='finished' and (value is None or value>=99.5)
            if self.phase!='downloading':self.phase='downloading';self.refresh()
            item['percent']=100 if done or self.tail else value
            if done:self.tail=True
            self.transfer=event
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
        elif name=='stage' and self.phase!='analyzing' and getattr(self,'download_started',False):
            # v1.0.3: after the transfer, processing/finishing stay hidden under the full green card
            if self.phase!='downloading':self.phase='downloading';self.refresh()
            self.tail=True;item['percent']=100;self.update_progress()
        elif name=='stage' and self.phase!='analyzing':
            # r6 (03/11): FFmpeg cutting/combining = "Processando…" (orange); checking the finished
            # file = "Finalizando arquivo…" (green). Older workers send no phase: infer from the text.
            phase=event.get('phase') or ('finishing' if str(event.get('message','')).startswith('Verificando') else 'processing')
            if phase not in ('processing','finishing'):phase='processing'
            if self.phase!=phase:self.phase=phase;self.refresh()

    def start_prepared(self,identity,job):
        if self.active_id!=identity or self.window._closing:return
        self.phase='starting';self.analysis=None
        self.refresh()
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
                                   policy={key:job[key] for key in ('kind','container','height','audio_language') if key in job})
                    else:
                        catalog=self.analysis['catalog']
                        selected,plan=select_playlist_format(catalog,job['kind'],job['container'],job.get('height'))
                        parts=plan.get('parts',[])
                        self.model.update(self.active_id,resolution=selected.get('height'),
                            size_bytes=sum(p['size'] for p in parts) if parts and all(p.get('size') for p in parts) else None)
                        job.update(action='download',plan=plan,selected_has_video=selected['has_video'])
                    self.phase='prepared'
                    identity=self.active_id
                    QTimer.singleShot(0,lambda:self.start_prepared(identity,job))
                    return
                except (OSError,ValueError,KeyError) as exc:self.worker_error=str(exc)
            status = 'completed' if self.completion else 'cancelled' if cancelled else 'failed'
            values = dict(status=status, percent=100 if self.completion else None,
                          error_phase=self.phase if status == 'failed' else None,
                          error='' if status != 'failed' else self.worker_error or tr('Processo encerrado sem resultado.'))
            if self.completion:
                values.update(path=self.completion['path'],completed_at=datetime.now(timezone.utc).isoformat())
                verification=self.completion.get('verification',{})
                values.update(size_bytes=verification.get('bytes'),resolution=verification.get('height'),
                              verified=bool(verification.get('decoded_without_errors') and code==0 and not cancelled))
                metadata=self.completion.get('metadata',{})
                if metadata.get('thumbnail_url'):values['thumbnail']=metadata['thumbnail_url']
            try: self.model.update(self.active_id, **values)
            except OSError as exc:
                import time
                self.auto_run = False; self.retry_after = time.monotonic() + 10; self.error(str(exc))
            celebrate = (self.active_id, status) if status in ('completed', 'failed') else None
            self.active_id = None; self.completion = None;self.phase=None;self.analysis=None
        else: celebrate = None
        self._fresh_failure = celebrate[0] if celebrate and celebrate[1] == 'failed' else None
        self.present_activity()  # every running animation of the row stops before the result shows
        self.refresh(); self.schedule()
        self._fresh_failure = None
        if celebrate:
            self.celebrate(*celebrate)
            self.play_sound(celebrate[1])

    def play_sound(self, status):
        """v1.0.4: confirmation sound. With "only when the queue ends" a batch plays once, when
        nothing is left waiting or running; failures always sound (if their sound is on)."""
        try:
            from . import sounds
            store = self.window.store
            if status == 'failed':
                sounds.play('error', store); return
            if status != 'completed': return
            if store.get('sound_queue_end', '0') == '1' and self.model and any(
                    item['status'] in ('pending', 'running') for item in self.model.items):
                return
            sounds.play('download', store)
        except Exception:
            pass

    def celebrate(self, identity, kind='completed', animate=True):
        """Row glow. 'completed': mint sweep, only on the real transition to completed
        (final file verified), never for rows loaded from history. 'failed': red sweep
        on a real failure, then a static red mark that stays until the row stops being
        failed or is removed (rows already failed when the list loads get it static)."""
        from .completion_glow import CompletionGlow
        try:
            if not self.model or self.model.get(identity)['status'] != kind or self.window._closing: return
        except (KeyError, TypeError): return
        table = self.table
        def locate():
            ids = getattr(self, '_row_ids', [])
            if identity not in ids or not table.isVisible(): return None
            row = ids.index(identity); model = table.model()
            rect = table.visualRect(model.index(row, 0)).united(table.visualRect(model.index(row, model.columnCount() - 1)))
            return rect if rect.intersects(table.viewport().rect()) else None
        def keep():
            item = self.model.get(identity) if self.model else None
            return bool(item and item['status'] == 'failed')
        glows = getattr(self, 'glows', {})
        old = glows.pop(identity, None)
        try:
            if old is not None: old.finish()
        except RuntimeError: pass
        glow = CompletionGlow(table.viewport(), locate, kind=kind, animate=animate, keep=keep if kind == 'failed' else None)
        glows[identity] = glow; self.glows = glows
        glow.destroyed.connect(lambda *_, glow=glow: glows.pop(identity, None) if glows.get(identity) is glow else None)

    def sync_marks(self, *unused):
        """Keep failed-row marks on their rows after refresh, scroll or resize."""
        if getattr(self, 'activity', None) is not None: self.activity.sync()
        glows = getattr(self, 'glows', {})
        for identity, glow in list(glows.items()):
            try:
                if glow.persistent and glow.resting: glow.sync()
            except RuntimeError: glows.pop(identity, None)
        if not self.model or self.window._closing: return
        for item in self.model.items:
            if item['status'] == 'failed' and item['id'] not in glows and item['id'] != getattr(self, '_fresh_failure', None):
                self.celebrate(item['id'], 'failed', animate=False)

    def toggle(self):
        self.auto_run = not self.auto_run; self.user_paused = not self.auto_run
        self.window.store.set('queue_user_paused','1' if self.user_paused else '0')
        if self.auto_run and self.model:
            import copy
            items=copy.deepcopy(self.model.items)
            for item in items:item.pop('companion_hold',None)
            try:self.model.commit(items)
            except OSError as exc:self.auto_run=False;self.user_paused=True;self.error(str(exc))
        self.refresh(); self.schedule()

    def selected_id(self):
        item=self.table.item(self.table.currentRow(),0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def change_order(self):
        self.order=self.sort_combo.currentData();self.refresh();self.table.scrollToTop()

    def select_record(self, identity, checked):
        item=self.model.get(identity) if self.model else None
        if not item or item['status']=='running':return
        if checked:self.selected_ids.add(identity)
        else:self.selected_ids.discard(identity)
        self.update_actions()

    def remove_selected(self):
        if not self.model:return
        # Filtering clears selection; only currently visible checked IDs qualify.
        visible={item['id'] for item in self.visible_items()}
        try:self.model.remove_records(self.selected_ids & visible)
        except OSError as exc:self.error(str(exc));return
        self.selected_ids.clear();self.window.clear_operation_feedback();self.refresh()

    def clear_finished(self):
        """r6: completed AND failed records leave the list; running/waiting stay; files are untouched."""
        if self.model:
            try:self.model.remove_records([item['id'] for item in self.model.items if item['status'] in ('completed','failed')])
            except OSError as exc:self.error(str(exc));return
            self.window.clear_operation_feedback();self.refresh()

    def clear_all(self):
        """v1.0.5: every finished record (completed, failed, cancelled) leaves the list; running and
        waiting items stay; files are untouched."""
        if self.model:
            try:self.model.remove_records([item['id'] for item in self.model.items if item['status'] in ('completed','failed','cancelled')])
            except OSError as exc:self.error(str(exc));return
            self.selected_ids.clear();self.window.clear_operation_feedback();self.refresh()

    def status_text(self, item):
        titles=dict(pending=tr('Aguardando'),running=tr('Baixando'),completed='✓ '+tr('Concluído'),failed=tr('Falhou'),cancelled=tr('Cancelado'))
        if item['id']==self.active_id and self.phase=='analyzing':return tr('Analisando…')
        if item['id']==self.active_id and self.phase in ('prepared','starting'):return tr('Preparando download…')
        if item['id']==self.active_id and self.phase=='processing':return tr('Processando…')
        if item['id']==self.active_id and self.phase=='finishing':return tr('Finalizando arquivo…')
        if item['status']=='failed' and item.get('error_phase')=='analyzing':return tr('Falha na análise')
        return titles[item['status']]

    def set_filter(self,value):
        had_selection=bool(self.selected_ids);self.selected_ids.clear()
        self.filter=value;self.filter_buttons[value].setChecked(True);self.refresh();self.table.scrollToTop()
        if had_selection:self.error(tr('Seleção desmarcada ao trocar o filtro.'))

    def visible_items(self):
        items=list(self.model.items) if self.model else []
        positions={item['id']:index for index,item in enumerate(items)}
        if self.filter=='active':items=[item for item in items if item['status'] in ('pending','running')]
        if self.filter=='completed':items=[item for item in items if item['status']=='completed']
        def key(item):
            group=0 if item['status']=='running' else 1 if item['status']=='pending' else 2
            index=positions[item['id']]
            return group, -index if self.order=='recent' else index
        return sorted(items,key=key)

    def row_rect(self,identity):
        table=self.table;ids=getattr(self,'_row_ids',[])
        if identity not in ids or not table.isVisible():return None
        row=ids.index(identity);model=table.model()
        rect=table.visualRect(model.index(row,0)).united(table.visualRect(model.index(row,model.columnCount()-1)))
        return rect if rect.intersects(table.viewport().rect()) else None

    def present_activity(self,item=None,state=None):
        """v1.0.3 (option A): the active row's bottom line - a green light glides while analysing,
        preparing or cutting (no percentage); it fills with the REAL transfer percentage while
        downloading and stays full under the hidden post-download work; cleared at the end (the
        completion flashes the line)."""
        activity=getattr(self,'activity',None)
        if activity is None:
            from .completion_glow import ActivityOverlay
            activity=self.activity=ActivityOverlay(self.table.viewport(),lambda:self.row_rect(self.active_id) if self.active_id else None)
        if item is not None and state in ('analyzing','processing','waiting') and item['id']==self.active_id:activity.set_state('processing');return
        if item is not None and state=='finishing':activity.set_state('progress',1.0);return
        if item is None or state!='downloading':activity.clear();return
        percent=item.get('percent')
        activity.set_state('progress',None if percent is None else percent/100)

    def transferred(self):
        transfer=self.transfer or {}
        return transfer.get('status')=='finished' or (transfer.get('percent') or 0)>=100

    def update_progress(self):
        item=self.model.get(self.active_id) if self.model and self.active_id else None
        if not item:self.present_activity();return
        state=display_state(item,self.active_id,self.phase)
        self.present_activity(item,state)
        def paint(widget):colorize(widget,state)
        if self.active_badge:
            self.active_badge.setText(self.status_text(item));paint(self.active_badge)
        if self.active_bar:
            paint(self.active_bar)
            percent=item.get('percent') if state=='downloading' else None
            # r6 (03/11): processing/finishing keep a still bar - full only when the transfer really
            # finished (a cut has no transfer yet: empty, never a moving or invented value)
            self.active_bar.setRange(0,100 if percent is not None or state in ('waiting','processing','finishing') else 0)
            if state=='waiting':self.active_bar.setValue(0)
            if state=='processing':self.active_bar.setValue(100 if self.transferred() else 0)
            if state=='finishing':self.active_bar.setValue(100)
            if percent is not None:self.active_bar.setValue(100 if getattr(self,'tail',False) else min(99,int(percent)))
        if getattr(self,'active_metrics',None):
            transfer=self.transfer
            percent=item.get('percent') if state=='downloading' else None;tail=getattr(self,'tail',False)
            parts=[('100%' if tail else f'{min(99,int(percent))}%')] if percent is not None else []
            total=transfer.get('overall_total') or transfer.get('total')
            downloaded=transfer.get('overall_downloaded') or transfer.get('downloaded')
            if total:parts.append(human_bytes(downloaded or 0)+' / '+human_bytes(total))
            self.active_metrics.setText(' · '.join(parts))
            details=[]
            if transfer.get('speed'):details.append(human_bytes(transfer['speed'])+'/s')
            eta=transfer.get('overall_eta',transfer.get('eta'))
            if eta is not None:details.append(tr('Restante: ')+duration_label(eta))
            self.active_metrics.setToolTip(' · '.join(details))

    def row_action(self,identity):
        item=self.model.get(identity) if self.model else None
        if not item:return
        if item['status']=='pending':
            try:self.model.remove_records([identity])
            except OSError as exc:self.error(str(exc));return
            self.window.clear_operation_feedback();self.refresh()
        elif item['status']=='running':self.window.cancel()
        elif item.get('path'):
            path=Path(item['path'])
            if path.is_dir():self.open_row_folder(identity)
            else:self.window.open_history_file(item)
        else:self.error(item.get('error') or tr('Cancelado'))

    def remove_row(self,identity):
        """r6: the X of a failed row (in the selector slot) - removes only when clicked."""
        try:self.model.remove_records([identity])
        except OSError as exc:self.error(str(exc));return
        self.window.clear_operation_feedback();self.refresh()

    def open_row_folder(self,identity):
        item=self.model.get(identity) if self.model else None
        if not item or not item.get('path'):return
        path=Path(item['path']);folder=path if path.is_dir() else path.parent
        if folder.is_dir():
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def row_menu(self, identity, control):
        item=self.model.get(identity) if self.model else None
        if not item:return
        menu=QMenu(self)
        if item.get('path'):menu.addAction(tr('Abrir pasta'),lambda:self.open_row_folder(identity))
        if item.get('error'):menu.addAction(tr('Detalhes da operação'),lambda:self.error(item['error']))
        if item['status'] in ('failed','cancelled') and item['job'].get('clip'):
            def retry():
                self.model.retry(identity);self.auto_run=True;self.user_paused=False;self.refresh();self.schedule()
            menu.addAction('Retomar trecho',retry)
        if item['status']!='running':
            def remove():
                try:self.model.remove_records([identity])
                except OSError as exc:self.error(str(exc));return
                self.window.clear_operation_feedback();self.refresh()
            menu.addAction(tr('Remover da lista'),remove)
        menu.exec(control.mapToGlobal(control.rect().bottomLeft()))

    def update_actions(self):
        if not self.model:return
        allowed={item['id'] for item in self.visible_items() if item['status']!='running'}
        self.selected_ids.intersection_update(allowed)
        count=len(self.selected_ids)
        self.remove_button.setText(tr('Remover selecionados ({count})').format(count=count))
        self.remove_button.setEnabled(count>0);self.remove_button.setVisible(count>0)
        self.selection_count.setText(tr('{selected} selecionados · {total} itens no total').format(selected=count,total=len(self.model.items)))

    def refresh(self):
        if not hasattr(self,'model'):return
        selected=self.selected_id();all_items=self.model.items if self.model else []
        items=self.visible_items();self.row_checks={}
        self.active_bar=None;self.active_badge=None;self.active_metrics=None
        self.heading.setText(tr('Downloads')+f' ({len(all_items)})')
        counts={status:sum(item['status']==status for item in all_items) for status in ('running','pending','completed','failed','cancelled')}
        if hasattr(self.window,'topbar'):self.window.topbar.set_queue(counts['running']+counts['pending'])  # v1.0.6
        for key,title in (('all','Todos'),('active','Em andamento'),('completed','Concluídos')):
            number=len(all_items) if key=='all' else counts['pending']+counts['running'] if key=='active' else counts['completed']
            self.filter_buttons[key].setText(tr(title)+f' ({number})')
        transfer_counts=dict(counts)
        if self.active_id and self.phase in ('analyzing','prepared','starting','processing','finishing'):
            transfer_counts['running']=max(0,counts['running']-1)
        summary=tr('{running} baixando · {pending} aguardando · {completed} concluídos').format(**transfer_counts)
        if self.active_id and transfer_counts['running']!=counts['running']:
            summary+=' · '+self.status_text(self.model.get(self.active_id))
        if counts['failed']:summary+=' · '+tr('{count} com erro').format(count=counts['failed'])
        if counts['cancelled']:summary+=' · '+tr('{count} cancelados').format(count=counts['cancelled'])
        self.summary.setText(summary)  # r6: counts kept for reading, never shown (no duplicate counters)
        narrow=self.width()<850
        self.table.setColumnWidth(1,170 if narrow else 210);self.table.setColumnWidth(2,68)
        self.table.setRowCount(len(items))
        pending=[item['id'] for item in all_items if item['status'] in ('running','pending')]
        # r6: rows whose content did not change keep their widgets; only changed rows
        # are rebuilt (refreshing 60 items used to recreate ~600 widgets, ~200 ms).
        cache=getattr(self,'_row_cache',{});row_ids=getattr(self,'_row_ids',[]);new_cache={};new_ids=[]
        for row,item in enumerate(items):
            identity=item['id'];job=item['job']
            signature=(item['title'],str(job.get('clip')),item['status'],self.status_text(item),identity==self.active_id,
                       display_state(item,self.active_id,self.phase),item.get('error'),identity in self.selected_ids,narrow,
                       item.get('resolution'),job.get('height'),item.get('size_bytes'),job.get('container'),job.get('kind'),
                       job.get('destination'),item.get('thumbnail'),item.get('path'),
                       pending.index(identity) if identity in pending else None)
            new_ids.append(identity)
            entry=cache.get(identity)
            if entry and entry['signature']==signature and row<len(row_ids) and row_ids[row]==identity:
                new_cache[identity]=entry
                if entry['check'] is not None:self.row_checks[identity]=entry['check']
                if identity==self.active_id:self.active_badge,self.active_metrics,self.active_bar=entry['active']
                if identity==selected:self.table.selectRow(row)
                continue
            from .partial_download import label as interval_label
            clip=item['job'].get('clip')
            title=QTableWidgetItem(item['title']+(' · '+interval_label(clip) if clip else ''));title.setData(Qt.ItemDataRole.UserRole,identity)
            self.table.setItem(row,0,title);self.table.setItem(row,1,QTableWidgetItem(self.status_text(item)))
            cell=QWidget();cell.setObjectName('queueCell');cell.setProperty('active',identity==self.active_id)
            # r6: the selector sits in a fixed slot centered between the row's left wall and
            # the thumbnail (same gap on both sides), clear of the completion/error outline.
            line=QHBoxLayout(cell);line.setContentsMargins(12,8,8,8);line.setSpacing(12)
            slot=QWidget();slot.setFixedSize(20,20);slot_layout=QHBoxLayout(slot);slot_layout.setContentsMargins(0,0,0,0)
            slot_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if item['status']=='failed':
                # A failed row stays (red) until the user removes it with this X.
                remove=compact(button('','close',lambda checked=False,identity=identity:self.remove_row(identity)),20)
                remove.setFixedSize(20,20);remove.setObjectName('historyAction');remove.setProperty('rowRemove',True)
                from .status_palette import _RAW
                remove.setIcon(icon('close',template=_RAW['failed']))
                remove.setToolTip(tr('Remover da lista'));remove.setAccessibleName(tr('Remover da lista')+': '+item['title'])
                slot_layout.addWidget(remove)
            else:
                check=QCheckBox();check.setAccessibleName(tr('Selecionar download')+': '+item['title'])
                check.setChecked(identity in self.selected_ids and item['status']!='running');check.setEnabled(item['status']!='running')
                check.toggled.connect(lambda checked,identity=identity:self.select_record(identity,checked))
                self.row_checks[identity]=check;slot_layout.addWidget(check)
            line.addWidget(slot)
            image=ThumbnailBox(64 if narrow else 72,36 if narrow else 40)
            image.set_image(self.window.thumbnails.cached(item.get('thumbnail')));self.window.thumbnails.load(item.get('thumbnail'),image.set_image);line.addWidget(image)
            text=QVBoxLayout();text.setSpacing(3)
            heading=ElideLabel(item['title']);heading.setObjectName('queueTitle');heading.setProperty('i18n_verbatim',True);heading.setToolTip(item['title'])
            text.addWidget(heading)
            height=item.get('resolution') or job.get('height')
            quality=str(height)+'p' if height else tr('Somente áudio') if job['kind']=='audio' else tr('Melhor disponível')
            parts=[job.get('container','').upper(),quality]
            if item.get('size_bytes'):parts.append(human_bytes(item['size_bytes']))
            meta=ElideLabel(' · '.join(parts));meta.setObjectName('muted');meta.setToolTip(job['destination']);text.addWidget(meta)
            line.addLayout(text,1);self.table.setCellWidget(row,0,cell)
            status_cell=QWidget();status_cell.setObjectName('queueCell');status_cell.setProperty('active',identity==self.active_id)
            status_layout=QVBoxLayout(status_cell);status_layout.setContentsMargins(6,10,10,10);status_layout.setSpacing(4);status_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            badge=label(self.status_text(item),'queueStatus');badge.setProperty('status',item['status']);badge.setWordWrap(False)
            colorize(badge,display_state(item,self.active_id,self.phase))
            badge.setToolTip(message(item.get('error') or ''));status_layout.addWidget(badge,0,Qt.AlignmentFlag.AlignLeft)
            if identity==self.active_id:
                self.active_badge=badge;self.active_metrics=ElideLabel('');self.active_metrics.setObjectName('muted')
                status_layout.addWidget(self.active_metrics)
                self.active_bar=QProgressBar();self.active_bar.setTextVisible(False);status_layout.addWidget(self.active_bar)
                # v1.0.3 (option A): the card's bottom line is the only progress element; the bar keeps
                # its values (accessibility, tests) but is not drawn, and keeps its space (no layout jump)
                policy=self.active_bar.sizePolicy();policy.setRetainSizeWhenHidden(True);self.active_bar.setSizePolicy(policy);self.active_bar.setVisible(False)
            elif item['status']=='pending':
                status_layout.addWidget(label(tr('Posição na fila: {position}').format(position=pending.index(identity)+1),'muted'))
            elif item.get('size_bytes'):status_layout.addWidget(label(human_bytes(item['size_bytes']),'muted'))
            self.table.setCellWidget(row,1,status_cell)
            actions=QWidget();buttons=QHBoxLayout(actions);buttons.setContentsMargins(0,0,0,0);buttons.setSpacing(3)
            glyph,tip=('trash',tr('Remover aguardando')) if item['status']=='pending' else ('close',tr('Cancelar')) if item['status']=='running' else  ('folder',tr('Abrir pasta')) if item.get('path') and Path(item['path']).is_dir() else ('play',tr('Abrir arquivo')) if item.get('path') else ('info',tr('Detalhes da operação'))
            action=compact(button('',glyph,lambda checked=False,identity=identity:self.row_action(identity)),28);action.setFixedWidth(28)
            action.setObjectName('historyAction');action.setToolTip(tip);action.setAccessibleName(tip);buttons.addWidget(action)
            extra=compact(button('','more',lambda:None),28);extra.setFixedWidth(28);extra.setObjectName('historyAction');extra.setToolTip(tr('Ações do download'));extra.setAccessibleName(tr('Ações do download'))
            extra.clicked.connect(lambda checked=False,identity=identity,control=extra:self.row_menu(identity,control));buttons.addWidget(extra)
            self.table.setCellWidget(row,2,actions)
            self.table.setRowHeight(row,64 if identity==self.active_id else 60)
            if identity==selected:self.table.selectRow(row)
            new_cache[identity]=dict(signature=signature,check=self.row_checks.get(identity),
                                     active=(self.active_badge,self.active_metrics,self.active_bar) if identity==self.active_id else None)
        self._row_cache=new_cache;self._row_ids=new_ids
        self.empty.setVisible(not bool(items));self.empty.setText(tr('Nenhum item neste filtro.') if all_items else tr('Adicione um vídeo ou uma playlist para começar.'))
        self.table.setVisible(bool(items));self._rows_min=sum(self.table.rowHeight(row) for row in range(min(4,len(items))))+2
        self.fit_height()
        self.toggle_button.setText(tr('Pausar fila') if self.auto_run else tr('Iniciar fila'));self.toggle_button.setObjectName('primary' if not self.auto_run else '')
        self.toggle_button.setEnabled(any(item['status']=='pending' for item in all_items) or self.active_id is not None)
        self.clear_button.setEnabled(any(item['status'] in ('completed','failed','cancelled') for item in all_items))
        self.ensure_running(all_items)
        self.add_button.setEnabled(self.model is not None)
        self.cancel_button.setVisible(bool(self.active_id));self.cancel_button.setEnabled(self.window.busy())
        self.window.add_url_button.setEnabled(self.model is not None)
        self.update_actions()
        if hasattr(self.window,'sync_download_hero'):self.window.sync_download_hero()
        if self.model:self.update_progress()
        # r5: jump to the active row only when a new download becomes active, not on
        # every refresh (it used to yank the list back while the user was scrolling).
        if self.active_id!=getattr(self,'_scrolled_for',None) and any(item['id']==self.active_id for item in items):self.table.scrollToTop()
        self._scrolled_for=self.active_id
        self.update_layout()
        self.sync_marks()
        if hasattr(self.window,'card_controller'):self.window.card_controller.refresh()

    def resizeEvent(self,event):
        super().resizeEvent(event);self.update_layout()

    def fit_height(self):
        """v1.0.4: the list uses the rest of the window (it was 4 rows tall with an empty half
        window below it). Never shorter than 4 rows; the page still scrolls on small windows."""
        if not self.table.isVisible() and self.table.rowCount()==0:
            return
        minimum=getattr(self,'_rows_min',0) or 2
        if getattr(self,'in_sheet',None) is not None:  # v1.0.6: inside the "Fila" panel
            # the list takes the free height of the panel (a fixed height computed while the list was still on
            # the other screen made it drift on the second opening)
            if self.table.minimumHeight()!=120 or self.table.maximumHeight()!=16777215:
                self.table.setMinimumHeight(120); self.table.setMaximumHeight(16777215)
            from PySide6.QtWidgets import QSizePolicy
            self.table.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
            return
        try:
            scroll=self.window.download_scroll;body=self.window.download_body
            top=self.mapTo(body,self.rect().topLeft()).y()
            margin=self.window.main_layout.contentsMargins().bottom()
            other=self.height()-self.table.height() if self.table.isVisible() else self.sizeHint().height()
            room=scroll.viewport().height()-top-other-margin
        except (AttributeError,RuntimeError):
            room=minimum
        height=max(minimum,room)
        if self.table.height()!=height or self.table.minimumHeight()!=height:self.table.setFixedHeight(height)

    def eventFilter(self,watched,event):
        from PySide6.QtCore import QEvent
        if event.type() in (QEvent.Type.Resize,QEvent.Type.LayoutRequest) and not getattr(self,'_fit_pending',False):
            self._fit_pending=True
            def run():
                self._fit_pending=False
                try:self.fit_height()
                except RuntimeError:pass
            QTimer.singleShot(0,run)
        return False
        if hasattr(self,'glows'):QTimer.singleShot(0,self.sync_marks)

    def update_layout(self):
        if not hasattr(self,'history_button'):return
        from PySide6.QtWidgets import QBoxLayout
        self.table.setColumnWidth(1,max(160,min(230,self.width()//4)))
        needed=sum(widget.fontMetrics().horizontalAdvance(widget.text())+58 for widget in
                   (self.toggle_button,self.remove_button,self.clear_button))+60
        self.actions.setDirection(QBoxLayout.Direction.TopToBottom if self.width()<needed else QBoxLayout.Direction.LeftToRight)
