"""v1.0.6: window with the sections on top, Baixar as a conversation, the queue panel."""
import os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name, HORIZON_REDUCE_MOTION='1'); self.env.start()
    def tearDown(self): self.env.stop(); self.temp.cleanup()
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        def close():
            w.process = None; w._closing = True; w.close(); self.app.processEvents()
        self.addCleanup(close)
        return w
    def fake_start(self, w):
        def start(job): w.active_job = dict(job); w.process = MagicMock()
        return patch.object(w, 'start_job', side_effect=start)
    def catalog(self, w, duration=600):
        w.process = None
        w.catalog = {'title': 'Vídeo de teste', 'duration': duration, 'uploader': 'Canal', 'formats': []}
        w.catalog_url = w.pending_url
        w.chat_download.on_event({'event': 'catalog'})


class Shell(Base):
    def test_tabs_on_top_and_baixar_is_the_conversation(self):
        w = self.window()
        self.assertTrue(w.sidebar.isHidden()); self.assertIs(w.pages.currentWidget(), w.chat_download)
        self.assertEqual(list(w.topbar.switcher.tabs), ['download', 'images', 'transcribe', 'history'])
        w.topbar.switcher.picked.emit('history'); self.assertIs(w.pages.currentWidget(), w.history_page)
        self.assertEqual(w.topbar.switcher.current, 'history')
        w.topbar.settings_button.click(); self.assertEqual(w.pages.currentIndex(), 2)
        w.navigate('classic'); self.assertEqual(w.pages.currentIndex(), 0)  # the previous screen still exists

    def test_queue_pill_counts_and_opens_the_same_list(self):
        w = self.window(); q = w.download_queue; home = q.parentWidget()
        q.model.add(['https://example.org/a', 'https://example.org/b'], q.policy()); q.refresh()
        self.assertEqual(w.topbar.queue_pill.text(), 'Fila · 2')
        w.topbar.queue_pill.click(); sheet = w._queue_sheet
        self.assertTrue(sheet.open); self.assertIs(q.parentWidget(), sheet); self.assertEqual(q.table.rowCount(), 2)
        sheet.close_sheet(); self.assertFalse(sheet.open); self.assertIs(q.parentWidget(), home)

    def test_bar_moves_the_window_when_the_buttons_are_inside_it(self):
        from PySide6.QtCore import QPoint, QPointF, QEvent
        from PySide6.QtGui import QMouseEvent
        w = self.window(); w.move(100, 100); w.show(); self.app.processEvents(); bar = w.topbar; bar.set_integrated(True)
        self.assertEqual(bar.height(), 52)
        start = w.frameGeometry().topLeft()
        def send(kind, pos, buttons):
            bar.event(QMouseEvent(kind, QPointF(10, 10), QPointF(pos), Qt.MouseButton.LeftButton, buttons, Qt.KeyboardModifier.NoModifier))
        from PySide6.QtCore import Qt
        origin = start + QPoint(300, 20)
        send(QEvent.Type.MouseButtonPress, origin, Qt.MouseButton.LeftButton)
        send(QEvent.Type.MouseMove, origin + QPoint(40, 25), Qt.MouseButton.LeftButton)
        send(QEvent.Type.MouseButtonRelease, origin + QPoint(40, 25), Qt.MouseButton.NoButton)
        self.assertEqual(w.frameGeometry().topLeft(), start + QPoint(40, 25))

    def test_block_fold_has_no_opacity_effect(self):
        from app.chat_widgets import Block
        from PySide6.QtWidgets import QLabel
        w = self.window(); b = Block(QLabel('x')); b.setParent(w); b.appear(0); b.fold()
        self.assertIsNone(b.graphicsEffect()); self.assertFalse(b.shown)

    def test_green_dot_on_historico_until_opened(self):
        w = self.window(); tab = w.topbar.switcher.tabs['history']
        w.mark_history_new(); self.assertFalse(tab.dot)   # c048c (user): no dot on Histórico - only on the tools
        w.navigate('history'); self.assertFalse(tab.dot)


