from .theme import C, qss
from .i18n import message as translate_dialog_message
from .i18n import tr, message
import json
import os
import subprocess
import sqlite3
import sys
import uuid
from pathlib import Path
from PySide6.QtCore import QProcess, QTimer, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QFileDialog, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QProgressBar, QPlainTextEdit, QMessageBox, QFrame,
    QCheckBox, QToolButton, QScrollArea)
from .catalog import (validate_url, download_plan, automatic_selection,
                      available_resolutions, resolution_label)
from .desktop import checked_file, reveal_file
from .playlists import mixed_video_playlist
from .playlist_queue import QueueFile
from .paths import root, data_dir, media_tools, default_download_dir, app_icon
from .storage import Store


from .theme import STYLE
from .presentation import human_bytes, duration_label, platform_name
from .interface import build_interface
from .thumbnails import ThumbnailLoader
from .visuals import icon


class Collapsible(QWidget):
    def __init__(self, title):
        super().__init__()
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.setSpacing(4)
        self.toggle = QToolButton(text=title, checkable=True)
        self.toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle.setArrowType(Qt.ArrowType.RightArrow)
        layout.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignLeft)
        self.content = QWidget()
        self.body = QVBoxLayout(self.content); self.body.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.content)
        self.content.hide()
        self.toggle.toggled.connect(self.set_open)

    def set_open(self, opened):
        self.toggle.setChecked(opened)
        self.content.setVisible(opened)
        self.toggle.setArrowType(Qt.ArrowType.DownArrow if opened else Qt.ArrowType.RightArrow)


