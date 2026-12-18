"""v1.0.4 (teste 1): Settings list + sounds, card v2 + full-height queue, hidden pink mode,
Companion clip + theme sync."""
import json
import os
import struct
import tempfile
import time
import unittest
import uuid
import wave
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / 'companion' / 'extension'


def request(command, **values):
    return dict(v=1, id=uuid.uuid4().hex, created=int(time.time()), command=command, **values)


class Protocol(unittest.TestCase):
    def test_clip_fields_all_or_nothing_and_ordered(self):
        from companion.protocol import validate
        url = 'https://www.youtube.com/watch?v=abcdefghijk'
        ok = validate(request('enqueue', url=url, clip_start=35, clip_end=80, clip_duration=214))
        self.assertEqual(ok['clip_end'], 80)
        for bad in (dict(clip_start=35, clip_end=80), dict(clip_start=80, clip_end=35, clip_duration=214),
                    dict(clip_start=0, clip_end=300, clip_duration=214), dict(clip_start=1.5, clip_end=3, clip_duration=9),
                    dict(clip_start=1, clip_end=3, clip_duration=9, download_type='playlist')):
            with self.assertRaises(ValueError, msg=bad):
                validate(request('enqueue', url=url, **bad))
        with self.assertRaises(ValueError):
            validate(request('status', task_id=uuid.uuid4().hex, clip_start=1, clip_end=2, clip_duration=3))

    def test_set_theme(self):
        from companion.protocol import validate
        for theme in ('light', 'dark', 'pink'):
            self.assertEqual(validate(request('set_theme', theme=theme))['theme'], theme)
        for bad in (request('set_theme'), request('set_theme', theme='blue'), request('ping', theme='dark')):
            with self.assertRaises(ValueError):
                validate(bad)


class Sounds(unittest.TestCase):
    def test_each_event_has_its_own_sound_and_the_pink_set_differs(self):
        from app import sounds
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'DOWNLOADER_DATA': folder}):
            files = {}
            for pink in (False, True):
                for name in ('download', 'transcription', 'error'):
                    path = sounds.path_for(name, pink)
                    with wave.open(str(path)) as handle:
                        self.assertEqual((handle.getnchannels(), handle.getsampwidth(), handle.getframerate()), (1, 2, 44100))
                        frames = handle.readframes(handle.getnframes())
                    samples = struct.unpack('<%dh' % (len(frames) // 2), frames)
                    self.assertGreater(max(map(abs, samples)), 3000)          # audible
                    self.assertLess(handle.getnframes() / 44100, 1.6)          # short
                    files[(pink, name)] = path.read_bytes()
            self.assertEqual(len(set(files.values())), 6)

    def test_switches_are_respected_and_listen_always_plays(self):
        from app import sounds
        store = {'sound_download': '0'}
        class S:
            def get(self, key, default=''): return store.get(key, default)
        with patch.object(sounds, 'path_for', return_value=Path('/nonexistent.wav')) as path:
            self.assertFalse(sounds.play('download', S()))
            path.assert_not_called()
            sounds.play('download', S(), force=True)
            path.assert_called_once()


class PinkTheme(unittest.TestCase):
    def tearDown(self):
        from app import theme
        theme.set_mode('dark')

    def test_pink_is_a_full_palette_treated_as_light(self):
        from app import theme
        self.assertEqual(set(theme.PINK), set(theme.DARK))
        theme.set_mode('pink')
        self.assertEqual(theme.mode(), 'pink'); self.assertFalse(theme.is_dark())
        self.assertEqual(theme.T('window'), '#FFE6F1')
        self.assertIn('#FFE6F1', theme.build_style())
        self.assertEqual(theme.C('#62e9ad'), theme.PINK['accent'])     # legacy accent follows the mode
        theme.set_mode('nonsense'); self.assertEqual(theme.mode(), 'dark')

    def test_appearance_store_accepts_pink(self):
        from app import theme
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'DOWNLOADER_DATA': folder}):
            os.environ.pop('HORIZONTE_APPEARANCE', None)
            theme.save_appearance('pink'); self.assertEqual(theme.stored_appearance(), 'pink')


