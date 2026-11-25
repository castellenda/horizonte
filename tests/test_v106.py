"""v1.0.6: window with the sections on top, Baixar as a conversation, the queue panel."""
import os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication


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

    def test_green_dot_on_historico_until_opened(self):
        w = self.window(); tab = w.topbar.switcher.tabs['history']
        w.mark_history_new(); self.assertTrue(tab.dot)
        w.navigate('history'); self.assertFalse(tab.dot)


class Conversation(Base):
    def test_link_becomes_a_message_then_the_options(self):
        w = self.window(); p = w.chat_download
        self.assertEqual(p.state, 'hero'); self.assertEqual(p.dock, 0.0)
        p.composer.field.setText('nada')
        with patch('PySide6.QtWidgets.QMessageBox.warning') as warning: p.send()
        warning.assert_called_once(); self.assertEqual(p.state, 'hero')   # an invalid link keeps the start
        p.composer.field.setText('https://www.youtube.com/watch?v=abc')
        with self.fake_start(w) as start: p.send()
        self.assertEqual(start.call_args.args[0]['action'], 'analyze')
        self.assertEqual(p.state, 'thinking'); self.assertEqual(p.dock, 1.0); self.assertTrue(p.think.shown)
        self.assertEqual(p.composer.field.text(), '')  # the link left the box: it is the message now
        self.catalog(w)
        self.assertEqual(p.state, 'options'); self.assertFalse(p.think.shown); self.assertTrue(p.options.shown)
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
        self.assertFalse(p.play_button.isHidden()); self.assertFalse(p.reveal_button.isHidden()); self.assertTrue(p.follow_block.shown)
        self.assertTrue(w.topbar.switcher.tabs['history'].dot)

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

    def test_while_downloading_a_new_link_is_offered_to_the_queue(self):
        w = self.window(); p = w.chat_download; q = w.download_queue
        w.process = MagicMock(); q.active_id = 'running'
        p.composer.field.setText('https://example.org/second')
        with patch.object(w, 'start_job') as start: p.send()
        start.assert_not_called(); self.assertEqual(p.state, 'busy'); self.assertTrue(p.busy_block.shown)
        with patch.object(q, 'schedule'), patch('app.queue_view.DownloadQueueView.scope', return_value='auto'): p.queue_link()
        self.assertEqual(p.state, 'running'); self.assertEqual(q.model.get(p.item_id)['url'], 'https://example.org/second')
        q.active_id = None; w.process = None

    def test_new_conversation_and_companion_link(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w)
        w.topbar.new_button.click()
        self.assertEqual(p.state, 'hero'); self.assertEqual(p.dock, 0.0); self.assertFalse(p.bot_block.shown)
        p.offer('https://example.org/from-browser')
        self.assertEqual(p.composer.field.text(), 'https://example.org/from-browser'); self.assertEqual(p.state, 'hero')

    def test_redownload_from_history_opens_an_exchange(self):
        w = self.window(); p = w.chat_download
        with self.fake_start(w): w.prepare_redownload('https://example.org/again')
        self.assertIs(w.pages.currentWidget(), p); self.assertEqual(p.state, 'thinking')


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
        w.new_conversation(); self.assertEqual(shell.state, 'hero'); self.assertEqual(shell.dock, 0.0)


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
        self.assertTrue(w.topbar.switcher.tabs['history'].dot)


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


if __name__ == '__main__':
    unittest.main()
