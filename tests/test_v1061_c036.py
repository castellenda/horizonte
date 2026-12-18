"""v1.0.6.1 c036 - canvas "Player unido" and "Transcrição v2" (approved 29/11)."""
import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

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
        def close(): w.process = None; w.transcription_page.process = None; w._closing = True; w.close(); self.app.processEvents()
        self.addCleanup(close)
        return w
    def project(self, path, kind='url', file=None):
        from app import transcription_project as data
        doc = dict(metadata=dict(duration=30), speakers={'SPEAKER_01': {}, 'SPEAKER_02': {}},
                   segments=[dict(id='0', start=0.8, end=5.8, text='primeira fala', speaker_id='SPEAKER_01', words=[]),
                             dict(id='1', start=21.9, end=28.2, text='segunda fala', speaker_id='SPEAKER_02', words=[])],
                   diarization=dict(turns=[], exclusive_turns=[]))
        source = dict(kind=kind, url='https://www.youtube.com/watch?v=x', title='Froid') if kind == 'url' else dict(kind='local', file=str(file), title='Froid')
        project = data.create(doc, source, dict(speakers=True, timecodes=True), 'b' * 32); data.save(project, path)
        return project


class PlayerJoined(Base):
    def test_folded_first_then_remembered(self):
        from app.inline_player import InlinePlayer
        w = self.window(); video = Path(self.temp.name) / 'v.mp4'; video.write_bytes(b'0' * 10)
        first = InlinePlayer(str(video), store=w.store, joined=True)
        self.assertTrue(first.folded); self.assertTrue(first.property('joinTop'))
        first.toggle_fold(); self.assertEqual(w.store.get('player_open'), '1')
        self.assertFalse(InlinePlayer(str(video), store=w.store).folded)
        second = InlinePlayer(str(video), store=w.store); second.toggle_fold(); self.assertEqual(w.store.get('player_open'), '0')
        self.assertTrue(InlinePlayer(str(video), store=w.store).folded)

    def test_player_sits_under_the_card_and_done_goes_to_the_buttons(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://example.org/v')
        with patch.object(w, 'start_job', side_effect=lambda job: (setattr(w, 'active_job', dict(job)), setattr(w, 'process', MagicMock()))): p.send()
        w.process = None; w.catalog = {'title': 'V', 'duration': 60, 'uploader': 'C', 'formats': []}; w.catalog_url = w.pending_url; p.on_event({'event': 'catalog'})
        ex = p.ex; video = Path(self.temp.name) / 'video.mp4'; video.write_bytes(b'0' * 10)
        ex.finished({'path': str(video), 'status': 'completed'})
        self.assertTrue(ex.video.content().isAncestorOf(ex.player)) if hasattr(ex.video, 'content') else None
        self.assertTrue(ex.player_block.parentWidget() is not None and ex.card.parentWidget() is ex.player_block.parentWidget())
        self.assertGreaterEqual(ex.tail.indexOf(ex.done_text), 0); self.assertGreater(ex.tail.indexOf(ex.done_text), ex.tail.indexOf(ex.reveal_button))


class Transcription(Base):
    def page(self):
        w = self.window(); w.navigate('transcribe'); p = w.transcription_page
        return w, p

    def test_short_times_and_default_layout(self):
        from app.transcription_review import short_time
        from app.transcription_toolbox import DEFAULT, MENU
        self.assertEqual(short_time(21.94), '0:21'); self.assertEqual(short_time(3723), '1:02:03'); self.assertEqual(short_time(0), '0:00')
        self.assertEqual(DEFAULT['cols'][0], ['locutores', 'fala', 'trecho']); self.assertNotIn('video', MENU)

    def test_locutor_card_holds_who_speaks_and_the_names(self):
        w, p = self.page(); card = p.toolbox.cards['locutores'].content
        self.assertTrue(card.isAncestorOf(p.assignment_box)); self.assertTrue(card.isAncestorOf(p.speaker_box))
        self.assertFalse(p.toolbox.cards['fala'].content.isAncestorOf(p.assignment_box))
        self.assertIsNotNone(p.preview.pick_speaker)

    def test_options_card_has_the_count_and_the_terms(self):
        w, p = self.page()
        self.assertTrue(p.chat_terms_inside.isAncestorOf(p.chat_terms))
        p.chat_count.pick(3); self.assertEqual(p.expected_speakers.value(), 3); self.assertIn('3', p.chat_count_note.text())
        p.chat_count.pick(0); self.assertEqual(p.expected_speakers.value(), 0)

    def test_step_dots_follow_the_rows(self):
        from app.transcription_chat import compact_stages
        w, p = self.page()
        p.chat_stage_audio.set('done'); p.chat_stage_text.set('run', right='42%'); p.chat_stage_words.skip = True; p.chat_stage_voices.skip = False
        compact_stages(p)
        self.assertEqual([s for _, s in p.chat_dots.items], ['done', 'run', 'wait']); self.assertEqual(p.chat_now_right.text(), '42%')
        p.chat_dots.resize(300, 18); p.chat_dots.grab()

    def test_layer_opens_closes_and_a_new_link_waits_for_it(self):
        from app import transcription_chat as tc
        w, p = self.page(); path = Path(self.temp.name) / 'p.json'; self.project(path)
        p.load_project(str(path)); tc.open_layer(p, animate=False)
        self.assertTrue(p.chat_layer_open); self.assertTrue(p.chat.thread.isHidden())
        sent = []
        with patch.object(tc, 'begin', side_effect=lambda *a: sent.append(a)), patch.object(p, 'start', lambda *a, **k: None):
            tc.send(p, 'https://www.youtube.com/watch?v=abc')
        self.assertFalse(p.chat_layer_open); self.assertFalse(p.chat.thread.isHidden()); self.assertTrue(sent)

    def test_layer_moves_with_motion_on(self):
        from PySide6.QtTest import QTest
        from app import transcription_chat as tc
        w, p = self.page(); w.resize(1100, 800); w.show(); self.app.processEvents()
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path)); tc.close_layer(p, animate=False)
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            tc.open_layer(p); QTest.qWait(1200); self.assertTrue(p.chat_layer.isVisible())
            done = []; tc.close_layer(p, lambda: done.append(1)); QTest.qWait(1000); self.assertTrue(done); self.assertFalse(p.chat_layer.isVisible())

    def test_old_transcription_keeps_a_card_that_asks_about_unsaved_changes(self):
        from app import transcription_chat as tc
        w, p = self.page(); path = Path(self.temp.name) / 'p.json'; self.project(path)
        p.load_project(str(path)); p.chat_title.setText('Froid'); p.chat_dirty = True
        card = tc.snapshot(p); self.assertIsInstance(card, tc.DoneCard); self.assertFalse(card.question.isHidden())
        card.keep.click(); self.assertTrue(card.question.isHidden()); self.assertIn('salvas', card.note.text())
        self.assertFalse(p.chat_dirty)

    def test_history_reopens_the_transcription_in_the_app(self):
        w = self.window(); path = Path(self.temp.name) / 'p.json'; self.project(path)
        text = Path(self.temp.name) / 'p.txt'; text.write_text('x', encoding='utf-8')
        record_id = w.store.record_transcription('transcription:1', 'Froid', str(text), project=str(path))
        record = w.store.history_item(record_id); self.assertEqual(json.loads(record['partial_json'])['project'], str(path))
        with patch.object(w.transcription_page, 'load_project') as load: w.open_history_file(record)
        load.assert_called_once_with(str(path))

    def test_video_card_only_for_a_local_video(self):
        from app.review_video import local_video
        path = Path(self.temp.name) / 'p.json'; self.assertIsNone(local_video(self.project(path)))
        film = Path(self.temp.name) / 'f.mp4'; film.write_bytes(b'0' * 10)
        self.assertEqual(local_video(self.project(path, 'local', film)), film)
        w, p = self.page(); p.toolbox.show_video(True); self.assertIn('video', p.toolbox.active())
        p.toolbox.save(); self.assertNotIn('video', json.loads(w.store.get('transcription_toolbox_v2')).get('cols')[0])
        p.toolbox.show_video(False); self.assertNotIn('video', p.toolbox.active())

    def test_clip_fields_select_everything_on_focus(self):
        from app.clip_card import _select_all
        w, p = self.page(); self.assertFalse(p.clip_start.isReadOnly())
        p.clip_start.setText('00:00:16'); _select_all.eventFilter(p.clip_start, type('E', (), {'type': lambda self: __import__('PySide6.QtCore', fromlist=['QEvent']).QEvent.Type.FocusIn})())
        self.app.processEvents(); self.assertEqual(p.clip_start.selectedText(), '00:00:16')


if __name__ == '__main__':
    unittest.main()