class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.env = patch.dict(os.environ, {'DOWNLOADER_DATA': cls.folder.name}); cls.env.start()
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        from app.ui import Window as W
        cls.w = W(); cls.w.resize(1440, 900); cls.w.show()
        for _ in range(5): cls.app.processEvents()

    @classmethod
    def tearDownClass(cls):
        cls.w._closing = True; cls.w.close(); cls.w.deleteLater(); cls.app.processEvents()
        cls.env.stop(); cls.folder.cleanup()

    def test_settings_switches_and_sound_rows(self):
        from app.switch import Switch
        w = self.w
        for control, key in ((w.full_verification, 'full_verification'), (w.background_close, 'background_on_close'),
                             (w.performance_log, 'performance_log'), (w.sound_queue_end, 'sound_queue_end'),
                             *((control, key) for key, control in w.sound_switches.items())):
            self.assertIsInstance(control, Switch)
            before = control.isChecked(); control.setChecked(not before)
            self.assertEqual(w.store.get(key), '0' if before else '1'); control.setChecked(before)
        self.assertEqual(set(w.sound_switches), {'sound_download', 'sound_transcription', 'sound_error'})

    def test_card_v2_order_without_captions_and_action_in_the_row(self):
        w = self.w
        widgets = [field.layout().itemAt(1).widget() for field in w.preference_fields]
        self.assertEqual(widgets, [w.kind, w.partial_controls.mode, w.quality, w.container, w.destination_button])
        for field in w.preference_fields:
            caption = field.layout().itemAt(0).widget(); self.assertTrue(caption.isHidden())
        self.assertEqual(w.kind.itemText(1), 'Áudio')
        self.assertEqual([w.partial_controls.mode.itemText(i) for i in range(2)], ['Completo', 'Trecho'])
        index = w.controls_layout.indexOf(w.enqueue_button)
        self.assertGreaterEqual(index, 0); self.assertEqual(w.controls_layout.getItemPosition(index)[:2], (0, 5))

    def test_best_resolution_names_the_top_of_the_video(self):
        from app.catalog import summarize
        w = self.w
        cat = summarize({'id': 'abcdefghijk', 'title': 'T', 'duration': 20, 'formats': [
            {'format_id': 'a', 'url': 'https://e/a', 'vcodec': 'none', 'acodec': 'mp4a', 'ext': 'm4a'},
            *[{'format_id': str(h), 'url': 'https://e/v', 'vcodec': 'avc1', 'acodec': 'none', 'ext': 'mp4', 'height': h} for h in (2160, 1080)]]})
        with patch.object(w.download_queue, 'schedule'):
            w.pending_url = 'https://www.youtube.com/watch?v=abcdefghijk'; w.url.setText(w.pending_url)
            w.handle_event(dict(event='catalog', catalog=cat))
        self.assertEqual(w.quality.itemText(0), '4K'); self.assertIsNone(w.quality.itemData(0))

    def test_queue_fills_the_window(self):
        w = self.w; q = w.download_queue; w.navigate('classic')  # v1.0.6: the list on the previous screen
        with patch.object(q, 'schedule'):
            q.model.add(['https://example.org/a', 'https://example.org/b'], q.policy())
            q.refresh()
        for _ in range(10): self.app.processEvents()
        q.fit_height()
        bottom = q.mapTo(w.download_body, q.rect().bottomLeft()).y()
        self.assertGreater(q.table.height(), 2 * 60)                       # more than its two rows
        self.assertLessEqual(abs(w.download_scroll.viewport().height() - w.main_layout.contentsMargins().bottom() - bottom), 24)

    def test_video_audio_and_full_clip_are_side_by_side_buttons(self):
        w = self.w
        for segments, combo in ((w.kind_segments, w.kind), (w.partial_segments, w.partial_controls.mode)):
            self.assertTrue(combo.isHidden()); self.assertEqual(len(segments.buttons), 2)
            segments.buttons[1].click(); self.assertEqual(combo.currentIndex(), 1); self.assertTrue(segments.buttons[1].isChecked())
            combo.setCurrentIndex(0); self.assertTrue(segments.buttons[0].isChecked())
            combo.setEnabled(False); self.assertFalse(segments.buttons[0].isEnabled()); combo.setEnabled(True)
        self.assertEqual([b.text() for b in w.kind_segments.buttons], ['Vídeo', 'Áudio'])
        self.assertEqual([b.text() for b in w.partial_segments.buttons], ['Completo', 'Trecho'])

    def test_transcription_review_stays_in_the_left_tabs_like_103(self):
        # teste 3: the user preferred the 1.0.3 distribution (review = second tab on the left).
        w = self.w; p = w.transcription_page
        w.navigate('transcribe')
        for width in (1600, 1000):
            w.resize(width, 900)
            for _ in range(10): self.app.processEvents()
            p.update_layout_size()
            self.assertFalse(p.three_columns); self.assertEqual(p.inspector_tabs.isHidden(), bool(getattr(p, 'chat_mode', False)))   # v1.0.6.1: the conversation shows only the review tab
            self.assertIn(p.review_holder, p.inspector_pages.pages); self.assertTrue(p.side_scroller.isHidden())
        w.resize(1440, 900); w.navigate('download')

    def test_transcript_gutter_shows_time_and_speaker_and_copy_follows_toggles(self):
        import sys
        sys.path.insert(0, str(Path(__file__).parent))
        import test_review_096 as base
        from app import transcription_project as data
        from PySide6.QtGui import QTextCursor
        w = self.w; p = w.transcription_page; w.navigate('transcribe'); w.resize(1440, 900)
        path = Path(self.folder.name) / 'gutter.json'; data.save(base.aligned(), path); p.load_project(path)
        for _ in range(10): self.app.processEvents()
        rows = p.preview.rows
        self.assertTrue(rows); self.assertEqual(rows[0]['time'], '5:00')   # c036: minutes and seconds only; self.assertTrue(rows[0]['name'])
        self.assertEqual(p.preview.toPlainText().count('['), p.preview.toPlainText().count(']'))  # inline headers still in the text
        p.view_speakers.setChecked(True); p.view_timecodes.setChecked(True)
        span = p.review_spans[1]
        cursor = p.preview.textCursor(); cursor.setPosition(span['start']); cursor.setPosition(span['start'] + 5, QTextCursor.MoveMode.KeepAnchor); p.preview.setTextCursor(cursor)
        copied = p.preview.createMimeDataFromSelection().text()
        self.assertTrue(copied.startswith('[') and ': ' in copied, copied)
        p.view_timecodes.setChecked(False)
        span = p.review_spans[1]
        cursor = p.preview.textCursor(); cursor.setPosition(span['start']); cursor.setPosition(span['start'] + 5, QTextCursor.MoveMode.KeepAnchor); p.preview.setTextCursor(cursor)
        self.assertFalse(p.preview.createMimeDataFromSelection().text().startswith('['))
        p.preview.select_group(rows[-1]['group_ids']); self.assertEqual(p.review_ids, rows[-1]['group_ids'])
        self.assertEqual(p.participant_columns, 1); self.assertTrue(all(c.text().endswith(('fala', 'falas')) for c in p.participant_counts.values()))
        self.assertTrue(p.toolbox.cards['locutores'].content.isAncestorOf(p.assignment_box))   # c036: its own card (Locutor)
        w.navigate('download')

    def test_player_strip_is_one_line_with_the_same_controls(self):
        from app.review_player import ReviewPlayer
        r = ReviewPlayer(); r.resize(900, 60); r.show()
        for _ in range(5): self.app.processEvents()
        self.assertTrue(r.timeline.isHidden()); self.assertTrue(r.context_options.isHidden()); self.assertTrue(r.title_label.isHidden())
        self.assertTrue(r.play_button.round); self.assertEqual(r.play_button.width(), r.play_button.height())
        self.assertEqual(r.play_button.height(), r.speed_button.height())
        self.assertGreaterEqual(r.waveform.x(), r.play_button.geometry().right())   # the button sits beside the waveform, never over it
        r.context_chip.click(); self.assertEqual(r.context_options.currentData(), 2)
        r.context_options.setCurrentIndex(0); self.assertFalse(r.context_chip.isChecked())
        self.assertEqual(r.continuous.text(), ''); self.assertTrue(r.continuous.accessibleName())
        tops = {w.geometry().center().y() for w in (r.play_button, r.waveform, r.speed_button, r.context_chip)}
        self.assertLessEqual(max(tops) - min(tops), 2)   # one line
        r.fold_button.setChecked(False); self.assertTrue(r.waveform.isHidden()); self.assertFalse(r.play_button.isHidden())
        r.close()

    def test_analysing_a_link_is_silent_only_transcriptions_sound(self):
        from app import sounds
        p = self.w.transcription_page
        class Proc: pass
        for action, expected in (('analyze', []), ('transcribe', ['transcription'])):
            with patch.object(sounds, 'play') as play, patch.object(p, 'read'), patch.object(p, 'read_error'), \
                    patch('app.transcription_view.cleanup_media'), patch.object(p, 'render_result', create=True):
                p.process = Proc(); p.current_action = action; p.cancelled = False; p.result = {'ok': True}; p.terminal = None
                try: p.finished(0)
                except Exception: pass
                self.assertEqual([c.args[0] for c in play.call_args_list], expected, action)

    def test_holding_the_logo_turns_pink_and_a_click_goes_back(self):
        from app import theme, sounds
        w = self.w
        with patch.object(sounds, 'play') as play, patch('app.theme.save_appearance'), patch('app.completion_glow.reduce_motion', return_value=True):
            w.hold_theme()
            self.assertEqual(theme.mode(), 'pink'); play.assert_called_with('pink_on', w.store, force=True)
            w.toggle_theme(); self.assertEqual(theme.mode(), 'dark')

    def test_brand_mark_hold_runs_on_hold_not_click(self):
        from app.visuals import BrandMark
        from PySide6.QtCore import QPointF, Qt, QEvent
        from PySide6.QtGui import QMouseEvent
        clicks, holds = [], []
        mark = BrandMark(20, on_click=lambda: clicks.append(1), on_hold=lambda: holds.append(1)); mark.HOLD_MS = 30
        def press(kind):
            return QMouseEvent(kind, QPointF(5, 5), QPointF(5, 5), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        mark.mousePressEvent(press(QEvent.Type.MouseButtonPress)); mark.mouseReleaseEvent(press(QEvent.Type.MouseButtonRelease))
        self.assertEqual((clicks, holds), ([1], []))
        mark.mousePressEvent(press(QEvent.Type.MouseButtonPress))
        deadline = time.monotonic() + 2
        while not holds and time.monotonic() < deadline: self.app.processEvents()
        mark.mouseReleaseEvent(press(QEvent.Type.MouseButtonRelease))
        self.assertEqual((clicks, holds), ([1], [1]))

    def test_companion_clip_and_theme_through_the_bridge(self):
        from app.companion_bridge import CompanionServer
        from app import theme
        w = self.w; q = w.download_queue
        server = CompanionServer.__new__(CompanionServer); server.window = w; server.connections = 0
        with patch.object(q, 'schedule'):
            result = server.handle(request('enqueue', url='https://www.youtube.com/watch?v=abcdefghijk', download_type='video',
                                           clip_start=35, clip_end=80, clip_duration=214))
            self.assertTrue(result['ok'], result); self.assertIn('theme', result)
            clip = q.model.get(result['task_ids'][0])['job']['clip']
            self.assertEqual((clip['start'], clip['end'], clip['source_duration'], clip['video_id']), (35, 80, 214, 'abcdefghijk'))
            refused = server.handle(request('enqueue', url='https://vimeo.com/123', clip_start=1, clip_end=5, clip_duration=9))
            self.assertEqual(refused['code'], 'CLIP_YOUTUBE_ONLY')
        with patch('app.theme.save_appearance'), patch('app.sounds.play'), patch('app.completion_glow.reduce_motion', return_value=True):
            answer = server.handle(request('set_theme', theme='light'))
            self.assertEqual((answer['code'], answer['theme'], theme.mode()), ('THEME_SET', 'light', 'light'))
            answer = server.handle(request('set_theme', theme='pink')); self.assertEqual(theme.mode(), 'pink')
            w.toggle_theme('dark')


class CompanionFiles(unittest.TestCase):
    def test_popup_has_clip_controls_format_before_resolution_and_theme_switch(self):
        html = (EXT / 'popup.html').read_text(encoding='utf-8')
        for name in ('brand', 'clip-mode', 'clip-full', 'clip-part', 'clip-box', 'clip-start', 'clip-end', 'clip-start-now', 'clip-end-now', 'clip-space'):
            self.assertRegex(html, rf'id="{name}"')
        self.assertLess(html.index('id="format-trigger"'), html.index('id="resolution-trigger"'))
        manifest = json.loads((EXT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertIn('scripting', manifest['permissions']); self.assertEqual(manifest['version'], '1.0.6')
        css = (EXT / 'popup.css').read_text(encoding='utf-8')
        for selector in (':root[data-theme="pink"]', ':root[data-theme="dark"]', '::view-transition-new(root)', '#brand'):
            self.assertIn(selector, css)
        js = (EXT / 'background.js').read_text(encoding='utf-8')
        self.assertIn("'set_theme'", js); self.assertIn('clip_duration', js)


if __name__ == '__main__':
    unittest.main()


class ClipRetry(unittest.TestCase):
    def test_transient_ffmpeg_refusal_is_retried_with_fresh_extraction(self):
        from app import worker
        calls = []
        class Workspace:
            def __init__(self, job, root): pass
            def __enter__(self): return self
            def __exit__(self, *exc): return False
        def flaky(job):
            calls.append(job)
            if len(calls) < 3: raise RuntimeError('ERROR: ffmpeg exited with code 8')
            return {'path': 'ok'}
        job = {'clip': {'task_id': 'a' * 32}, 'action': 'queued_download'}
        with patch('app.partial_download.Workspace', Workspace), patch.object(worker, '_execute', flaky), patch.object(worker, 'emit'):
            self.assertEqual(worker.execute(job), {'path': 'ok'}); self.assertEqual(len(calls), 3)
        calls.clear()
        with patch('app.partial_download.Workspace', Workspace), patch.object(worker, '_execute', side_effect=RuntimeError('ERROR: ffmpeg exited with code 8')) as run, patch.object(worker, 'emit'):
            with self.assertRaisesRegex(RuntimeError, 'interrompeu o corte'): worker.execute(job)
            self.assertEqual(run.call_count, worker.CLIP_ATTEMPTS)
        with patch('app.partial_download.Workspace', Workspace), patch.object(worker, '_execute', side_effect=ValueError('O vídeo ou a duração mudou.')) as run, patch.object(worker, 'emit'):
            with self.assertRaises(ValueError): worker.execute(job)
            self.assertEqual(run.call_count, 1)                     # real errors are not retried
