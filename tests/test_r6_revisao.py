"""R6 revisão geral (02/11): transcription start, cancel, shared animations, interval,
text follow, timestamps, Companion speakers/animations, waveform/handles, queue."""
import json, os, re, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QProcess, QPointF, Qt, QEvent
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

EXT = Path('companion/extension')


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name, HORIZON_REDUCE_MOTION='0'); self.env.start()

    def tearDown(self):
        self.env.stop(); self.temp.cleanup()

    def window(self, show=True):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        if show: w.resize(1300, 820); w.show(); self.app.processEvents()
        self.addCleanup(self.close, w)
        return w

    def close(self, w):
        w.download_queue.active_id = None
        p = w.transcription_page
        if p.process is not None and not isinstance(p.process, QProcess): p.process = None
        w._closing = True; w.close(); self.app.processEvents()


def mouse(widget, kind, x, button=Qt.MouseButton.LeftButton):
    types = {'press': QEvent.Type.MouseButtonPress, 'move': QEvent.Type.MouseMove, 'release': QEvent.Type.MouseButtonRelease}
    point = QPointF(x, widget.height() / 2)
    event = QMouseEvent(types[kind], point, widget.mapToGlobal(point), button,
                        button if kind != 'release' else Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(widget, event)


class Item1TranscriptionStartsAtOnce(Base):
    def test_processing_panel_appears_on_the_click(self):
        w = self.window(); w.navigate('transcribe'); self.app.processEvents(); p = w.transcription_page
        self.assertFalse(p.operation.isVisible())
        p.url.setText('https://www.youtube.com/watch?v=FU-x4_Zs-MQ')
        with patch.object(QProcess, 'start', lambda *a, **k: None):
            p.start_button.click()
            self.assertTrue(p.busy()); self.assertTrue(p.operation.isVisible())      # no relayout/tab click needed
            self.assertIn('painel de processamento exibido', p.log.toPlainText())
            process = p.process; p.start_button.click(); p.start('transcribe')      # repeated clicks
            self.assertIs(p.process, process)
            p.process.kill() if hasattr(p.process, 'kill') else None
            p.process = None


class Items2And4CancelAndProgress(Base):
    def page(self):
        w = self.window(); w.navigate('transcribe'); p = w.transcription_page
        p.url.setText('https://www.youtube.com/watch?v=FU-x4_Zs-MQ')
        patcher = patch.object(QProcess, 'start', lambda *a, **k: None); patcher.start(); self.addCleanup(patcher.stop)
        p.start_button.click(); self.app.processEvents()
        self.addCleanup(lambda: setattr(p, 'process', None))
        return w, p

    def test_cancel_stops_every_indicator_and_late_updates_are_ignored(self):
        w, p = self.page()
        p.handle_event(dict(event='audio_progress', percent=100))
        p.handle_event(dict(event='transcription_progress', percent=None))
        self.assertEqual(p.transcription.maximum(), 0)                               # indeterminate while working
        self.assertEqual(p.activity.kind, 'processing'); self.assertTrue(p.activity.orbit.state() == p.activity.orbit.State.Running)
        p.cancel()
        self.assertNotEqual(p.transcription.maximum(), 0)                            # bar stops moving at once
        self.assertIsNone(p.activity.kind); self.assertFalse(p.activity.running())
        self.assertEqual(p.stage_states[1].text(), 'Cancelando…')
        self.assertEqual(p.audio.property('taskState'), 'completed')                  # finished stage kept
        p.handle_event(dict(event='transcription_progress', percent=None))           # late worker update
        self.assertNotEqual(p.transcription.maximum(), 0); self.assertIsNone(p.activity.kind)
        with patch.object(p, 'read'), patch.object(p, 'read_error'), patch('app.transcription_view.cleanup_media'):
            p.job_path = self.root / 'job.json'; p.job_path.write_text('{}'); p.process = QProcess(); p.finished(0)
        self.assertEqual(p.stage_states[1].text(), 'Cancelado'); self.assertIn('cancelada', p.status.text())
        self.assertNotEqual(p.transcription.maximum(), 0); self.assertFalse(p.activity.running())

    def test_real_percent_fills_green_unknown_is_indeterminate_completion_passes_once(self):
        from app.theme import C
        w, p = self.page()
        p.handle_event(dict(event='advanced_progress', stage='alignment', percent=86))
        self.assertEqual(p.transcription.value(), 86); self.assertIn(C('#55E2AB'), p.transcription.styleSheet())
        p.handle_event(dict(event='advanced_progress', stage='diarization', percent=None))
        self.assertEqual(p.transcription.maximum(), 0)
        with patch.object(p, 'load_project'):
            p.handle_event(dict(event='complete', paths=[], preview='x'))
        self.assertIsNone(p.activity.kind); self.assertNotEqual(p.transcription.maximum(), 0)
        self.assertIsNotNone(getattr(p, 'operation_glow', None))
        QTest.qWait(1400); from app.completion_glow import CompletionGlow
        self.assertEqual([g for g in p.operation.findChildren(CompletionGlow) if g.isVisible()], [])

    def test_error_ends_animations(self):
        w, p = self.page()
        p.handle_event(dict(event='transcription_progress', percent=None))
        p.handle_event(dict(event='error', message='boom'))
        self.assertIsNone(p.activity.kind); self.assertNotEqual(p.transcription.maximum(), 0)
        self.assertEqual(p.transcription.property('taskState'), 'failed')


class Item3SharedAnimationsInTheQueue(Base):
    def run_to(self, w, phase):
        q = w.download_queue; identity = q.model.add(['https://example.org/v'], q.policy())[0]
        q.active_id = identity; q.phase = 'starting'; q.model.update(identity, status='running'); q.refresh()
        return q, identity

    def test_fill_follows_the_real_percent_then_beams_then_nothing(self):
        w = self.window(); w.navigate('download'); q, identity = self.run_to(w, 'downloading')
        q.observe(dict(event='progress', percent=42.0, downloaded=42, total=100))
        self.assertEqual(q.activity.kind, 'progress'); self.assertAlmostEqual(q.activity.fraction, 0.42)
        q.observe(dict(event='progress', percent=None, downloaded=1, total=0))
        self.assertIsNone(q.activity.kind)                                           # unknown total: no invented fill
        q.observe(dict(event='stage', message='Combinando vídeo e áudio…'))
        self.assertEqual(q.activity.kind, 'processing'); self.assertTrue(q.activity.running())
        self.assertEqual(q.activity.tone, 'accent')                                  # download finishing step is green (02/11)
        from app.theme import C
        self.assertIn(C('#55E2AB'), q.active_badge.styleSheet()); self.assertEqual(q.active_badge.property('taskState'), 'processing')
        q.completion = dict(path=str(self.root / 'v.mp4'), verification=dict(bytes=1, decoded_without_errors=True))
        with patch.object(q, 'schedule'): q.worker_finished(0, False)
        self.assertIsNone(q.activity.kind); self.assertFalse(q.activity.running())
        self.assertIn(identity, q.glows)                                             # the single green pass

    def test_cancel_stops_without_success_pass(self):
        w = self.window(); w.navigate('download'); q, identity = self.run_to(w, 'downloading')
        q.observe(dict(event='stage', message='Combinando vídeo e áudio…'))
        with patch.object(q, 'schedule'): q.worker_finished(1, True)
        self.assertFalse(q.activity.running()); self.assertNotIn(identity, getattr(q, 'glows', {}))

    def test_single_light_follows_a_resized_card(self):
        from PySide6.QtCore import QRect
        from PySide6.QtWidgets import QWidget
        from app.completion_glow import ActivityOverlay
        host = QWidget(); host.resize(300, 80); host.show(); self.addCleanup(host.deleteLater)
        overlay = ActivityOverlay(host, lambda: host.rect(), radius=9); overlay.set_state('processing'); self.app.processEvents()
        host.resize(520, 120); QTest.qWait(120)                                      # e.g. the panel growing on first analysis
        self.assertEqual(overlay.geometry(), host.rect())
        image = overlay.grab().toImage(); lit = 0
        for x in range(0, image.width(), 2):
            for y in (1, 2, image.height() - 2, image.height() - 3):
                if image.pixelColor(x, y).alpha() > 120: lit += 1
        self.assertGreater(lit, 0)
        overlay.clear(); self.assertFalse(overlay.running())

    def test_overlay_never_runs_hidden_and_follows_theme(self):
        from app.completion_glow import ActivityOverlay, beam_color
        import app.theme as theme
        w = self.window(); host = w.download_queue.table.viewport()
        overlay = ActivityOverlay(host, lambda: None); overlay.set_state('processing')
        self.assertFalse(overlay.running())                                          # out of view: no timer
        previous = theme.mode()
        try:
            theme.set_mode('dark'); dark = beam_color().name(); theme.set_mode('light'); light = beam_color().name()
        finally: theme.set_mode(previous)
        self.assertNotEqual(dark, light)


class Item5DefaultInterval(Base):
    def test_turning_on_proposes_a_valid_interval(self):
        w = self.window(); p = w.transcription_page
        p.metadata_event = dict(title='Colômbia', duration=187.16); p.render_metadata()
        p.range_enabled.setChecked(True)
        self.assertEqual((p.range_start.text(), p.range_end.text()), ('00:00:00', '00:00:30'))
        self.assertIn('Duração', p.range_duration.text())
        p.range_enabled.setChecked(False); p.range_start.setText(''); p.range_end.setText('')
        p.metadata_event = dict(title='curto', duration=12.4); p.range_enabled.setChecked(True)
        self.assertEqual((p.range_start.text(), p.range_end.text()), ('00:00:00', '00:00:12'))

    def test_without_duration_it_waits_and_fills_when_it_arrives(self):
        w = self.window(); p = w.transcription_page; p.metadata_event = None
        p.range_start.setText(''); p.range_end.setText('')
        p.range_enabled.setChecked(True)
        self.assertNotIn('inválido', p.range_duration.text().lower()); self.assertIn('Aguardando', p.range_duration.text())
        p.metadata_event = dict(title='x', duration=95); p.render_metadata()
        self.assertEqual((p.range_start.text(), p.range_end.text()), ('00:00:00', '00:00:30'))

    def test_resumed_job_without_interval_leaves_fields_alone(self):
        w = self.window(); p = w.transcription_page
        p.range_start.setText('00:00:10'); p.range_end.setText('00:00:40')
        job = dict(id='a' * 32, action='transcribe', url='https://www.youtube.com/watch?v=FU-x4_Zs-MQ', destination=str(self.root),
                   language=None, device='auto', output='both', source='url', advanced=True,
                   advanced_options=dict(speakers=True, timecodes=True, speakers_expected=0, start=0, end=None))
        with patch('app.advanced_runtime.configuration', return_value=dict(workspace=str(self.root), python='x', ffmpeg_lib='x')), \
             patch.object(QProcess, 'start', lambda *a, **k: None):
            p.start(job=job)
        self.addCleanup(lambda: setattr(p, 'process', None))
        self.assertFalse(p.range_enabled.isChecked())
        self.assertEqual((p.range_start.text(), p.range_end.text()), ('00:00:10', '00:00:40'))   # no "0:00:00" / ""

    def test_drag_handles_and_typing_stay_in_sync(self):
        w = self.window(); p = w.transcription_page
        p.metadata_event = dict(title='x', duration=100); p.range_enabled.setChecked(True); self.app.processEvents()
        bar = p.range_bar; bar.resize(400, bar.height())
        mouse(bar, 'press', 0); mouse(bar, 'move', 40); mouse(bar, 'release', 40)                # start handle 0 -> 10 s
        self.assertEqual(p.range_start.text(), '00:00:10')
        mouse(bar, 'press', 120); mouse(bar, 'move', 200); mouse(bar, 'release', 200)              # end handle 30 s -> 50 s
        self.assertEqual(p.range_end.text(), '00:00:50')
        mouse(bar, 'press', 40); mouse(bar, 'move', 390); mouse(bar, 'release', 390)              # start can't pass the end
        self.assertEqual(p.range_start.text(), '00:00:49')
        p.range_end.setText('00:01:00'); self.assertAlmostEqual(bar.span()[1], 0.6)               # typing moves the handle


class Item6TextFollowsPlayback(Base):
    def load(self, w, rows=60):
        import uuid
        from app import transcription_project as data
        segments = [dict(id=str(i), start=i * 3.0, end=i * 3.0 + 2.5, text=f'Frase número {i} do teste', speaker_id=None,
                         words=[dict(word='Frase', start=i * 3.0, end=i * 3.0 + .5), dict(word='número', start=i * 3.0 + .5, end=i * 3.0 + 1.0)],
                         candidates=[], ambiguous=False, overlap=False) for i in range(rows)]
        document = dict(metadata=dict(duration=rows * 3.0), speakers={}, segments=segments, diarization=dict(turns=[], exclusive_turns=[]))
        project = data.create(document, dict(kind='url', url='https://www.youtube.com/watch?v=FU-x4_Zs-MQ', title='t'), dict(speakers=False, timecodes=False), uuid.uuid4().hex)
        path = self.root / 'project.json'; data.save(project, path); p = w.transcription_page; p.load_project(path); QTest.qWait(80)
        return p

    def test_spoken_phrase_is_highlighted_and_centred_and_user_scroll_wins(self):
        w = self.window(); w.navigate('transcribe'); p = self.load(w)
        bar = p.preview.verticalScrollBar(); self.assertGreater(bar.maximum(), 0)
        p.review_player.playing = True
        p.playback_position(120.4); QTest.qWait(350)
        cursor = p.preview.textCursor(); span = next(s for s in p.review_spans if s['id'] == '40')
        from PySide6.QtGui import QTextCursor
        c = QTextCursor(p.preview.document()); c.setPosition(span['start'])
        middle = p.preview.viewport().height() / 2
        self.assertLess(abs(p.preview.cursorRect(c).center().y() - middle), p.preview.viewport().height() * 0.25)
        self.assertTrue(any(s.cursor.selectionStart() == span['start'] for s in p.review_highlights))
        # word timing -> the word "Frase" is marked too
        self.assertGreaterEqual(len(p.review_highlights), 2)
        # the user scrolls: following pauses
        p._manual_scroll(); before = bar.value(); p.playback_position(3.2); QTest.qWait(300)
        self.assertEqual(bar.value(), before)
        p._manual_scroll_until = 0; p.playback_position(9.1); QTest.qWait(350)
        self.assertNotEqual(bar.value(), before)
        p.review_player.playing = False


class Item7TimestampsAlwaysKept(Base):
    def test_switch_gone_and_word_engine_only_for_speakers_or_interval(self):
        w = self.window(); p = w.transcription_page
        self.assertFalse(p.include_timecodes.isVisibleTo(p))
        self.assertFalse(p.advanced_requested())
        p.identify_speakers.setChecked(True); self.assertTrue(p.advanced_requested())
        self.assertTrue(p.advanced_settings()['timecodes'])
        p.identify_speakers.setChecked(False); p.range_enabled.setChecked(True); self.assertTrue(p.advanced_requested())


class Item8CompanionSpeakers(Base):
    def test_popup_offers_the_count_and_no_timecodes(self):
        html = (EXT / 'popup.html').read_text(encoding='utf-8')
        self.assertNotIn('id="timecodes"', html); self.assertIn('id="speakers-count"', html)
        for value in ('0', '1', '2', '3', '4'): self.assertIn(f'<option value="{value}"', html)
        js = (EXT / 'popup.js').read_text(encoding='utf-8')
        self.assertIn('speakers_expected', js); self.assertIn("timecodes:false", js)

    def test_protocol_accepts_the_count_only_for_transcriptions(self):
        from companion.protocol import validate
        now = int(time.time())
        base = dict(v=1, id='a' * 32, created=now, command='transcribe', url='https://www.youtube.com/watch?v=x', speakers=True, timecodes=False)
        validate(dict(base, speakers_expected=2)); validate(base)
        for bad in (7, '2', True):
            with self.assertRaises(ValueError): validate(dict(base, speakers_expected=bad))
        with self.assertRaises(ValueError): validate(dict(v=1, id='b' * 32, created=now, command='status', task_id='c' * 32, speakers_expected=1))



import test_companion_queue as _companion_base


class Item8CompanionHost(unittest.TestCase):
    setUpClass = classmethod(_companion_base.CompanionQueue.setUpClass.__func__)
    setUp = _companion_base.CompanionQueue.setUp
    tearDown = _companion_base.CompanionQueue.tearDown

    def send(self, **values):
        from companion.protocol import validate
        import uuid
        page = self.w.transcription_page
        def launch(**kwargs): page.process = object()
        runtime = dict(workspace='.', python='python', ffmpeg_lib='', alignment_model='', diarization_model='')
        with patch('app.advanced_runtime.configuration', return_value=runtime), patch.object(page, 'start', side_effect=launch) as start:
            result = self.bridge.handle(validate(dict(v=1, id=uuid.uuid4().hex, created=int(time.time()), command='transcribe',
                                                      url='https://example.invalid/media.mp4', **values)))
        page.process = None
        return result, start

    def test_count_is_used_only_with_speakers_and_timestamps_are_kept(self):
        result, start = self.send(speakers=True, timecodes=False, speakers_expected=3)
        self.assertTrue(result['ok'], result); options = start.call_args.kwargs['job']['advanced_options']
        self.assertEqual((options['speakers'], options['speakers_expected'], options['timecodes']), (True, 3, True))
        result, start = self.send(speakers=False, timecodes=False)
        self.assertTrue(result['ok'], result); self.assertFalse(start.call_args.kwargs['job'].get('advanced'))


class Item9Title(Base):
    def test_header_only_says_transcrever(self):
        w = self.window(); w.navigate('transcribe'); p = w.transcription_page
        p.metadata_event = dict(title='Legendas virais para Reels', duration=60, platform='YouTube'); p.render_metadata()
        self.assertEqual(p.page_title.text(), 'Transcrever'); self.assertFalse(p.header_meta.isVisible())


class Item10WaveformDrag(Base):
    def player(self):
        import subprocess, shutil
        from app.review_player import ReviewPlayer
        audio = self.root / 'a.wav'
        subprocess.run([shutil.which('ffmpeg'), '-v', 'error', '-f', 'lavfi', '-i', 'sine=duration=20', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(audio)], check=True)
        player = ReviewPlayer(); player.resize(500, 220); player.show(); self.addCleanup(player.deleteLater)
        player.set_context(dict(sample_audio=str(audio), sample_audio_offset=0.0), 0.0, 20.0); player.prepare_selection()
        for _ in range(100):
            QTest.qWait(40)
            if player.waveform.peaks: break
        return player

    def test_mapping_matches_the_slider_and_drag_scrubs_then_seeks(self):
        player = self.player(); wave = player.waveform
        self.assertEqual(wave.ratio_at(wave.INSET), 0.0); self.assertEqual(wave.ratio_at(wave.width() - wave.INSET), 1.0)
        self.assertAlmostEqual(wave.ratio_at(wave.width() / 2), 0.5, places=2)
        seeks = []; wave.seekRequested.connect(seeks.append)
        mouse(wave, 'press', wave.x_of(0.2)); mouse(wave, 'move', wave.x_of(0.5))
        self.assertAlmostEqual(player.timeline.value() / player.timeline.maximum(), 0.5, places=2); self.assertEqual(seeks, [])
        mouse(wave, 'move', wave.x_of(0.7)); mouse(wave, 'release', wave.x_of(0.7))
        self.assertEqual(len(seeks), 1); self.assertAlmostEqual(seeks[0], 0.7, places=2)
        self.assertAlmostEqual(wave.position, 0.7, places=2)
        mouse(wave, 'press', wave.x_of(0.3)); mouse(wave, 'release', wave.x_of(0.3))                # simple click still works
        self.assertAlmostEqual(seeks[-1], 0.3, places=2)


class Item11DownloadHandles(Base):
    def test_handles_on_baixar(self):
        w = self.window(); c = w.partial_controls
        w.catalog = dict(duration=120); c.mode.setCurrentIndex(1); c.start.setText('00:00:00'); c.end.setText('00:00:30')
        bar = c.range_bar; bar.resize(480, bar.height())
        mouse(bar, 'press', 120); mouse(bar, 'move', 240); mouse(bar, 'release', 240)
        self.assertEqual(c.end.text(), '00:01:00'); self.assertIn('00:01:00', c.duration.text())
        self.assertGreaterEqual(bar.height(), 20)                                            # larger grab area


class Item12ClipSpacing(Base):
    def test_status_takes_no_room_when_empty(self):
        w = self.window(); p = w.transcription_page
        self.assertTrue(p.clip_status.isHidden()); p.clip_status.setText('x'); self.assertFalse(p.clip_status.isHidden())


class Item13Queue(Base):
    def test_footer_is_clean_and_details_sit_on_the_right(self):
        w = self.window(); q = w.download_queue
        self.assertTrue(q.toggle_button.isHidden()); self.assertFalse(q.summary.isVisible()); self.assertFalse(q.selection_count.isVisible())
        last = q.secondary.itemAt(q.secondary.count() - 1).widget(); self.assertIs(last, w.operation_details.toggle)

    def test_waiting_tasks_start_by_themselves_and_old_pause_is_ignored(self):
        from app.ui import Window
        w = self.window(); w.store.set('queue_user_paused', '1')
        other = Window(); self.addCleanup(self.close, other)
        self.assertFalse(other.download_queue.user_paused); self.assertEqual(other.store.get('queue_user_paused'), '0')
        q = other.download_queue
        with patch.object(other, 'start_job') as start:
            q.model.add(['https://example.org/v'], q.policy(), hold=True)           # an old held Companion item
            q.refresh(); QTest.qWait(50)
            self.assertTrue(start.called)                                           # started without any button
        q.active_id = None

    def test_clear_removes_completed_and_failed_only(self):
        w = self.window(); q = w.download_queue
        ids = q.model.add(['https://example.org/%d' % i for i in range(4)], q.policy())
        for identity, status in zip(ids, ('completed', 'failed', 'cancelled', 'pending')): q.model.update(identity, status=status)
        q.refresh(); self.assertTrue(q.clear_button.isEnabled())
        file = self.root / 'kept.mp4'; file.write_text('x'); q.model.update(ids[0], path=str(file))
        q.clear_finished()
        self.assertEqual([i['status'] for i in q.model.items], ['cancelled', 'pending']); self.assertTrue(file.exists())


class CompanionAnimations(unittest.TestCase):
    css = (EXT / 'popup.css').read_text(encoding='utf-8'); js = (EXT / 'popup.js').read_text(encoding='utf-8')

    def test_three_states_and_reduced_motion(self):
        for needle in ('#task[data-anim="fill"]', '#task[data-anim="orbit"]', '#task.sweep', 'prefers-reduced-motion', 'var(--fill'):
            self.assertIn(needle, self.css)
        self.assertIn("state==='downloading'&&known", self.js)                     # fill only with a real percentage
        self.assertIn("state==='processing'", self.js)
        self.assertRegex(self.js, r"state==='completed'&&before&&!\['completed','failed','cancelled','interrupted'\]")

    @unittest.skipUnless(__import__('shutil').which('node'), 'needs node')
    def test_states_in_a_real_browser(self):
        import shutil, subprocess
        script = Path(__file__).with_name('companion_anim_check.js')
        if not script.exists(): self.skipTest('browser check script not available')
        result = subprocess.run(['node', str(script), str(EXT.resolve())], capture_output=True, text=True, timeout=120)
        if 'Cannot find module' in result.stderr: self.skipTest('playwright not available')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