class Window(QMainWindow):
    def open_companion_assistant(self):
        from .companion_assistant import CompanionAssistant
        if not hasattr(self,'companion_assistant'):self.companion_assistant=CompanionAssistant(self)
        self.companion_assistant.show();self.companion_assistant.raise_()

    def __init__(self):
        super().__init__()
        self.setWindowIcon(QIcon(str(app_icon())))
        self.store = Store()
        from .i18n import set_locale
        set_locale(self.store.get('interface_language','pt_BR'))
        self.catalog = None
        self.catalog_url = None
        self.rows = []
        self.process = None
        self.buffer = ''
        self.job_path = None
        self.last_path = None
        self.received_result = False
        self.cancelled = False
        self.playlist = None
        self.queue_active = False
        self.queue_manifest = None
        self.queue_directory = None
        self.current_item = ''; self.current_item_info = None
        self.active_job = {}
        self.operation_key = uuid.uuid4().hex
        self.operation_state = 'idle'
        self.history_error = ''
        self.current_history_id = None
        self.completed_history_ids = {}
        self.preview_token = 0
        self.url_revision = 0
        self.analysis_revision = None
        self.pending_url = None
        self.preview_state = 'idle'
        self._closing = False
        self.thumbnails = ThumbnailLoader(self)
        from .version import window_title
        self.setWindowTitle(window_title())
        self.setMinimumSize(850, 480)
        screen = self.screen().availableGeometry()
        self.resize(min(1448, max(850, screen.width()-64)), min(1048, max(480, screen.height()-64)))
        build_interface(self, Collapsible)
        from .transcription_view import TranscriptionPage
        self.transcription_page = TranscriptionPage(self)
        self.pages.addWidget(self.transcription_page)
        from .images_view import ImagesPage  # v1.0.5: Imagens (index 5)
        self.images_page = ImagesPage(self)
        self.pages.addWidget(self.images_page)
        from .chat_download import ChatDownloadPage  # v1.0.6: Baixar as a conversation (index 6)
        self.chat_download = ChatDownloadPage(self)
        self.pages.addWidget(self.chat_download)
        self.pages.setCurrentWidget(self.chat_download)
        from . import settings_panel, completion_glow   # v1.0.6: Configurações v2
        completion_glow.set_user_reduce(self.store.get('reduce_motion', '0') == '1')
        from . import backdrop; backdrop.install(self)   # c032: the background texture (Configurações → Fundo)
        settings_panel.install(self)
        self._last_section = 'download'
        if self.store.get('open_section', 'download') == 'last' and self.store.get('last_section', '') in ('images', 'transcribe', 'history'):
            QTimer.singleShot(0, lambda: self.navigate(self.store.get('last_section')))
        self.build_download_hero()
        from PySide6.QtCore import QTimer as _QTimer
        _QTimer.singleShot(1500, lambda: __import__('app.sounds', fromlist=['warm']).warm())  # v1.0.4
        self.kind.currentIndexChanged.connect(self.change_kind)
        self.container.currentIndexChanged.connect(self.rebuild_qualities)
        self.quality.currentIndexChanged.connect(self.render_formats)
        self.url.textChanged.connect(self.url_changed)
        self.auto_timer = QTimer(self); self.auto_timer.setSingleShot(True); self.auto_timer.setInterval(1100)
        self.auto_timer.timeout.connect(self.auto_analyze)
        self.change_kind()
        from .analyzed_card import CardController
        self.card_controller=CardController(self)
        self.refresh_resume()
        self.sync_operation_view()
        self.update_preview()
        QTimer.singleShot(8000, self.auto_cleanup)  # r6: old temporary data, in the background

    # r6: temporary data -------------------------------------------------------------
    def kept_partials(self):
        q = getattr(self, 'download_queue', None)
        items = q.model.items if q is not None and q.model is not None else []
        return {item['job']['clip']['task_id'] for item in items
                if item['job'].get('clip') and item['status'] != 'completed'}

    def auto_cleanup(self):
        if self._closing: return
        import threading
        from .storage_cleanup import candidates, remove
        busy = self.busy(); keep = self.kept_partials(); data = data_dir()
        def run():
            try: remove(candidates(data, auto=True, busy=busy, keep_partial=keep), data)
            except OSError: pass
        threading.Thread(target=run, name='horizon-cleanup', daemon=True).start()

    def refresh_storage(self):
        from .storage_cleanup import summary, human
        try: values = summary(data_dir())
        except OSError: self.storage_label.setText('—'); return
        self.storage_label.setText(tr('Podem ser liberados: {removable}. Transcrições salvas (texto e áudio para ouvir trechos): {kept}.')
                                   .format(removable=human(values['removable']), kept=human(values['transcriptions'])))
        self.storage_button.setEnabled(values['removable'] > 0)

    def clean_storage(self):
        from .storage_cleanup import candidates, remove, human
        if self.busy() or self.transcription_page.busy():
            QMessageBox.information(self, tr('Operação em andamento'), tr('Aguarde as operações em andamento terminarem para limpar os dados temporários.'))
            return
        items = candidates(data_dir(), auto=False, busy=False, keep_partial=self.kept_partials())
        freed, errors = remove(items, data_dir())
        self.refresh_storage(); self.refresh_resume()
        self.storage_label.setText(self.storage_label.text() + ' ' + tr('Liberado agora: {freed}.').format(freed=human(freed)))

    def change_interface_language(self):
        from .i18n import locale,set_locale,retranslate_tree,canonical
        previous=locale();selected=self.interface_language.currentData()
        tail=(self.stage.text()[len(self.current_item):] if self.current_item and self.stage.text().startswith(self.current_item) else None)
        set_locale(selected);retranslate_tree(self,previous)
        if self.queue_active and getattr(self,'current_item_info',None):
            position,total,title=self.current_item_info
            self.current_item=tr('Vídeo ')+f'{position}/{total} • {title}'
            if tail is not None:self.stage.setText(self.current_item+message(canonical(tail,previous)))
        self.history_page.refresh();self.update_download_state();self.sync_operation_view();self.refresh_resume()
        self.store.set('interface_language',selected)
        self._layout_mode=None;self.apply_layout_size()
        self.transcription_page.update_layout_size()
        self.transcription_page.render_metadata()
        self.transcription_page.render_project()
        self.transcription_page.update_progress_values()
        self.download_queue.refresh()

    def busy(self):
        return self.process is not None

    # v1.0.6: top bar actions
    def new_conversation(self):
        page = self.pages.currentWidget()
        if page is getattr(self, 'chat_download', None): page.new_conversation()
        elif page is getattr(self, 'images_page', None) and hasattr(page, 'new_conversation'): page.new_conversation()
        elif page is getattr(self, 'transcription_page', None):
            if getattr(page, 'chat', None) is not None:
                from .transcription_chat import new_conversation
                new_conversation(page)
            else:
                from . import transcription_hero
                try: transcription_hero.new_transcription(page)
                except Exception: pass
        else:
            self.navigate('download'); self.chat_download.new_conversation()

    def show_queue_sheet(self):
        from .queue_sheet import QueueSheet
        sheet = getattr(self, '_queue_sheet', None)
        if sheet is None: sheet = self._queue_sheet = QueueSheet(self)
        sheet.toggle()

    def mark_history_new(self):
        # c048c (user, 05/12): the dot only on the tools (Baixar, Imagens, Transcrever), not on Histórico - kept, unused
        if False and hasattr(self, 'topbar') and self.pages.currentWidget() is not self.history_page:
            self.topbar.switcher.tabs['history'].set_dot(True)

    def toggle_theme(self, mode=None):
        """r6: the Horizonte logo switches light/dark live, with the reveal animation.
        v1.0.4: from pink, a click goes back to dark; `mode` is used by the Companion."""
        from .theme_toggle import toggle
        from . import theme
        target = toggle(self, mode)
        try: theme.save_appearance(target)
        except OSError: pass
        if hasattr(self, 'appearance'):
            from PySide6.QtCore import QSignalBlocker
            with QSignalBlocker(self.appearance): self.appearance.setCurrentIndex(max(0, self.appearance.findData(target)))
        self.sync_companion_theme()

    def hold_theme(self):
        """v1.0.4 easter egg: holding the logo for 3 s turns the whole app pink (and its sounds)."""
        from .theme_toggle import toggle
        from . import theme, sounds
        if theme.mode() == 'pink': return
        toggle(self, 'pink')
        try: theme.save_appearance('pink')
        except OSError: pass
        sounds.play('pink_on', self.store, force=True)
        self.sync_companion_theme()

    def sync_companion_theme(self):
        """v1.0.4: the Companion follows the app's look (it reads it with every status poll)."""
        try:
            from . import theme
            self.store.set('companion_theme', theme.mode())
        except Exception:
            pass

    def navigate(self, page):
        if getattr(self, '_navigating', False): return  # r3: setChecked below re-enters via 'toggled'
        self._navigating = True
        try: self._navigate(page)
        finally: self._navigating = False

    def _navigate(self, page):
        index = {'download': 6, 'classic': 0, 'history': 1, 'settings': 2, 'about': 3, 'transcribe': 4, 'images': 5}[page]
        if hasattr(self, 'topbar') and page != 'classic': self.topbar.set_section(page)
        if page in ('download', 'images', 'transcribe', 'history'):
            self._last_section = page
            if hasattr(self, 'store'): self.store.set('last_section', page)
        if page == 'history' and hasattr(self, 'topbar'): self.topbar.switcher.tabs['history'].set_dot(False)
        if hasattr(self, 'topbar') and hasattr(self.topbar, 'work'): self.topbar.work.opened(page)   # c048: its dot was seen
        page = 'download' if page == 'classic' else page
        changed = self.pages.currentIndex() != index
        old = self.page_picture() if changed else None   # c038: the page that leaves, as a picture
        self.pages.setCurrentIndex(index)
        for name, button in self.nav_buttons.items():
            button.setChecked(name == page)
            from .visuals import icon
            button.setIcon(icon({'download':'download','history':'history','settings':'settings','about':'info','transcribe':'waveform','images':'image'}[name],
                                template='#62e9ad' if name == page else '#a4b6ca'))
        if page == 'history':
            if changed: self.history_page.mark_seen()  # v1.0.6: "novo" = since the last visit
            self.history_page.refresh()
        if page == 'images' and hasattr(self, 'images_page'): self.images_page.refresh()
        if page == 'settings' and hasattr(self, 'storage_label'): self.refresh_storage()
        if changed: self.swap_page(old)

    def page_picture(self):
        if os.environ.get('QT_QPA_PLATFORM') == 'offscreen' or not self.isVisible(): return None
        from PySide6.QtCore import QPoint, QRect
        return self.grab(QRect(self.pages.mapTo(self, QPoint(0, 0)), self.pages.size()))

    def swap_page(self, old):
        """c038 (canvas "Pulos parte 2"): the old page leaves, then the new one comes up 6 px - pictures over an
        opaque floor (safe on the Mac: no opacity effect), never the two pages half see-through together."""
        from .chat_widgets import PageSwap, calm
        if old is None or old.isNull() or calm(): return
        from PySide6.QtCore import QEvent, QPoint, QRect, QTimer
        from PySide6.QtWidgets import QApplication
        rect = QRect(self.pages.mapTo(self, QPoint(0, 0)), self.pages.size())
        # c055 (user, 05/12): the cards "moved" the first time a tool came back - its picture was taken before the page
        # had been polished and laid out (first show), so the picture and the real page differed. The old page's
        # picture covers for one turn; then the new one is pictured as it really is.
        swap = PageSwap(self, rect, old, None); self._page_swap = swap
        def shoot():
            try:
                page = self.pages.currentWidget()
                if page is not None: page.ensurePolished()
                QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
                swap.hide(); swap.new = self.grab(rect); swap.show(); swap.raise_(); swap.run()
            except RuntimeError:
                pass
        QTimer.singleShot(0, shoot)

    def fade_in_page(self, widget):
        """r3: short cross-fade so page changes do not 'jump'."""
        if widget is None or os.environ.get('QT_QPA_PLATFORM') == 'offscreen': return
        from .chat_widgets import fades
        if not fades(): return   # v1.0.6.1: on the Mac the page fade crashed Qt (nested opacity effects)
        from PySide6.QtCore import QPropertyAnimation, QEasingCurve
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        effect = QGraphicsOpacityEffect(widget); widget.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b'opacity', self)
        from .motion import QUICK, smooth
        animation.setDuration(QUICK); animation.setStartValue(0.0); animation.setEndValue(1.0)
        animation.setEasingCurve(smooth())   # c037
        animation.finished.connect(lambda: widget.setGraphicsEffect(None))
        animation.start(); self._page_animation = animation

    def save_settings_destination(self):
        if self.busy() or self._closing: return
        value = self.settings_destination.text().strip()
        if value:
            self.destination.setText(value); self.store.set('destination', value)
        else: self.settings_destination.setText(self.destination.text())

    def audio_shortcut(self):
        if self.busy(): return
        self.navigate('download'); self.kind.setCurrentIndex(self.kind.findData('audio'))
        self.container.setFocus()

    def redownload_current(self):
        self.prepare_redownload(self.active_job.get('url') or self.catalog_url or self.url.text())

    def redownload_history(self, record):
        if self.busy():return
        if hasattr(self,'card_controller'):self.card_controller.allow_repeat()
        self.partial_controls.restore(record)
        self._partial_repeat_record=record if record.get('partial_json') else None
        self.prepare_redownload(record['source_url'])

    def prepare_redownload(self, url):
        if self.busy(): return
        self.navigate('download'); self.url.setText(url); self.auto_timer.stop()
        self.analyze()  # Re-analyze expired URLs and allow options before any download.

    def build_download_hero(self):
        """v1.0.5: AI-assistant style start of Baixar — only the headline and the link bar until
        something is analysed or added; the analysis card and the list then fade in."""
        from .hero_flow import HeroFlow
        from .interface import compact
        from PySide6.QtWidgets import QPushButton
        self.hero_list_button = compact(QPushButton(), 26); self.hero_list_button.setObjectName('ghost')
        self.hero_list_button.clicked.connect(lambda: self.leave_download_hero())
        self.download_hero = HeroFlow(self.download_scroll.viewport(), self.main_layout, self.entry_panel,
                                      tr('O que você quer baixar?'),
                                      tr('Vídeos, playlists e músicas do YouTube, Instagram, Vimeo e outros sites.'),
                                      [self.preview_card, self.download_queue], width=720, extra=self.hero_list_button,
                                      margin=self.main_layout.contentsMargins().left() + self.main_layout.contentsMargins().right())
        self.download_hero.on_reveal = lambda: (self.download_queue.fit_height(), self.download_queue.update_layout())
        self.new_download_button = compact(QPushButton(tr('Novo download')), 28); self.new_download_button.setObjectName('ghost')
        self.new_download_button.setIcon(icon('plus')); self.new_download_button.clicked.connect(self.new_download)
        self.download_header.extra.addStretch(1); self.download_header.extra.addWidget(self.new_download_button)
        items = self.download_queue.model.items if self.download_queue.model else []
        if not items: self.download_hero.enter(animate=False)
        self.sync_download_hero()

    def sync_download_hero(self):
        hero = getattr(self, 'download_hero', None)
        if hero is None: return
        count = len(self.download_queue.model.items) if self.download_queue.model else 0
        if hero.hero and count and not getattr(self, '_hero_by_user', False) and hero._anim is None:
            hero.leave(animate=False)  # items arrived on their own (restored, external): show the list
        self.new_download_button.setVisible(not hero.hero)
        self.hero_list_button.setText(tr('Ver a lista de downloads ({count})').format(count=count))
        self.hero_list_button.setVisible(hero.hero and count > 0)

    def leave_download_hero(self):
        hero = getattr(self, 'download_hero', None)
        self._hero_by_user = False
        if hero is not None and hero.hero:
            hero.leave(animate=self.isVisible()); self.sync_download_hero()

    def new_download(self):
        """Back to the start screen: the link is cleared; the queue keeps running underneath."""
        if self.busy() and not self.download_queue.active_id: return
        self.auto_timer.stop(); self.url.clear(); self._hero_by_user = True
        self.download_hero.enter(); self.sync_download_hero(); self.url.setFocus()

    def redownload_image(self, record):
        """v1.0.5: an image in the history is re-analyzed on the Imagens page (never auto-saved)."""
        if hasattr(self, 'images_page') and record.get('source_url'): self.images_page.open_link(record['source_url'])

    def open_history_file(self, record):
        if record.get('content_type') == 'transcription':   # c036: a transcription opens in the app, ready to review
            try:
                import json as _json
                project = (_json.loads(record.get('partial_json') or '{}') or {}).get('project')
            except (TypeError, ValueError): project = None
            if project and Path(project).is_file() and not self.transcription_page.busy():
                self.navigate('transcribe'); self.transcription_page.load_project(project); return
        try:
            path = checked_file(record['path'])
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                raise RuntimeError(tr('O macOS não conseguiu abrir o arquivo. Verifique o aplicativo padrão.') if sys.platform=='darwin' else tr('O Windows não conseguiu abrir o arquivo. Verifique o aplicativo padrão.'))
        except (OSError, RuntimeError) as exc:
            QMessageBox.warning(self, tr('Arquivo indisponível'), translate_dialog_message(str(exc))); self.history_page.refresh()

    def open_history_folder(self, record):
        try: reveal_file(record['path'])
        except OSError as exc:
            QMessageBox.warning(self, tr('Arquivo indisponível'), translate_dialog_message(str(exc))); self.history_page.refresh()

    def remove_history(self, record):
        try: self.store.remove_history(record['id'])
        except sqlite3.Error as exc:
            QMessageBox.warning(self, tr('Histórico indisponível'), translate_dialog_message(tr('Não foi possível remover o registro: ') + str(exc))); return
        self.history_page.refresh()
        if self.current_history_id == record['id']:
            self.current_history_id = None; self.remove_current_button.setEnabled(False)

    def remove_current_history(self):
        if not self.current_history_id: return
        record = self.store.history_item(self.current_history_id)
        if record: self.remove_history(record)

    def record_completion(self, item):
        metadata = dict(item.get('metadata') or {})
        metadata.setdefault('source_url', self.active_job.get('url') or self.catalog_url or self.url.text())
        metadata.setdefault('platform', platform_name(metadata['source_url']))
        metadata.setdefault('content_type', self.active_job.get('kind') or self.kind.currentData())
        metadata.setdefault('height', item['verification'].get('height'))
        if self.catalog and self.catalog_url == metadata['source_url']:
            if not metadata.get('thumbnail_url'): metadata['thumbnail_url'] = self.catalog.get('thumbnail')
            if not metadata.get('author'): metadata['author'] = self.catalog.get('author')
        key = (metadata['partial']['clip']['task_id'] if metadata.get('partial') else self.operation_key) + ':' + os.path.normcase(str(Path(item['path']).resolve()))
        try:
            self.current_history_id = self.store.record_verified(key, item.get('title'), item['path'], item['verification'], metadata)
            self.completed_history_ids[os.path.normcase(str(Path(item['path']).resolve()))] = self.current_history_id
            if self.pages.currentIndex() == 1: self.history_page.refresh()
            elif self.current_history_id: self.mark_history_new()  # v1.0.6: green dot on Histórico
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.history_error = str(exc)
            self.log.appendPlainText(message(tr('O arquivo foi salvo, mas não foi possível atualizar o histórico: ') + str(exc)))

    def update_preview(self):
        self.display_preview(self.catalog or self.playlist or {}, self.catalog_url or (self.playlist or {}).get('url'))
        self.update_preview_size()

    def display_preview(self, catalog, source_url=None):
        """Present metadata already returned by the worker; never re-extract it."""
        self.displayed_catalog=catalog
        self.preview_state = 'ready' if catalog else 'idle'
        visible=bool(catalog)
        self.preview_metadata.setVisible(visible);self.thumbnail.setVisible(visible)
        for widget in (self.author,self.details,self.file_size,self.platform):
            widget.setVisible(visible)
        self.title.setProperty('i18n_verbatim',bool(catalog))
        self.author.setProperty('i18n_verbatim',bool(catalog))
        self.preview_token += 1
        token = self.preview_token
        self.title.setText(catalog.get('title') or tr('Seu próximo download começa com um link.'))
        self.title.setToolTip(catalog.get('title', self.title.text()))
        self.author.setText(catalog.get('author') or (tr('Autor não informado') if catalog else tr('A prévia aparecerá depois da análise.')))
        self.author.setToolTip(self.author.text())
        self.details.setText(message('◷  ' + duration_label(catalog['duration']) if catalog.get('duration') is not None else '—'))
        self.platform.setText(message(('Playlist · ' if catalog.get('items') is not None else '')+platform_name(source_url, catalog.get('extractor')) if catalog else tr('Vídeo')))
        if catalog.get('items') is not None:self.details.setText(tr('{count} itens').format(count=catalog.get('count',len(catalog['items']))))
        self.thumbnail.set_duration(duration_label(catalog['duration']) if catalog.get('duration') is not None else '')
        self.thumbnail.set_image(None)
        thumbnail = catalog.get('thumbnail')
        if thumbnail:
            def loaded(image):
                if token == self.preview_token:self.thumbnail.set_image(image)
                if hasattr(self,'download_queue'):self.download_queue.refresh()
            self.thumbnails.load(thumbnail, loaded)
        else: self.thumbnails.cancel()

    def reset_preview(self, state='idle'):
        """Invalidate metadata and image callbacks without touching a running job."""
        self.catalog = None; self.catalog_url = None; self.playlist = None
        self.rows = []; self.table.setRowCount(0); self.playlist_table.setRowCount(0)
        self.selection_summary.setText(''); self.validation.hide()
        self.playlist_panel.hide()
        self.display_preview({})
        self.file_size.setText('')
        self.preview_state = state
        if state in ('pending', 'loading', 'error'):
            self.preview_metadata.show()
            self.title.setText(tr('Analisando o vídeo…') if state == 'loading' else
                               tr('Não foi possível analisar o endereço. Consulte os detalhes da operação.') if state == 'error' else
                               tr('A prévia aparecerá depois da análise.'))
            self.title.setToolTip(''); self.author.setText(''); self.author.setToolTip('')
            self.details.setText(''); self.platform.setText('')
        self.download_button.setEnabled(False)

    def current_analysis(self):
        return (self.analysis_revision == self.url_revision
                and self.pending_url == self.url.text().strip())

    def update_preview_size(self):
        if not hasattr(self, 'file_size'): return
        size = None
        if getattr(self,'displayed_catalog',None) is not self.catalog:
            self.file_size.setText('—');return
        if self.operation_state == 'success' and self.last_path and Path(self.last_path).is_file():
            try: size = Path(self.last_path).stat().st_size
            except OSError: pass
        if size is None:
            try:
                _, plan = self.selected_download()
                parts = plan.get('parts', [])
                if parts and all(part.get('size') for part in parts): size = sum(part['size'] for part in parts)
            except ValueError: pass
        self.file_size.setText(message(human_bytes(size) if size is not None else '—'))
        if hasattr(self,'card_summary'):
            parts=[tr('Original (sem recodificar)') if self.container.currentData()=='original' else self.container.currentText()]
            if self.kind.currentData()=='video' and self.quality.currentText():parts.append(self.quality.currentText())
            if size is not None:parts.append('≈ '+human_bytes(size))
            clip=self.partial_controls.duration.text() if self.partial_controls.mode.currentIndex()==1 else ''
            if clip:parts.append(clip)
            self.card_summary.setText(' · '.join(part for part in parts if part))

    def sync_operation_view(self):
        if not hasattr(self, 'status_icon'): return
        state = self.operation_state
        self.status_icon.set_state(state)
        captions = {'idle':tr('Cole um link, escolha as opções e comece.'),
            'analyzing':tr('Buscando as opções disponíveis na origem.'), 'ready':tr('Escolha a qualidade, o formato e inicie o download.'),
            'downloading':tr('Acompanhe a transferência do arquivo.'), 'processing':tr('Preparando e verificando o arquivo final.'),
            'success':tr('Arquivo salvo com sucesso em seu computador.'),
            'error':tr('Os detalhes da operação estão disponíveis abaixo.'),
            'cancelled':tr('Os arquivos concluídos foram preservados.')}
        self.operation_caption.setText(message(tr('Arquivo salvo. Não foi possível atualizar o histórico.')
            if state == 'success' and self.history_error else captions.get(state, '')))
        self.download_button.setVisible(state != 'success')
        self.repeat_button.setVisible(state == 'success'); self.repeat_button.setEnabled(not self.busy())
        self.remove_current_button.setVisible(state == 'success')
        self.remove_current_button.setEnabled(bool(self.current_history_id))
        self.cancel_button.setVisible(self.busy())
        self.audio_option.setEnabled(not self.busy())
        if hasattr(self,'card_controller'):self.card_controller.refresh()
        self.settings_destination.setEnabled(not self.busy()); self.settings_folder_button.setEnabled(not self.busy())
        self.advanced.toggle.hide()
        self.advanced.setVisible(self.advanced.toggle.isChecked() and not bool(self.playlist))
        self.operation_details.setVisible(self.operation_details.toggle.isChecked())
        self.folder_button.setVisible(bool(self.last_path or self.queue_directory))
        self.open_button.setVisible(bool(self.last_path))
        self.progress_card.hide()
        if hasattr(self,'card_controller'):self.card_controller.refresh()
        self.analysis_options.setVisible(bool(self.playlist) or self.advanced.toggle.isChecked())
        self.apply_layout_size()
        self.update_preview_size()

    def apply_layout_size(self):
        if not hasattr(self, 'other_cards_layout'): return
        compact = self.width() < 1180
        short = compact or (self.kind.currentData()=='audio' and getattr(self,'_audio_short_width',None)==self.width())
        if self.quality.count():self.quality.setItemText(0, getattr(self,'_best_quality_label',None) or tr('Melhor' if short else 'Melhor disponível'))
        self.kind.setItemText(1,tr('Áudio'))  # v1.0.4: Vídeo / Áudio
        if self.kind.currentData()=='audio' and self.container.count() and self.container.itemData(0)=='original':
            self.container.setItemText(0,tr('Original' if short else 'Original (sem recodificar)'))
            self.container.setItemData(0,tr('Original (sem recodificar)'),Qt.ItemDataRole.ToolTipRole)
        mode = (self.width(),self.kind.currentData(),self.container.currentData(),self.quality.currentText(),self.partial_controls.mode.currentText(),self.width()<950, self.width()<1000, self.width()<1050, compact,
                self.height()>=820, self.height()>=700,self.width()>=1550,short,len(QApplication.instance().styleSheet() if QApplication.instance() else ''))
        if getattr(self, '_layout_mode', None) == mode: return
        self._layout_mode = mode
        small = self.width() < 1000
        self.sidebar.setFixedWidth(168 if small else 216)
        side=16 if small else 20 if compact else 24
        self.main_layout.setContentsMargins(side, 20, side, 20)
        thumb_width,thumb_height=(240,135) if self.width()>=1180 else (208,117)
        self.thumbnail.setFixedSize(thumb_width,thumb_height)
        self.open_button.setText(message(tr('Abrir arquivo') if compact else tr('Reproduzir arquivo')))
        self.remove_current_button.setFixedWidth(30)
        from PySide6.QtWidgets import QBoxLayout
        self.settings_destination_row.setDirection(QBoxLayout.Direction.TopToBottom if self.settings_scroll.viewport().width()<560 else QBoxLayout.Direction.LeftToRight)
        for widget in self.preference_fields:self.controls_layout.removeWidget(widget)
        columns=5
        for index,widget in enumerate(self.preference_fields):self.controls_layout.addWidget(widget,index//columns,index%columns)
        # v1.0.4 (card v2): Vídeo/Áudio, Completo/Trecho, resolução, formato, destino, then the action
        for index,stretch in enumerate((113,137,104,82,90)):self.controls_layout.setColumnStretch(index,stretch)
        self.controls_layout.setColumnStretch(columns,0)
        self.thumbnail_actions.setFixedWidth(thumb_width)
        from PySide6.QtWidgets import QStyleOptionComboBox,QStyle
        from PySide6.QtCore import QRect
        from .theme import style_of
        def measure():
            for widget in (self.kind,self.quality,self.container,self.partial_controls.mode):
                widget.ensurePolished();option=QStyleOptionComboBox();widget.initStyleOption(option);option.rect=QRect(0,0,1000,28)
                edit=style_of(widget).subControlRect(QStyle.ComplexControl.CC_ComboBox,option,QStyle.SubControl.SC_ComboBoxEditField,widget)
                text=widget.currentText()
                if widget is self.partial_controls.mode:text=max(('Completo','Trecho'),key=widget.fontMetrics().horizontalAdvance)
                icon_width=option.iconSize.width()+4 if not option.currentIcon.isNull() else 0
                widget.setMinimumWidth(widget.fontMetrics().horizontalAdvance(text)+1000-edit.width()+icon_width+2)
            segments=[x for x in (getattr(self,'kind_segments',None),getattr(self,'partial_segments',None)) if x is not None]
            for x in segments:x.setMinimumWidth(x.minimum_width())
            combos=(self.quality,self.container) if segments else (self.kind,self.quality,self.container,self.partial_controls.mode)
            folder=max(120,self.destination_button.sizeHint().width()) if segments else 120
            return sum(x.minimumWidth() for x in (*segments,*combos))+folder+40+20+self.enqueue_button.sizeHint().width()+10
        required=measure()
        side_space=self.width()-(0 if self.sidebar.isHidden() else self.sidebar.width())-self.main_layout.contentsMargins().left()-self.main_layout.contentsMargins().right()-thumb_width-52
        if required>side_space and not short and self.kind.currentData()=='audio':
            # v1.0.3: audio choices keep the same place as video ones (beside the thumbnail); shorter labels first
            self._audio_short_width=self.width()
            if self.quality.count():self.quality.setItemText(0,getattr(self,'_best_quality_label',None) or tr('Melhor'))
            if self.container.count() and self.container.itemData(0)=='original':self.container.setItemText(0,tr('Original'))
            required=measure()
            self._layout_mode=mode[:-2]+(True,mode[-1])
        if required>side_space:self.preview_layout.insertWidget(1,self.quick_preferences)
        else:self.preview_info_layout.insertWidget(1,self.quick_preferences)
        # v1.0.4 (card v2): "Adicionar à fila" closes the options row; on a window too narrow for the
        # whole row it goes back to the card footer (never past the window edge)
        full_space=self.width()-(0 if self.sidebar.isHidden() else self.sidebar.width())-self.main_layout.contentsMargins().left()-self.main_layout.contentsMargins().right()-34
        self.controls_layout.removeWidget(self.enqueue_button);self.card_footer.removeWidget(self.enqueue_button)
        if required<=(side_space if required<=side_space else full_space):
            self.controls_layout.addWidget(self.enqueue_button,0,columns,Qt.AlignmentFlag.AlignVCenter)
        else:
            self.card_footer.addWidget(self.enqueue_button)
        self.other_cards_layout.setDirection(QBoxLayout.Direction.TopToBottom if self.width() < 1050 else QBoxLayout.Direction.LeftToRight)
        self.actions_layout.setDirection(QBoxLayout.Direction.TopToBottom if self.download_scroll.viewport().width() < 900 else QBoxLayout.Direction.LeftToRight)
        self.metadata_row.setSpacing(10)
        self.sidebar.layout().activate(); self.sidebar.position_decoration()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.apply_layout_size()

    def set_busy(self, busy):
        adding=bool(self.download_queue.active_id)
        for widget in (self.url,self.paste_button,self.kind,self.container,self.destination,self.destination_button):
            widget.setEnabled(not busy or adding)
        for widget in (self.analyze_button,self.table,self.manual):widget.setEnabled(not busy)
        self.cancel_button.setEnabled(busy)
        for widget in (self.playlist_table, self.select_all_button, self.select_none_button): widget.setEnabled(not busy)
        self.refresh_resume()
        self.quality.setEnabled((not busy or adding) and self.kind.currentData() == 'video')
        self.update_download_state()
        self.sync_operation_view()
        if self.pages.currentIndex() == 1: self.history_page.refresh()

    def paste(self):
        text=QApplication.clipboard().text().strip()
        if len(text.splitlines())>1:
            self.download_queue.show_batch();self.download_queue.input.setPlainText(text)
        else:self.url.setText(text)

    def url_changed(self):
        self.auto_timer.stop()
        self.url_revision += 1
        if not self.catalog and not self.playlist:self.reset_preview('pending' if self.url.text().strip() else 'idle')
        if hasattr(self,'card_controller'):self.card_controller.refresh()
        if not self.busy():
            self.operation_state = 'idle'
            self.sync_operation_view()

    def auto_analyze(self):
        if self.busy() or self.url.text().strip() == self.catalog_url: return
        try: validate_url(self.url.text())
        except ValueError: return
        self.analyze()

    def choose_destination(self):
        if self.busy() and not self.download_queue.active_id: return
        path = QFileDialog.getExistingDirectory(self, tr('Escolher pasta de destino'), self.destination.text())
        if path:
            self.destination.setText(path); self.store.set('destination', path)

    def selected_playlist_indices(self):
        if not self.playlist: return []
        return [entry['index'] for row, entry in enumerate(self.playlist['items'])
                if entry['available'] and self.playlist_table.item(row, 0)
                and self.playlist_table.item(row, 0).checkState() == Qt.CheckState.Checked]

    def select_playlist_items(self, checked):
        if self.busy() or not self.playlist: return
        self.playlist_table.blockSignals(True)
        for row, entry in enumerate(self.playlist['items']):
            self.playlist_table.item(row, 0).setCheckState(
                Qt.CheckState.Checked if checked and entry['available'] else Qt.CheckState.Unchecked)
        self.playlist_table.blockSignals(False); self.update_download_state()

    def show_playlist(self, playlist, selected=None):
        self.playlist = playlist; self.catalog = None; self.catalog_url = None
        self.partial_controls.mode.setCurrentIndex(0)
        self.title.setText(playlist['title'])
        self.details.setText(message(f"Playlist • {playlist['count']}{tr(' itens encontrados')}"))
        self.playlist_panel.show(); self.advanced.hide()
        self.playlist_table.blockSignals(True)
        self.playlist_table.setRowCount(len(playlist['items']))
        for row, entry in enumerate(playlist['items']):
            check = QTableWidgetItem()
            check.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable if entry['available'] else Qt.ItemFlag.NoItemFlags)
            check.setCheckState(Qt.CheckState.Checked if entry['available'] and (selected is None or entry['index'] in selected) else Qt.CheckState.Unchecked)
            self.playlist_table.setItem(row, 0, check)
            for col, value in enumerate((str(entry['index']), entry['title'], 'Pronto' if entry['available'] else tr('Indisponível')), 1):
                self.playlist_table.setItem(row, col, QTableWidgetItem(value))
        self.playlist_table.blockSignals(False)
        self.rebuild_qualities()

    def set_playlist_status(self, index, status, error=None, skipped=False):
        if not self.playlist: return
        labels = {'pending': tr('Pendente'), 'running': tr('Baixando'), 'verified': tr('Já verificado') if skipped else tr('Verificado'), 'failed': tr('Erro')}
        for row, entry in enumerate(self.playlist['items']):
            if entry['index'] == index:
                self.playlist_table.blockSignals(True)
                self.playlist_table.item(row, 3).setText(message(labels.get(status, status)))
                if error: self.playlist_table.item(row, 3).setToolTip(message(error))
                self.playlist_table.blockSignals(False)
                return

    def refresh_resume(self):
        pending = QueueFile.latest_pending()
        self.resume_button.setVisible(pending is not None)
        self.resume_button.setEnabled(pending is not None and not self.busy())
        if pending:
            self.resume_button.setToolTip(tr('Retomar: ') + pending.state['playlist']['title'])
        else:
            self.resume_button.setToolTip('')

    def clear_operation_feedback(self):
        if self.busy(): return
        self.operation_state='idle'; self.history_error=''
        self.stage.setText(tr('Cole um link, escolha as opções e comece.'))
        self.metrics.clear(); self.progress.setRange(0,1000); self.progress.setValue(0)
        self.operation_details.set_open(False)
        self.download_queue.notice.clear(); self.download_queue.notice.hide()
        if self.preview_state=='error':
            self.reset_preview('pending' if self.url.text().strip() else 'idle')
        self.refresh_resume(); self.sync_operation_view()

    def download_playlist(self):
        try:
            media_tools()
            if not self.destination.text().strip(): raise ValueError(tr('Escolha uma pasta de destino.'))
            selected = self.selected_playlist_indices()
            if not selected: raise ValueError(tr('Selecione pelo menos um vídeo.'))
            kind, container = self.kind.currentData(), self.container.currentData()
            if kind == 'audio' and container != 'original':
                answer = QMessageBox.question(self, tr('Conversão de áudio da playlist'),
                    translate_dialog_message(f"{tr('O áudio dos itens selecionados poderá ser convertido para ')}{container.upper()}. Continuar?"))
                if answer != QMessageBox.StandardButton.Yes: return
            destination = str(Path(self.destination.text()).resolve())
            self.store.set('destination', destination)
            self.queue_manifest = None; self.queue_directory = None; self.last_path = None
            self.open_button.setEnabled(False); self.folder_button.setEnabled(False)
            self.queue_label.setText(message(f'Playlist • 0/{len(selected)} processados'))
            self.queue_label.show(); self.queue_progress.show(); self.queue_progress.setValue(0)
            self.stage.setText(tr('Preparando a playlist…'))
            self.start_job({'action': 'playlist_download', 'playlist': self.playlist, 'selected': selected,
                'destination': destination, 'policy': {'kind': kind, 'container': container, 'height': self.quality.currentData()}})
        except Exception as exc:
            QMessageBox.warning(self, tr('Não foi possível iniciar a playlist'), translate_dialog_message(str(exc)))

    def resume_playlist(self):
        if self.busy(): return
        try:
            queue = QueueFile.latest_pending()
            if queue is None:
                self.refresh_resume(); return
            media_tools()
            state = queue.state
            self.url.setText(state['playlist']['url']); self.auto_timer.stop()
            self.show_playlist(state['playlist'], {item['index'] for item in state['items']})
            self.kind.setCurrentIndex(self.kind.findData(state['policy']['kind']))
            self.container.setCurrentIndex(self.container.findData(state['policy']['container']))
            self.quality.setCurrentIndex(max(0, self.quality.findData(state['policy']['height'])))
            for item in state['items']: self.set_playlist_status(item['index'], item['status'], item.get('error'))
            self.queue_manifest = str(queue.path); self.queue_directory = state['directory']; self.last_path = None
            self.open_button.setEnabled(False); self.folder_button.setEnabled(False)
            self.queue_label.setText(tr('Retomando a fila salva com suas configurações originais…'))
            self.queue_label.show(); self.queue_progress.show(); self.queue_progress.setValue(0)
            self.start_job({'action': 'playlist_download', 'manifest': str(queue.path)})
        except Exception as exc:
            QMessageBox.warning(self, tr('Não foi possível retomar'), translate_dialog_message(str(exc)))

    def change_kind(self):
        self.container.blockSignals(True); self.container.clear()
        values = [('MP4', 'mp4'), ('MKV', 'mkv')] if self.kind.currentData() == 'video' else [
            (tr('Original (sem recodificar)'), 'original'), ('MP3', 'mp3'), ('M4A', 'm4a'), ('OPUS', 'opus'), ('FLAC', 'flac')]
        for label, value in values: self.container.addItem(icon('file'), label, value)
        self.container.blockSignals(False); self.rebuild_qualities()

    def rebuild_qualities(self):
        previous = self.quality.currentData()
        self.manual.setChecked(False)
        self.quality.blockSignals(True); self.quality.clear(); self.quality.addItem(icon('monitor'), tr('Melhor disponível'), None)
        if (self.playlist or not self.catalog) and self.kind.currentData() == 'video':
            for height in (4320, 2160, 1440, 1080, 720, 480, 360, 240, 144):
                self.quality.addItem(tr('Até ') + resolution_label(height), height)
        elif self.catalog and self.kind.currentData() == 'video':
            heights = list(available_resolutions(self.catalog, self.container.currentData()))
            for height in heights:
                self.quality.addItem(resolution_label(height), height)
        # v1.0.4: "best" shows the video's own top resolution (4K, 1080p...), the choice stays automatic
        top = max(heights) if self.catalog and not self.playlist and self.kind.currentData() == 'video' and locals().get('heights') else None
        self._best_quality_label = ({4320: '8K', 2160: '4K'}.get(top) or f'{top}p') if top else None
        if self._best_quality_label:
            self.quality.setItemText(0, self._best_quality_label)
            self.quality.setItemData(0, tr('Melhor disponível'), Qt.ItemDataRole.ToolTipRole)
        index = self.quality.findData(previous)
        if index >= 0: self.quality.setCurrentIndex(index)
        self.quality.setEnabled(self.kind.currentData() == 'video' and (not self.busy() or bool(self.download_queue.active_id)))
        self.quality.blockSignals(False); self.render_formats()

    def render_formats(self):
        kind, container = self.kind.currentData(), self.container.currentData()
        self.manual.setChecked(False)
        self.notice.setText((message(tr('As resoluções exibidas são compatíveis com o formato escolhido. MKV pode oferecer mais opções.')
            if kind == 'video' else tr('Original preserva o áudio. Os outros formatos podem converter a fonte; FLAC não recupera qualidade perdida.'))))
        if self.playlist:
            self.notice.setText(message(tr('A resolução é um limite por vídeo: será usada a melhor opção disponível até esse limite, sem upscale.')
                if kind == 'video' else tr('A melhor faixa de áudio de cada vídeo será escolhida automaticamente.')))
        self.rows = list(reversed(self.catalog['formats'])) if self.catalog else []
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for row, f in enumerate(self.rows):
            size = f.get('filesize') or f.get('filesize_approx')
            resolution = f"{f['height']}p" if f.get('height') else tr('Áudio') if not f['has_video'] else tr('Não informada')
            if kind == 'audio': resolution = f"{f.get('language') or tr('Áudio')} · {f.get('abr') or '?'} kbps"
            media_type = tr('Vídeo + áudio') if f['has_video'] and f['has_audio'] else tr('Vídeo') if f['has_video'] else tr('Áudio')
            bitrate = f.get('tbr') or f.get('abr') or f.get('vbr')
            values = [media_type, resolution, f.get('vcodec') or '—', str(f.get('fps') or '—'), f.get('acodec') or '—',
                      f.get('ext') or '—', f'{bitrate:.0f} kbps' if bitrate else tr('Não informado'),
                      ('≈ ' if not f.get('filesize') else '') + human_bytes(size) if size else tr('Não informado'), f['format_id']]
            for col, value in enumerate(values): self.table.setItem(row, col, QTableWidgetItem(str(value)))
        if self.rows:
            row = 0
            try:
                selected, _ = automatic_selection(self.catalog, kind, container, self.quality.currentData())
                row = self.rows.index(selected)
            except ValueError: pass
            self.table.selectRow(row)
        self.table.blockSignals(False)
        self.update_download_state()

    def selected_download(self):
        if not self.catalog:
            raise ValueError(tr('Analise o link para continuar.'))
        kind, container = self.kind.currentData(), self.container.currentData()
        if self.manual.isChecked():
            row = self.table.currentRow()
            if row < 0: raise ValueError(tr('Escolha um formato nas opções avançadas.'))
            selected = self.rows[row]
            return selected, download_plan(self.catalog, selected, kind, container)
        return automatic_selection(self.catalog, kind, container, self.quality.currentData())

    def update_download_state(self):
        if not hasattr(self, 'selection_summary') or not hasattr(self, 'manual'): return
        self.enqueue_button.setEnabled(False)
        if self.playlist:
            count = len(self.selected_playlist_indices())
            self.playlist_count.setText(message(f"{count}{tr(' selecionados de ')}{self.playlist['count']}{tr(' itens')}"))
            self.selection_summary.setText(tr('Os vídeos selecionados serão baixados em sequência, com configurações aplicadas a cada item.'))
            self.download_button.setText(message(tr('Adicionar à fila')))
            self.download_button.setEnabled(bool(count) and not self.busy() and self.url.text().strip() == self.playlist['url'])
            return
        self.download_button.setText(tr('Adicionar à fila'))
        ready = False
        try:
            selected, plan = self.selected_download()
            ready = True
            if self.manual.isChecked():
                self.selection_summary.setText(tr('Seleção manual ativa • Ajuste nas opções avançadas.'))
            elif self.kind.currentData() == 'video':
                quality = resolution_label(selected['height']) if selected.get('height') else tr('qualidade da origem')
                self.selection_summary.setText(message(f"{tr('Pronto para baixar em ')}{quality}{tr('. Vídeo preservado sem recodificação.')}"))
            else:
                self.selection_summary.setText(tr('A melhor faixa de áudio disponível será selecionada automaticamente.'))
            audio_ids = {part['id'] for part in plan.get('parts', [])}
            audios = [f for f in self.catalog['formats'] if f['format_id'] in audio_ids and f['has_audio']]
            audio_details = ', '.join(f"{f['format_id']} ({f.get('acodec') or tr('não informado')}, {f.get('abr') or '?'} kbps)" for f in audios)
            self.technical_selection.setText(message(tr('Seleção efetiva: ') + plan['format'] +
                tr(' • Vídeo: ') + str(selected.get('vcodec') or tr('não informado')) +
                tr(' • Áudio: ') + (audio_details or tr('não informado pela origem')) +
                ' • FPS: ' + str(selected.get('fps') or tr('não informado'))))
        except ValueError as exc:
            self.selection_summary.setText(message(str(exc) if self.catalog else ''))
            self.technical_selection.setText(message(''))
        self.download_button.setEnabled(ready and not self.busy())
        if hasattr(self,'card_controller'):self.card_controller.refresh()
        if hasattr(self, 'validation'):
            self.validation.setText(message(self.selection_summary.text()))
            self.validation.setVisible(bool(self.catalog) and not ready)
        self.update_preview_size()

    def analysis_running(self):
        """v1.0.6.1: an analysis is under way (in the main worker or beside a download)."""
        side = getattr(self, 'side', None)
        return bool((side is not None and side.running()) or (self.busy() and self.active_job.get('action') == 'analyze' and not self.download_queue.active_id))

    def analyze(self, scope=None, mix_limit=None):
        if not isinstance(scope, str): scope = None   # (connected to clicked(bool))
        if self.busy():
            # v1.0.6.1: a download is running - the link is analysed by a second worker meanwhile
            if self.download_queue.active_id and hasattr(self, 'chat_download'): self.side_analyze(scope, mix_limit)
            return
        self.auto_timer.stop()
        try: url = validate_url(self.url.text())
        except ValueError as exc:
            QMessageBox.warning(self, tr('Link inválido'), translate_dialog_message(str(exc))); return
        self.leave_download_hero()  # v1.0.5: the bar rises once the link is valid
        if scope is not None:   # v1.0.6.1: chosen in the conversation (playlist / Mix / only this video)
            pass
        elif mixed_video_playlist(url):
            choice = QMessageBox(self)
            choice.setWindowTitle(tr('Vídeo ou playlist?'))
            choice.setText(tr('Este link contém um vídeo e uma playlist. O que deseja analisar?'))
            video_button = choice.addButton(tr('Somente este vídeo'), QMessageBox.ButtonRole.AcceptRole)
            playlist_button = choice.addButton(tr('Playlist completa'), QMessageBox.ButtonRole.ActionRole)
            choice.addButton(tr('Cancelar'), QMessageBox.ButtonRole.RejectRole)
            choice.exec()
            if choice.clickedButton() == video_button: scope = 'video'
            elif choice.clickedButton() == playlist_button: scope = 'playlist'
            else: return
        else: scope = 'auto'
        self.analysis_options.show();self.analysis_options.set_open(True)
        if not self.catalog and not self.playlist:self.playlist_panel.hide()
        self.queue_label.hide(); self.queue_progress.hide()
        if not self.catalog and not self.playlist:self.reset_preview('loading');self.rebuild_qualities()
        self.stage.setText(tr('Analisando o link…')); self.progress.setRange(0, 0)
        self.pending_url = url
        job={'action': 'analyze', 'url': url, 'scope': scope}
        if scope == 'mix': job['mix_limit'] = mix_limit if mix_limit in (10, 20, 50, 100) else 20
        if self.store.get('audio_language'):job['audio_language']=self.store.get('audio_language')
        self.start_job(job)
        if hasattr(self, 'chat_download') and self.busy(): self.chat_download.analysis_started(url)  # v1.0.6

    def side_analyze(self, scope=None, mix_limit=None):
        if self.analysis_running(): return
        try: url = validate_url(self.url.text())
        except ValueError as exc:
            QMessageBox.warning(self, tr('Link inválido'), translate_dialog_message(str(exc))); return
        scope = scope or 'auto'
        job = {'id': uuid.uuid4().hex, 'action': 'analyze', 'url': url, 'scope': scope}
        if scope == 'mix': job['mix_limit'] = mix_limit if mix_limit in (10, 20, 50, 100) else 20
        if self.store.get('audio_language'): job['audio_language'] = self.store.get('audio_language')
        from .side_analysis import SideAnalysis
        self.side_url = url; self.side = SideAnalysis(self, job)
        self.chat_download.analysis_started(url)

    def side_event(self, side, item):
        """A result of the analysis that ran beside a download: the same steps as the main worker's."""
        if side is not getattr(self, 'side', None): return
        event = item.get('event')
        if event == 'catalog':
            self.playlist = None; self.playlist_panel.hide(); self.catalog = item['catalog']; self.catalog_url = self.side_url
            self.title.setText(self.catalog['title'])
            self.details.setText(message(tr('Duração: ') + duration_label(self.catalog.get('duration'))))
            self.rebuild_qualities(); self.update_preview()
        elif event == 'playlist':
            self.catalog = None; self.show_playlist(item['playlist']); self.update_preview()
        elif event == 'log':
            self.log.appendPlainText(message(item.get('message', ''))); return
        elif event == 'error':
            self.log.appendPlainText(message(item.get('message', '')))
        else: return
        if hasattr(self, 'card_controller'): self.card_controller.refresh()
        self.chat_download.on_event(item)

    def side_finished(self, side, received):
        if side is getattr(self, 'side', None): self.side = None
        self.chat_download.side_finished(received)

    def download(self):
        if self.busy(): return
        if self.playlist:
            self.download_playlist()
            return
        try:
            clip=self.partial_controls.selection()
            media_tools()
            if not self.destination.text().strip(): raise ValueError(tr('Escolha uma pasta de destino.'))
            destination = str(Path(self.destination.text()).resolve())
            selected, plan = self.selected_download()
            kind, container = self.kind.currentData(), self.container.currentData()
            if kind == 'audio' and container != 'original':
                result = QMessageBox.question(self, tr('Processamento de áudio'),
                    translate_dialog_message(f"{tr('O áudio poderá ser convertido para ')}{container.upper()}{tr('. A conversão não aumenta a qualidade da fonte. Continuar?')}"))
                if result != QMessageBox.StandardButton.Yes: return
            self.store.set('destination', destination)
            self.stage.setText(tr('Preparando download…')); self.progress.setRange(0, 1000); self.progress.setValue(0)
            self.metrics.setText(message('0%'))
            self.open_button.setEnabled(False); self.folder_button.setEnabled(False)
            self.queue_directory = None
            self.start_job({'action': 'download', 'url': self.catalog_url, 'destination': destination,
                            'kind': kind, 'container': container, 'plan': plan, 'selected_has_video': selected['has_video'],
                            **({'clip':clip} if clip else {})})
        except Exception as exc: QMessageBox.warning(self, tr('Não foi possível iniciar'), translate_dialog_message(str(exc)))

    def start_job(self, job):
        self.clear_operation_feedback()
        if job['action'] in ('download','playlist_download') and not self.download_queue.active_id:
            self.download_queue.adopt(job)
            if job.get('clip') and self.download_queue.active_id:
                job=dict(self.download_queue.model.get(self.download_queue.active_id)['job'])
        if job['action'] in ('download', 'playlist_download', 'queued_download'):
            # r6: quick verification by default; full decoding only when chosen in Settings.
            job = dict(job, verify_mode='full' if self.store.get('full_verification', '0') == '1' else 'fast')
        jobs = data_dir() / 'jobs'; jobs.mkdir(exist_ok=True)
        self.job_path = jobs / (uuid.uuid4().hex + '.json')
        self.job_path.write_text(json.dumps(job), encoding='utf-8')
        self.active_job = dict(job); self.operation_key = self.job_path.stem; self.history_error = ''
        if job['action'] == 'analyze':
            self.analysis_revision = self.url_revision
        self.current_history_id = None; self.completed_history_ids = {}
        self.operation_state = 'analyzing' if job['action'] == 'analyze' else 'downloading'
        self.stage.setText(tr('Analisando o link…') if job['action']=='analyze' else tr('Preparando download…'))
        self.buffer = ''; self.received_result = False; self.cancelled = False
        self.queue_active = job['action'] == 'playlist_download'
        self.current_item = ''; self.current_item_info = None
        self.log.clear()
        self.operation_details.set_open(False)
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.readyReadStandardError.connect(lambda: self.log.appendPlainText(message(bytes(self.process.readAllStandardError()).decode('utf-8', 'replace'))) if self.process else None)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.set_busy(True)
        args = ['--worker', str(self.job_path)]
        if not getattr(sys, 'frozen', False): args.insert(0, str(root() / 'main.py'))
        self.process.start(sys.executable, args)
        # r5: local performance log (one line per run; see app/perf_log.py).
        from .perf_log import Meter
        kind = 'analysis' if job['action'] == 'analyze' else 'download'
        self.perf_meter = Meter(kind, playlist=job['action'] == 'playlist_download' or None,
                                container=job.get('container'), requested_kind=job.get('kind'),
                                clip=bool(job.get('clip')) or None).attach(self.process, self)

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.log.appendPlainText(message(self.process.errorString()))
            self.finished(-1)

    def read_output(self):
        if not self.process: return
        self.buffer += bytes(self.process.readAllStandardOutput()).decode('utf-8', 'replace')
        while '\n' in self.buffer:
            line, self.buffer = self.buffer.split('\n', 1)
            try: event = json.loads(line)
            except ValueError:
                if line.strip(): self.log.appendPlainText(message(line))
                continue
            self.handle_event(event)

    def handle_event(self, item):
        if getattr(self, 'perf_meter', None): self.perf_meter.observe(item)
        previous_state = self.operation_state
        if self.download_queue.observe(item):
            self.received_result=True
            return
        event = item['event']
        if (self.active_job.get('action') == 'analyze' and not self.download_queue.active_id
                and not self.current_analysis()):
            # A -> B -> A also invalidates A's first request, even with the same URL.
            if event in ('catalog', 'playlist', 'error'): self.received_result = True
            if event == 'log': self.log.appendPlainText(message(item['message']))
            return
        if event == 'playlist':
            self.received_result = True; self.catalog = None
            self.show_playlist(item['playlist'])
            self.stage.setText(tr('Selecione os vídeos e inicie a playlist.'))
        elif event == 'discovery':
            self.stage.setText(message(f"{tr('Listando playlist… ')}{item['count']}{tr(' itens encontrados')}"))
        elif event == 'queue_created':
            self.queue_manifest = item['manifest']; self.queue_directory = item['directory']
            self.store.set('last_playlist_queue', self.queue_manifest)
            self.queue_label.show(); self.queue_progress.show()
        elif event == 'queue_item':
            if item['status'] == 'running':
                self.current_item_info=(item['position'],item['total'],item['title'])
                self.current_item = f"{tr('Vídeo ')}{item['position']}/{item['total']} • {item['title']}"
                self.stage.setText(self.current_item + tr(' — Analisando…'))
                self.progress.setRange(0, 0)
            self.set_playlist_status(item['index'], item['status'], item.get('error'), item.get('skipped'))
            if item.get('error'): self.log.appendPlainText(message(f"{item['index']}: {item['error']}"))
        elif event == 'queue_progress':
            self.queue_label.setText(message(f"Playlist • {item['done']}/{item['total']}{tr(' processados • ')}{item['percent']:.0f}{tr('% (por itens)')}"))
            self.queue_progress.setValue(int(item['percent'] * 10))
        elif event == 'item_complete':
            self.last_path = item['path']
            self.record_completion(item)
            self.log.appendPlainText(message(tr('Item verificado: ') + item['path']))
        elif event == 'queue_complete':
            self.received_result = True
            self.queue_directory = item['directory']; self.last_path = item.get('last_path')
            self.current_history_id = self.completed_history_ids.get(os.path.normcase(str(Path(self.last_path).resolve()))) if self.last_path else None
            self.progress.setRange(0, 1000); self.progress.setValue(1000 if not item['failed'] else 0)
            self.queue_progress.setValue(1000)
            self.stage.setText(message(tr('Playlist finalizada com erros. Os demais itens foram preservados.') if item['failed'] else
                              tr('Playlist finalizada. Itens indisponíveis não foram baixados.') if item.get('unavailable') else tr('Playlist concluída com sucesso.')))
            self.metrics.setText(message(f"{item['verified']}{tr(' verificados • ')}{item['failed']}{tr(' com erro • ')}{item.get('unavailable', 0)}{tr(' indisponíveis na listagem')}"))
            self.folder_button.setEnabled(Path(self.queue_directory).is_dir())
            self.open_button.setEnabled(bool(self.last_path and Path(self.last_path).is_file()))
        elif event == 'queue_cancelled':
            self.received_result = True
            self.stage.setText(tr('Playlist cancelada. Use Retomar playlist para continuar.'))
        elif event == 'catalog':
            self.received_result = True; self.playlist=None;self.playlist_panel.hide();self.catalog = item['catalog']; self.catalog_url = self.pending_url
            self.title.setText(self.catalog['title'])
            self.details.setText(message(tr('Duração: ') + duration_label(self.catalog.get('duration'))))
            self.rebuild_qualities(); self.stage.setText(tr('Selecione uma qualidade e baixe o arquivo.'))
            if getattr(self,'_partial_repeat_record',None) and self._partial_repeat_record['source_url']==self.catalog_url:
                self.partial_controls.restore(self._partial_repeat_record);self._partial_repeat_record=None
        elif event == 'progress':
            total = item.get('overall_total', item['total'])
            downloaded = item.get('overall_downloaded', item['downloaded'])
            percent = item.get('percent', 100 * downloaded / total if total else None)
            self.progress.setRange(0, 1000 if percent is not None else 0)
            if percent is not None: self.progress.setValue(min(999, int(percent * 10)))
            self.stage.setText(message(tr('Baixando áudio…') if item.get('media_kind') == 'audio' else tr('Baixando vídeo…')))
            if self.queue_active: self.stage.setText(self.current_item + ' — ' + self.stage.text())
            shown_percent = min(99, int(percent)) if percent is not None else None
            parts = [f"{shown_percent}{tr('% (estimado)')}" if item.get('percent_estimated') else f'{shown_percent}%' ] if percent is not None else []
            parts.append(f'{human_bytes(downloaded)} / {human_bytes(total)}' if total else human_bytes(downloaded))
            if item.get('speed'): parts.append(human_bytes(item['speed']) + '/s')
            eta = item.get('overall_eta', item.get('eta'))
            if eta is not None: parts.append(tr('Restante: ') + duration_label(eta))
            self.metrics.setText(message(' • '.join(parts)))
        elif event == 'stage':
            self.stage.setText(message(item['message'])); self.progress.setRange(0, 0)
            if self.queue_active: self.stage.setText(self.current_item + ' — ' + message(item['message']))
            self.metrics.setText(tr('Aguarde a conclusão do processamento.'))
            if item.get('detail'): self.log.appendPlainText(message(item['detail']))
        elif event == 'complete':
            self.received_result = True; self.last_path = item['path']
            self.record_completion(item)
            self.progress.setRange(0, 1000); self.progress.setValue(1000)
            self.stage.setText(tr('Download concluído!'))
            self.metrics.setText(message('100% • ' + human_bytes(item['verification']['bytes'])))
            self.log.appendPlainText(message(tr('Salvo em: ') + item['path']))
            self.log.appendPlainText(tr('Verificação rápida: faixas inspecionadas, todos os pacotes lidos e início, meio e fim decodificados sem erros.')
                                     if item['verification'].get('verification_mode') == 'fast' else
                                     tr('Verificação: faixas inspecionadas e arquivo decodificado sem erros.'))
            for key, value in item['verification'].items():
                self.log.appendPlainText(message(f'{key}: {value}'))
            self.open_button.setEnabled(True); self.folder_button.setEnabled(True)
        elif event == 'error':
            self.received_result = True; self.stage.setText(tr('Não foi possível concluir. Consulte os detalhes da operação.'))
            if self.active_job.get('action') == 'analyze' and not self.download_queue.active_id and not self.catalog and not self.playlist:
                self.reset_preview('error')
            self.log.appendPlainText(message(item['message'])); self.log.appendPlainText(message(item.get('detail', '')))
        elif event == 'log': self.log.appendPlainText(message(item['message']))
        states = {'catalog':'ready', 'playlist':'ready', 'progress':'downloading', 'stage':'processing',
                  'complete':'success', 'error':'error', 'queue_cancelled':'cancelled'}
        if event in states: self.operation_state = states[event]
        elif event == 'queue_complete': self.operation_state = 'error' if item['failed'] else 'success'
        if event in ('catalog', 'playlist'): self.update_preview()
        if event in ('catalog', 'playlist', 'error') and hasattr(self, 'chat_download'): self.chat_download.on_event(item)
        self.stage.setProperty('i18n_verbatim',bool(self.current_item and self.stage.text().startswith(self.current_item)))
        # r6: progress already updated its own labels above; the whole-window sync
        # (cards, layout, queue fingerprints) only runs when the state really changes.
        if event in ('progress', 'queue_progress', 'log', 'discovery') and previous_state == self.operation_state: return
        self.sync_operation_view()

    def finished(self, code, *args):
        if not self.process: return
        self.read_output()
        process = self.process; self.process = None; process.deleteLater()
        if self.job_path: self.job_path.unlink(missing_ok=True)
        self.set_busy(False)
        if self.progress.maximum() == 0: self.progress.setRange(0, 1000); self.progress.setValue(0)
        if self.cancelled:
            self.stage.setText(message(tr('Playlist cancelada. Use Retomar playlist para continuar.') if self.queue_active else
                               tr('Cancelado. Arquivos parciais podem ser aproveitados ao repetir o download.')))
        elif not self.received_result:
            self.stage.setText(message(f"{tr('Processo encerrado sem resultado (código ')}{code}). Consulte os detalhes."))
        self.queue_active = False
        if (self.active_job.get('action') == 'analyze' and not self.download_queue.active_id
                and self.current_analysis() and (self.cancelled or not self.received_result or code != 0)):
            if not self.catalog and not self.playlist:self.reset_preview('pending' if self.cancelled else 'error')
            self.operation_state = 'cancelled' if self.cancelled else 'error'
        self.refresh_resume()
        if self.cancelled: self.operation_state = 'cancelled'
        elif not self.received_result: self.operation_state = 'error'
        if (self.active_job.get('action') == 'analyze' and not self.download_queue.active_id
                and not self.current_analysis()):
            self.operation_state = 'idle'
        self.sync_operation_view()
        meter = getattr(self, 'perf_meter', None); self.perf_meter = None
        if meter:
            outcome = ('cancelled' if self.cancelled else 'completed'
                       if code == 0 and self.received_result and self.operation_state != 'error' else 'failed')
            meter.finish(self.store, outcome)
        if self.cancelled and self.active_job.get('clip'):
            from .partial_download import cleanup_cancelled
            try:cleanup_cancelled(self.active_job,data_dir())
            except (OSError,ValueError) as exc:self.log.appendPlainText(str(exc))
        self.download_queue.worker_finished(code,self.cancelled)
        if hasattr(self, 'chat_download'): self.chat_download.on_finished()

    def cancel(self):
        if not self.process: return
        self.cancelled = True; self.cancel_button.setEnabled(False)
        if self.queue_active and self.queue_manifest:
            Path(self.queue_manifest).with_suffix('.cancel').touch()
        pid = self.process.processId()
        if os.name == 'nt' and pid:
            # Terminate the worker and its FFmpeg child, preserving unrelated processes.
            try:
                result = subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'],
                                        capture_output=True, text=True, timeout=10,
                                        creationflags=subprocess.CREATE_NO_WINDOW)
                if result.returncode:
                    self.log.appendPlainText(message(result.stderr or result.stdout))
                    self.process.kill()
            except (OSError, subprocess.TimeoutExpired) as exc:
                self.log.appendPlainText(message(str(exc)))
                self.process.kill()
        elif pid:
            # r5: macOS/Linux workers lead their own process group (worker.main),
            # so the whole tree — including a merging FFmpeg — stops together.
            import signal
            try:
                if os.getpgid(pid)==pid:os.killpg(pid,signal.SIGKILL)
                else:self.process.kill()
            except ProcessLookupError:pass
        else: self.process.kill()

    def open_file(self):
        if not self.last_path: return
        try:
            path = checked_file(self.last_path)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                raise RuntimeError(tr('O macOS não conseguiu abrir o arquivo. Verifique o reprodutor padrão.') if sys.platform=='darwin' else tr('O Windows não conseguiu abrir o arquivo. Verifique o reprodutor padrão.'))
        except (OSError, RuntimeError) as exc: self.file_action_error(exc)

    def open_folder(self):
        if self.queue_directory:
            directory = Path(self.queue_directory)
            if not directory.is_dir():
                QMessageBox.warning(self, tr('Pasta indisponível'), translate_dialog_message(tr('A pasta da playlist foi movida ou excluída.')))
                self.folder_button.setEnabled(False)
            elif not QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory))):
                QMessageBox.warning(self, tr('Pasta indisponível'), translate_dialog_message(tr('O macOS não conseguiu abrir a pasta da playlist.') if sys.platform=='darwin' else tr('O Windows não conseguiu abrir a pasta da playlist.')))
            return
        if not self.last_path: return
        try: reveal_file(self.last_path)
        except OSError as exc: self.file_action_error(exc)

    def file_action_error(self, error):
        if not Path(self.last_path).is_file():
            self.open_button.setEnabled(False); self.folder_button.setEnabled(False)
        QMessageBox.warning(self, tr('Arquivo indisponível'), translate_dialog_message(str(error)))

    def showEvent(self, event):
        super().showEvent(event)
        if not getattr(self, '_titlebar_done', False):   # v1.0.6.1: window buttons inside the top bar (macOS)
            self._titlebar_done = True
            from . import mac_titlebar
            if mac_titlebar.integrate(self) and hasattr(self, 'topbar'): self.topbar.set_integrated(True)

    def closeEvent(self, event):
        if hasattr(self,'lifecycle') and not self._closing:
            self.lifecycle.close_request(event);return
        from .transcript_clip_ui import busy as clip_busy
        if clip_busy(self.transcription_page):
            QMessageBox.information(self, tr('Corte em andamento'), translate_dialog_message(tr('Cancele ou aguarde o corte antes de fechar o aplicativo.')))
            event.ignore(); return
        if self.transcription_page.busy():
            QMessageBox.information(self, tr('Transcrição em andamento'), translate_dialog_message(tr('Cancele a transcrição antes de fechar o aplicativo.')))
            event.ignore(); return
        if self.busy():
            QMessageBox.information(self, tr('Operação em andamento'), translate_dialog_message(tr('Cancele a operação antes de fechar o aplicativo.')))
            event.ignore(); return
        self.save_settings_destination()
        self.transcription_page.review_player.close_player()
        self._closing = True
        if hasattr(self, 'images_page'): self.images_page.jobs.close()
        self.thumbnails.close(); self.store.db.close(); event.accept()


def launch():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(app_icon())))
    app.setStyle('Fusion')
    from . import theme
    theme.apply(app)
    from .companion_bridge import launch_single
    return launch_single(app,Window)