class Conversation(Base):
    def test_link_becomes_a_message_then_the_options(self):
        w = self.window(); p = w.chat_download
        self.assertEqual(p.state, 'hero'); self.assertEqual(p.dock, 0.0)
        p.composer.field.setText('nada')
        with patch('PySide6.QtWidgets.QMessageBox.warning') as warning: p.send()
        warning.assert_called_once(); self.assertEqual(p.state, 'hero')   # an invalid link keeps the start
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w) as start: p.send()
        self.assertEqual(start.call_args.args[0]['action'], 'analyze')
        self.assertEqual(p.state, 'thinking'); self.assertEqual(p.dock, 1.0); self.assertTrue(p.intro.shown); self.assertTrue(p.intro_label.typing)   # c029: the dots in the reply's balloon
        self.assertEqual(p.composer.field.text(), '')  # the link left the box: it is the message now
        self.catalog(w)
        self.assertEqual(p.state, 'options'); self.assertFalse(p.think.shown); self.assertFalse(p.intro_label.typing); self.assertTrue(p.options.shown)
        self.assertEqual(p.video_title.text(), 'Vídeo de teste'); self.assertIn('Canal', p.video_meta.text())

    def test_options_drive_the_existing_controls(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w, 600)
        p.kind_segments.pick(1); self.assertEqual(w.kind.currentData(), 'audio')
        self.assertEqual(p.part_caps.text(), 'PARTE DO ÁUDIO')
        p.kind_segments.pick(0); p.part_segments.pick(1)
        self.assertEqual(w.partial_controls.mode.currentIndex(), 1); self.assertTrue(p.trim.isVisibleTo(p) or not p.isVisible())
        self.assertEqual(p.start_button.text(), 'Baixar trecho'); self.assertEqual(p.clip_values(), (0.0, 60.0))
        p.nudge('end', 5); self.assertEqual(p.clip_values(), (0.0, 65.0))
        p.nudge('start', -5); self.assertEqual(p.clip_values()[0], 0.0)    # never before the start
        p.set_clip(10, 20); self.assertEqual(p.duration_label.text(), '10 s de trecho')
        p.part_segments.pick(0); self.assertEqual(p.start_button.text(), 'Baixar')

    def test_baixar_submits_and_follows_the_item_to_done(self):
        w = self.window(); p = w.chat_download; q = w.download_queue
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w)
        def submit():
            q.model.add(['https://example.org/v'], q.policy())
        with patch.object(w.card_controller, 'submit', side_effect=submit), patch.object(w.enqueue_button, 'isEnabled', return_value=True):
            p.start(True)
        self.assertEqual(p.state, 'running'); self.assertTrue(p.progress.shown); self.assertIsNotNone(p.item_id)
        self.assertIn('Na fila', p.run_text.text())
        file = Path(self.temp.name) / 'v.mp4'; file.write_bytes(b'0' * 2048)
        q.model.update(p.item_id, status='completed', path=str(file)); p.follow()
        self.assertEqual(p.state, 'done'); self.assertTrue(p.done_text.text().startswith('Concluído'))
        self.assertFalse(p.play_button.isHidden()); self.assertFalse(p.reveal_button.isHidden()); self.assertFalse(hasattr(p.ex, 'all_button'))
        self.assertFalse(w.topbar.switcher.tabs['history'].dot)   # c048c

    def test_adicionar_a_fila_stays_on_the_options(self):
        w = self.window(); p = w.chat_download; q = w.download_queue
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w)
        with patch.object(w.card_controller, 'submit', side_effect=lambda: q.model.add(['https://example.org/v'], q.policy())), \
             patch.object(w.enqueue_button, 'isEnabled', return_value=True):
            p.start(False)
        self.assertEqual(p.state, 'options'); self.assertTrue(p.options.shown); self.assertIn('Adicionado à fila', p.options_note.text())

    def test_failed_analysis_is_said_in_the_reply(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        p.on_event({'event': 'error', 'message': 'Unsupported URL'})
        self.assertEqual(p.state, 'error'); self.assertTrue(p.error_block.shown)
        self.assertIn('Não consegui analisar', p.error_label.text())

    def test_while_downloading_a_new_link_is_analysed_beside_it(self):
        w = self.window(); p = w.chat_download; q = w.download_queue
        w.process = MagicMock(); q.active_id = 'running'; w.active_job = {'action': 'download'}
        p.composer.field.setText('https://example.org/second')
        with patch.object(w, 'start_job') as start, patch('app.side_analysis.SideAnalysis') as side:
            side.return_value.running.return_value = True
            p.send()
        start.assert_not_called(); job = side.call_args.args[1]
        self.assertEqual((job['action'], job['url'], job['scope']), ('analyze', 'https://example.org/second', 'auto'))
        self.assertEqual(p.state, 'thinking'); self.assertTrue(p.intro.shown); self.assertTrue(p.intro_label.typing)   # c029
        p.composer.field.setText('https://example.org/third'); before = len(p.exchanges); p.send()
        self.assertEqual(len(p.exchanges), before)   # one analysis at a time
        w.side_event(w.side, {'event': 'catalog', 'catalog': {'title': 'Segundo', 'duration': 60, 'formats': []}})
        self.assertEqual(w.catalog_url, 'https://example.org/second'); self.assertEqual(p.state, 'options'); self.assertTrue(p.options.shown)
        w.side_finished(w.side, True); self.assertIsNone(w.side)
        q.active_id = None; w.process = None

    def test_playlist_question_is_part_of_the_conversation(self):
        w = self.window(); p = w.chat_download
        link = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL1234567890'
        p.composer.field.setText(link)
        with patch('PySide6.QtWidgets.QMessageBox.exec') as dialog, self.fake_start(w) as start: p.send()
        dialog.assert_not_called(); start.assert_not_called()
        self.assertEqual(p.state, 'question'); self.assertTrue(p.question.shown)
        labels = [p.ex.choices.itemAt(i).widget().text() for i in range(p.ex.choices.count() - 1)]
        self.assertEqual(labels, ['A playlist completa', 'Só este vídeo'])
        with self.fake_start(w) as start: p.ex.choices.itemAt(0).widget().click()
        self.assertEqual(start.call_args.args[0]['scope'], 'playlist'); self.assertEqual(len(p.exchanges), 1)
        self.assertEqual(p.state, 'thinking'); self.assertFalse(p.question.shown)

    def test_mix_asks_how_many(self):
        w = self.window(); p = w.chat_download
        link = 'https://www.youtube.com/watch?v=uK6UB4yVXMU&list=RDMMuK6UB4yVXMU&start_radio=1'
        p.composer.field.setText(link); p.send()
        labels = [p.ex.choices.itemAt(i).widget().text() for i in range(p.ex.choices.count() - 1)]
        self.assertEqual(labels, ['Os próximos 20 do Mix', '50 do Mix', 'Só este vídeo'])
        with self.fake_start(w) as start: p.ex.choices.itemAt(1).widget().click()
        job = start.call_args.args[0]; self.assertEqual((job['scope'], job['mix_limit']), ('mix', 50))
        self.assertEqual(job['url'], 'https://www.youtube.com/watch?v=uK6UB4yVXMU&list=RDuK6UB4yVXMU')   # My Mix → public Mix
        self.assertEqual(len(p.exchanges), 1); self.assertEqual(p.state, 'thinking')

    def test_new_conversation_and_companion_link(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w)
        w.topbar.new_button.click()
        self.assertEqual(p.state, 'hero'); self.assertEqual(p.dock, 0.0); self.assertEqual(p.exchanges, [])
        p.offer('https://example.org/from-browser')
        self.assertEqual(p.composer.field.text(), 'https://example.org/from-browser'); self.assertEqual(p.state, 'hero')

    def test_redownload_from_history_opens_an_exchange(self):
        w = self.window(); p = w.chat_download
        with self.fake_start(w): w.prepare_redownload('https://example.org/again')
        self.assertIs(w.pages.currentWidget(), p); self.assertEqual(p.state, 'thinking')

    def test_earlier_links_stay_in_the_conversation(self):
        w = self.window(); p = w.chat_download; q = w.download_queue
        p.composer.field.setText('https://example.org/one')
        with self.fake_start(w): p.send()
        self.catalog(w)
        with patch.object(w.card_controller, 'submit', side_effect=lambda: q.model.add(['https://example.org/one'], q.policy())), \
             patch.object(w.enqueue_button, 'isEnabled', return_value=True):
            p.start(True)
        first = p.ex; first_item = first.item_id
        p.composer.field.setText('https://example.org/two')
        with self.fake_start(w): p.send()
        self.assertEqual(len(p.exchanges), 2); self.assertIsNot(p.ex, first)
        self.assertTrue(first.user_block.shown and first.video.shown and first.progress.shown)   # still there, above
        self.assertEqual(first.bubble.text.toolTip() or first.link, 'https://example.org/one')
        self.catalog(w)
        self.assertEqual(p.ex.reply.indexOf(p.options) >= 0, True); self.assertLess(first.reply.indexOf(p.options), 0)
        file = Path(self.temp.name) / 'one.mp4'; file.write_bytes(b'0' * 10)
        q.model.update(first_item, status='completed', path=str(file)); first.follow()
        self.assertEqual(first.state, 'done'); self.assertEqual(p.state, 'options')   # the current exchange is not disturbed

    def test_box_is_one_line_without_plus_and_buttons_on_the_left(self):
        w = self.window(); p = w.chat_download; c = p.composer
        self.assertTrue(c.plus_button.isHidden()); self.assertEqual(c.height(), 58)
        self.assertEqual(c.layout().indexOf(c.field), 0); self.assertEqual(c.layout().indexOf(c.send_button), 1)


class Images(Base):
    def test_imagens_is_a_conversation_too(self):
        w = self.window(); p = w.images_page; shell = p.chat
        w.navigate('images'); self.assertIs(w.pages.currentWidget(), p); self.assertEqual(shell.state, 'hero')
        shell.composer.field.setText('nada'); shell.send()
        self.assertEqual(shell.state, 'hero'); self.assertIn('YouTube', shell.hint.text())
        with patch.object(p.jobs, 'run', return_value='t'):
            shell.composer.field.setText('https://www.youtube.com/watch?v=dQw4w9WgXcQ'); shell.send()
        self.assertEqual(shell.state, 'thinking'); self.assertEqual(shell.dock, 1.0); self.assertEqual(shell.bubble.badge.text(), 'YouTube')
        p.job_finished('t', None, RuntimeError('x'))
        self.assertTrue(shell.error.shown); self.assertFalse(shell.result.shown)
        w.new_conversation(); self.assertEqual(shell.state, 'hero'); self.assertEqual(shell.dock, 0.0); self.assertEqual(shell.turns, [])
        self.assertTrue(all(b.isHidden() for b in p.pick_buttons.values())); self.assertTrue(p.ig_copy.isHidden())


class Gallery(Base):
    def add(self, w, title, kind, days=0, author='Canal', fmt='mp4'):
        import uuid
        from datetime import datetime, timedelta, timezone
        path = Path(self.temp.name) / (uuid.uuid4().hex + '.' + fmt); path.write_bytes(b'0' * 100)
        moment = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        w.store.db.execute('INSERT INTO history (id,event_key,title,platform,source_url,completed_at,filename,path,format,resolution,size_bytes,content_type,thumbnail_url,author) '
                           'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (uuid.uuid4().hex, uuid.uuid4().hex, title, 'YouTube', 'https://example.org/v', moment, path.name,
                                                                   str(path), fmt, None, 100, kind, None, author))
        w.store.db.commit()

    def test_grouped_by_day_with_filters_and_search(self):
        w = self.window(); h = w.history_page
        self.add(w, 'Pão caseiro', 'video'); self.add(w, 'Lo-fi', 'audio', author='Rádio'); self.add(w, 'Entrevista', 'transcription', days=1, fmt='txt')
        w.navigate('history')
        self.assertEqual(len(h.rows), 3); self.assertEqual(len(h.groups), 2)
        self.assertEqual([g['widget'].accessibleName() for g in h.groups.values()], ['Hoje', 'Ontem'])
        h.set_kind('transcription'); self.assertEqual(len(h.rows), 1)
        h.set_kind(None); h.search.setText('rádio'); h.apply_search(); self.assertEqual(len(h.rows), 1)
        h.search.setText('nada disso'); h.apply_search(); self.assertEqual(h.rows, {})

    def test_novo_marks_what_arrived_since_the_last_visit(self):
        w = self.window(); h = w.history_page
        self.add(w, 'Antigo', 'video', days=2); w.navigate('history'); w.navigate('download')
        self.add(w, 'Novo', 'video')
        w.navigate('history')
        fresh = {h.rows[k]['poster'].record['title']: h.rows[k]['poster'].fresh for k in h.rows}
        self.assertEqual(fresh, {'Antigo': False, 'Novo': True})

    def test_transcription_is_recorded_in_the_history(self):
        w = self.window(); t = w.transcription_page
        out = Path(self.temp.name) / 'texto.txt'; out.write_text('olá', encoding='utf-8')
        t.current_job = {'id': 'abc', 'source': 'url', 'url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'}
        t.record_history({'paths': [str(out)], 'title': 'Entrevista'})
        records = w.store.history(10, 0, 'transcription')
        self.assertEqual([(r['title'], r['format']) for r in records], [('Entrevista', 'txt')])
        self.assertFalse(w.topbar.switcher.tabs['history'].dot)   # c048c


class Settings(Base):
    def test_categories_reuse_the_existing_rows_and_close_goes_back(self):
        w = self.window(); panel = w.settings_panel
        w.navigate('history'); w.topbar.settings_button.click()
        self.assertIs(w.pages.currentWidget(), panel); self.assertIsNone(w.topbar.switcher.current)
        self.assertEqual(len(panel.nav_buttons), 8)
        self.assertTrue(panel.pages['geral'].isAncestorOf(w.interface_language))
        self.assertTrue(panel.pages['baixar'].isAncestorOf(w.settings_destination))
        self.assertTrue(panel.pages['sons'].isAncestorOf(w.sound_queue_end))
        self.assertTrue(panel.pages['armazenamento'].isAncestorOf(w.storage_button))
        panel.show_category('companion'); self.assertEqual(panel.title.text(), 'Navegador e Companion')
        panel.close_panel(); self.assertIs(w.pages.currentWidget(), w.history_page)

    def test_reduce_animations_and_open_on_last_tab(self):
        from app import completion_glow
        w = self.window(); panel = w.settings_panel
        with patch.dict(os.environ, {'HORIZON_REDUCE_MOTION': ''}):
            panel.reduce_switch.setChecked(True); self.assertTrue(completion_glow.reduce_motion())
            panel.reduce_switch.setChecked(False); self.assertEqual(w.store.get('reduce_motion'), '0')
        completion_glow.set_user_reduce(False)
        panel.open_choice.pick(1); self.assertEqual(w.store.get('open_section'), 'last')

    def fill_qualities(self, w, heights):
        w.quality.blockSignals(True); w.quality.clear(); w.quality.addItem('Melhor', None)
        for h in heights: w.quality.addItem(f'{h}p', h)
        w.quality.blockSignals(False)

    def test_default_quality_and_format_come_marked(self):
        w = self.window(); p = w.chat_download
        w.store.set('default_quality', '1080'); w.store.set('default_video_format', 'mkv')
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        with patch.object(w, 'rebuild_qualities'):
            self.fill_qualities(w, [2160, 1440, 1080, 720]); self.catalog(w)
        self.assertEqual(w.container.currentData(), 'mkv'); self.assertEqual(w.quality.currentData(), 1080)

    def test_baixar_direto_starts_by_itself(self):
        w = self.window(); p = w.chat_download
        w.store.set('download_direct', '1')
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        with patch.object(p, 'start') as start:
            self.catalog(w); self.app.processEvents()
            for _ in range(5): self.app.processEvents()
        start.assert_called_once_with(True)

    def test_mac_has_no_opacity_effects_and_native_titlebar(self):
        """v1.0.6.1: Qt crashed on macOS painting QGraphicsOpacityEffect - none in the chat/page paths there."""
        from app import chat_widgets, mac_titlebar
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        with patch('sys.platform', 'darwin'), patch.dict('os.environ', {}, clear=False):
            os.environ.pop('HORIZON_FADES', None); os.environ.pop('HORIZON_INTEGRATED_TITLEBAR', None)
            self.assertFalse(chat_widgets.fades())
            self.assertFalse(mac_titlebar.wanted())
            w = self.window(); w.show(); p = w.chat_download
            block = chat_widgets.Block(); p.thread_box.addWidget(block) if hasattr(p, 'thread_box') else None
            block.set_state(0.3); self.assertIsNone(block.graphicsEffect())
            p.set_opacity(p.headline, 0.4); self.assertNotIsInstance(p.headline.graphicsEffect(), QGraphicsOpacityEffect)
            w.navigate('images'); self.app.processEvents()
            self.assertIsNone(w.pages.currentWidget().graphicsEffect())

    def playlist(self, w, n=7):
        from app.ui import Window
        items = [{'index': i + 1, 'id': f'id{i:08d}xx'[:11], 'title': f'Vídeo {i + 1}', 'url': f'https://www.youtube.com/watch?v=abcdefghij{i % 10}',
                  'available': i != 3, 'entry_index': None, 'reason': '', 'duration': 60 + i} for i in range(n)]
        data = {'id': 'PL1', 'title': 'Minha playlist', 'url': 'https://www.youtube.com/playlist?list=PL1', 'items': items, 'count': n,
                'thumbnail': None, 'author': 'Canal', 'extractor': 'youtube'}
        w.process = None; Window.show_playlist(w, data); w.chat_download.on_event({'event': 'playlist'})
        return data

    def test_playlist_is_the_new_list_with_the_same_options(self):
        """v1.0.6.1 (mockup Conversa v7): lines you tap, the count on the button, no table, no "Parte do vídeo"."""
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/playlist?list=PL1')
        with self.fake_start(w): p.send()
        self.playlist(w)
        picker = p.picker
        self.assertTrue(p.playlist.shown); self.assertTrue(p.options.shown); self.assertTrue(w.playlist_panel.isHidden())
        self.assertEqual(len(picker.rows), 7); self.assertEqual(picker.width(), 684)
        self.assertEqual(p.start_button.text(), 'Baixar 6 vídeos')   # the 4th is unavailable
        self.assertTrue(p.part_cell.isHidden()); self.assertTrue(p.manual_link.isHidden())
        picker.rows[0].click(); self.assertEqual(w.playlist_table.item(0, 0).checkState(), Qt.CheckState.Unchecked)
        self.assertEqual(p.start_button.text(), 'Baixar 5 vídeos'); self.assertEqual(w.selected_playlist_indices(), [2, 3, 5, 6, 7])
        picker.toggle_all(); self.assertEqual(p.start_button.text(), 'Marque ao menos um'); self.assertFalse(p.start_button.isEnabled())
        self.assertEqual(picker.toggle.text(), 'Marcar todos')
        picker.toggle_all(); self.assertEqual(p.start_button.text(), 'Baixar 6 vídeos')
        with patch.object(w.download_queue, 'add_current') as add:
            p.start(True); add.assert_called_once()
        self.assertEqual(w.url.text(), 'https://www.youtube.com/playlist?list=PL1')

    def test_a_video_after_a_playlist_gets_the_part_choice_back(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/playlist?list=PL1')
        with self.fake_start(w): p.send()
        self.playlist(w); self.assertTrue(p.playlist_mode)
        p.new_conversation(); p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w)
        self.assertFalse(p.playlist_mode); self.assertFalse(p.part_cell.isHidden()); self.assertEqual(p.start_button.text(), 'Baixar')

    def test_progress_has_the_card_width_and_the_mark_is_close(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w); ex = p.ex
        self.assertEqual(ex.progress.box.itemAt(0).widget().maximumWidth(), 684)
        self.assertEqual(ex.avatar.width(), 24)
        self.assertEqual(ex.bot_block.box.itemAt(0).widget().layout().spacing(), 10)

    def test_blocks_animate_without_graphics_effects(self):
        """v1.0.6.1: the entrances paint a picture (Ghost) - never QGraphicsOpacityEffect, on any system."""
        from app.chat_widgets import Block
        from PySide6.QtWidgets import QLabel, QGraphicsOpacityEffect
        with patch.dict(os.environ, {'HORIZON_REDUCE_MOTION': '0'}):
            w = self.window(); w.show(); self.app.processEvents()
            w.chat_download.set_dock(True, False); block = Block(QLabel('olá')); w.chat_download.col.insertWidget(0, block); self.app.processEvents()
            with patch('app.chat_widgets.calm', return_value=False):
                block.appear(0, kind='grow')
                self.assertEqual(block.maximumHeight(), 0)   # takes no space and shows nothing until it starts (then the space opens)
                for _ in range(80):
                    self.app.processEvents()
                    if block.run is None and block.maximumHeight() > 0 and block.veil.isHidden(): break
                    import time; time.sleep(0.02)
            self.assertTrue(block.veil.isHidden()); self.assertTrue(block.content().isVisible()); self.assertGreater(block.height(), 0); self.assertIsNone(block.graphicsEffect())
            self.assertFalse(block.findChildren(QGraphicsOpacityEffect))

    def test_reply_waits_for_the_message_to_land(self):
        """v1.0.6.1 review: the options never show before the link has arrived in its place."""
        w = self.window(); w.show(); p = w.chat_download; self.app.processEvents()
        with patch('app.chat_download.calm', return_value=False), patch('app.chat_widgets.calm', return_value=False):
            p.composer.field.setText('https://example.org/v')
            with self.fake_start(w): p.send()
            ex = p.ex; self.assertFalse(ex.landed)
            self.catalog(w)
            self.assertFalse(ex.video.shown); self.assertFalse(p.options.shown)   # analysis was faster than the flight
            ex.land()
            self.assertTrue(ex.video.shown); self.assertTrue(p.options.shown)

    def test_frame_clock_never_jumps_after_a_pause(self):
        from PySide6.QtGui import QWindow
        from app import frame_clock
        from app.chat_widgets import _Job, EASE
        from PySide6.QtWidgets import QWidget
        clock = frame_clock.FrameClock(QWindow()); owner = QWidget(); values = []
        job = _Job(clock, owner, 400, values.append, EASE(), 0.0, 1.0, None); clock.add(job)
        now = [100.0]
        with patch('app.frame_clock.time.monotonic', side_effect=lambda: now[0]):
            clock.frame(); now[0] += 0.5; clock.frame()   # half a second without frames (the app was busy)
        self.assertLessEqual(job.elapsed, frame_clock.MAX_STEP)   # it continues from where it was
        self.assertLess(values[-1], 0.3)

    def test_frame_clock_works_on_the_pages(self):
        """c012 regression: the pages keep the main window in `self.window`, so the clock must not call widget.window()."""
        from app import frame_clock
        w = self.window(); w.show(); self.app.processEvents(); p = w.chat_download
        with patch.object(frame_clock.QGuiApplication, 'platformName', return_value='cocoa'), \
             patch('app.chat_download.calm', return_value=False), patch('app.chat_widgets.calm', return_value=False):
            self.assertIsNotNone(frame_clock.clock_for(p)); self.assertIsNotNone(frame_clock.clock_for(w.images_page if hasattr(w, 'images_page') else p))
            p.composer.field.setText('https://example.org/v')
            with self.fake_start(w): p.send()
            self.assertEqual(len(p.exchanges), 1); self.assertIsNotNone(p._moving)
            for _ in range(40): self.app.processEvents(); __import__('time').sleep(0.02)
            self.assertGreater(p.dock, 0.0)

    def test_finished_download_shows_the_player_under_the_buttons(self):
        """v1.0.6.1 (mockup "Player integrado"): Abrir no player · Mostrar na pasta, and the player below."""
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w); ex = p.ex
        video = Path(self.temp.name) / 'video.mp4'; video.write_bytes(b'0' * 10)
        ex.summary_pills[1].setText('MP4'); ex.finished({'path': str(video), 'status': 'completed'})
        self.assertEqual(ex.play_button.text(), 'Abrir no player')
        self.assertIsNotNone(ex.player); self.assertTrue(ex.player_block.shown); self.assertEqual(ex.player.width(), 684)
        # c036: the first time the player comes folded (only the controls), glued under the card
        self.assertTrue(ex.player.folded); self.assertTrue(ex.player.stage.isHidden()); self.assertTrue(ex.card.property('joinBottom'))
        ex.player.toggle_fold(); self.assertEqual(w.store.get('player_open'), '1')   # opened: remembered for the next ones
        from app.inline_player import InlinePlayer
        again = InlinePlayer(str(video), store=w.store); self.assertFalse(again.folded); self.assertEqual(again.stage.height(), round(682 * 9 / 16))
        song = Path(self.temp.name) / 'song.mp3'; song.write_bytes(b'0' * 10)
        from app.inline_player import InlinePlayer
        audio = InlinePlayer(song); self.assertTrue(audio.stage.isHidden()); self.assertTrue(audio.float_button.isHidden())
        audio.change_speed(1); self.assertEqual(audio.speed_button.text(), '1,25×')
        for _ in range(4): audio.change_speed(1)
        self.assertEqual(audio.speed_button.text(), '1×')

    def test_clip_times_can_be_typed_and_long_videos_fit(self):
        from app.chat_download import parse_time
        self.assertEqual(parse_time('3:06'), 186); self.assertEqual(parse_time('1:30:00'), 5400); self.assertEqual(parse_time('90'), 90)
        self.assertIsNone(parse_time('3:75')); self.assertIsNone(parse_time('abc'))
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w, duration=6000)
        p.part_segments.changed.emit(1); self.app.processEvents()
        field = p.end_box.value; field.setText('1:30:00'); field.editingFinished.emit()
        self.assertEqual(p.clip_values()[1], 5400); self.assertEqual(field.text(), '1:30:00')
        self.assertGreaterEqual(field.width(), 74)
        field.setText('xx'); field.editingFinished.emit(); self.assertEqual(field.text(), '1:30:00')   # not a time: back to the last one
        p.start_box.value.setText('2:00:00'); p.start_box.value.editingFinished.emit()   # after the end: stays before it
        a, b = p.clip_values(); self.assertLess(a, b)

    def test_each_new_video_starts_whole(self):
        """v1.0.6.1: the clip chosen for one video is not carried to the next one."""
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/a')
        with self.fake_start(w): p.send()
        self.catalog(w); p.part_segments.changed.emit(1); self.assertEqual(w.partial_controls.mode.currentIndex(), 1)
        p.set_clip(186, 538)
        p.composer.field.setText('https://example.org/b')
        w.process = None
        with self.fake_start(w): p.send()
        self.catalog(w)
        self.assertEqual(w.partial_controls.mode.currentIndex(), 0); self.assertTrue(p.trim_card.isHidden())
        self.assertEqual(p.clip_values(), (0.0, 60.0))

    def test_player_is_painted_and_remembers_the_volume(self):
        """v1.0.6.1 (c014 review): no native video window (it stayed black and made the page paint twice while
        scrolling); the volume set in one player is the volume of the next ones."""
        from app.inline_player import InlinePlayer, VideoView
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w); ex = p.ex
        video = Path(self.temp.name) / 'video.mp4'; video.write_bytes(b'0' * 10)
        ex.finished({'path': str(video), 'status': 'completed'})
        player = ex.player
        names = {type(x).__name__ for x in player.findChildren(QWidget)}
        self.assertNotIn('QVideoWidget', names)
        self.assertFalse(any(x.testAttribute(Qt.WidgetAttribute.WA_NativeWindow) for x in w.findChildren(QWidget)))
        player.volume.changed.emit(0.35); player.set_volume(0.35)
        self.assertEqual(w.store.get('player_volume'), '0.35')
        song = Path(self.temp.name) / 'song.mp3'; song.write_bytes(b'0' * 10)
        other = InlinePlayer(song, store=w.store); self.assertAlmostEqual(other.volume.value, 0.35)
        view = VideoView(); self.assertTrue(view.testAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent))

    def test_mac_plays_matroska_from_a_quick_copy(self):
        from app import inline_player
        with patch.dict(os.environ, {'QT_MEDIA_BACKEND': 'darwin'}):
            self.assertTrue(inline_player.needs_copy('/x/video.mkv')); self.assertTrue(inline_player.needs_copy('/x/a.webm'))
            self.assertFalse(inline_player.needs_copy('/x/video.mp4')); self.assertFalse(inline_player.needs_copy('/x/song.mp3'))
            video = Path(self.temp.name) / 'v.mkv'; video.write_bytes(b'0' * 10)
            target = inline_player.copy_target(video); self.assertEqual(target.suffix, '.mp4'); self.assertEqual(target, inline_player.copy_target(video))
        with patch.dict(os.environ, {'QT_MEDIA_BACKEND': 'ffmpeg'}):
            self.assertFalse(inline_player.needs_copy('/x/video.mkv'))


if __name__ == '__main__':
    unittest.main()
