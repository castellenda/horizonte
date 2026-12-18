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
        self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name, HORIZON_REDUCE_MOTION='0', HORIZON_TRANSCRIBE_CLASSIC='1'); self.env.start()   # classic Transcrever screen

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
        w = self.window(); w.navigate('classic'); q, identity = self.run_to(w, 'downloading')
        q.observe(dict(event='progress', percent=42.0, downloaded=42, total=100))
        self.assertEqual(q.activity.kind, 'progress'); self.assertAlmostEqual(q.activity.fraction, 0.42)
        q.observe(dict(event='progress', percent=None, downloaded=1, total=0))
        self.assertEqual((q.activity.kind, q.activity.fraction), ('processing', None))  # unknown total: the gliding light, no invented fill
        q.observe(dict(event='progress', status='finished', percent=100.0, downloaded=100, total=100))
        from app.status_palette import COLORS
        # v1.0.3 (10/11): after the transfer, merge/convert/verification run hidden under the full
        # green card - no orange, no "Processando…"/"Finalizando arquivo…"; then the single green pass
        for phase, msg in (('processing', 'Combinando vídeo e áudio…'), ('finishing', 'Verificando arquivo…')):
            q.observe(dict(event='stage', phase=phase, message=msg))
            self.assertEqual(q.active_badge.text(), 'Baixando'); self.assertIn(COLORS['downloading'], q.active_badge.styleSheet())
            self.assertNotIn(COLORS['processing'], q.active_badge.styleSheet())
            self.assertEqual((q.activity.kind, q.activity.fraction), ('progress', 1.0)); self.assertFalse(q.activity.running())
            self.assertEqual((q.active_bar.maximum(), q.active_bar.value()), (100, 100)); self.assertEqual(q.active_metrics.text().split(' · ')[0], '100%')
            from app.companion_tasks import task_snapshot
            snap = task_snapshot(w, q.model.get(identity)); self.assertEqual((snap['state'], snap['percent']), ('downloading', 100.0))
        self.assertNotIn(identity, getattr(q, 'glows', {}))                          # no green pass before the real end
        q.completion = dict(path=str(self.root / 'v.mp4'), verification=dict(bytes=1, decoded_without_errors=True))
        with patch.object(q, 'schedule'): q.worker_finished(0, False)
        self.assertIsNone(q.activity.kind); self.assertFalse(q.activity.running())
        self.assertIn(identity, q.glows)                                             # the single green pass

    def test_first_stream_finishing_does_not_fill_the_card(self):
        w = self.window(); w.navigate('classic'); q, identity = self.run_to(w, 'downloading')
        q.observe(dict(event='progress', status='finished', percent=55.0, downloaded=55, total=100))   # video part done
        q.observe(dict(event='progress', status='downloading', percent=70.0, downloaded=70, total=100))  # audio part
        self.assertAlmostEqual(q.activity.fraction, 0.70); self.assertEqual(q.active_bar.value(), 70)

    def test_completion_without_post_processing_passes_once_after_the_real_end(self):
        w = self.window(); w.navigate('classic'); q, identity = self.run_to(w, 'downloading')
        q.observe(dict(event='progress', percent=100.0, downloaded=100, total=100))
        self.assertNotIn(identity, getattr(q, 'glows', {}))                          # 100 % transferred is not "done" yet
        q.completion = dict(path=str(self.root / 'v.mp4'), verification=dict(bytes=1, decoded_without_errors=True))
        with patch.object(q, 'schedule'): q.worker_finished(0, False)
        self.assertFalse(q.activity.running()); self.assertIn(identity, q.glows)

    def test_cancel_stops_without_success_pass(self):
        w = self.window(); w.navigate('classic'); q, identity = self.run_to(w, 'downloading')
        q.observe(dict(event='stage', message='Combinando vídeo e áudio…'))
        with patch.object(q, 'schedule'): q.worker_finished(1, True)
        self.assertFalse(q.activity.running()); self.assertNotIn(identity, getattr(q, 'glows', {}))

    def test_processing_is_a_green_light_on_the_bottom_line_only(self):
        from PySide6.QtCore import QRect
        from PySide6.QtWidgets import QWidget
        from app.completion_glow import ActivityOverlay
        host = QWidget(); host.resize(300, 80); host.show(); self.addCleanup(host.deleteLater)
        overlay = ActivityOverlay(host, lambda: host.rect(), radius=9); overlay.set_state('processing'); self.app.processEvents()
        host.resize(520, 120); QTest.qWait(120)                                      # e.g. the panel growing on first analysis
        self.assertEqual(overlay.geometry(), host.rect())
        overlay.orbit.stop(); overlay._turn(0.5); image = overlay.grab().toImage()
        bottom = [image.pixelColor(x, image.height() - 2) for x in range(0, image.width())]
        lit = [c for c in bottom if c.alpha() > 120]
        self.assertTrue(lit)
        self.assertTrue(all(c.green() > c.red() and c.green() > c.blue() for c in lit))          # v1.0.3: green
        for y in range(0, image.height() - 8):                                                     # top and sides stay dark
            for x in (0, 2, image.width() // 2, image.width() - 3):
                self.assertLess(image.pixelColor(x, y).alpha(), 20, (x, y))
        overlay.clear(); self.assertFalse(overlay.running())

    def test_strip_wraps_around_without_fading(self):
        """03/11: the light leaves on the right and comes straight back on the left (no fade/bounce)."""
        from PySide6.QtWidgets import QWidget
        from app.completion_glow import ActivityOverlay
        host = QWidget(); host.resize(600, 70); host.show(); self.addCleanup(host.deleteLater)
        overlay = ActivityOverlay(host, lambda: host.rect(), radius=9); overlay.set_state('processing'); self.app.processEvents(); overlay.orbit.stop()
        def lit(phase):
            overlay._turn(phase); image = overlay.grab().toImage()
            return [x for x in range(image.width()) if image.pixelColor(x, image.height() - 2).alpha() > 150]
        # v1.0.3 (Opcao A): the light enters from the left, glides at constant speed and leaves on the right
        start, middle, end = lit(0.15), lit(0.5), lit(0.85)
        self.assertTrue(start and middle and end); self.assertLess(max(start), 150); self.assertGreater(min(end), 450)
        self.assertLess(abs((min(middle) + max(middle)) / 2 - 300), 40)
        css = (EXT / 'popup.css').read_text(encoding='utf-8')
        self.assertIn('@keyframes glide', css); self.assertIn('animation:glide 1.4s linear infinite', css)
        overlay.clear()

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
        from app.review_player import Waveform
        old = Waveform.CENTRED; Waveform.CENTRED = False; self.addCleanup(setattr, Waveform, 'CENTRED', old)   # c034: the classic (non-centred) wave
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

    def test_centred_wave_drag_pulls_and_click_jumps(self):
        """c034: the playhead stays in the middle; dragging left goes forward, a click jumps to the clicked bar."""
        player = self.player(); wave = player.waveform; self.assertTrue(wave.CENTRED)
        seeks = []; wave.seekRequested.connect(seeks.append)
        per = wave.ratio_per_px(); mid = wave.width() / 2
        mouse(wave, 'press', mid); mouse(wave, 'move', mid - 100); mouse(wave, 'release', mid - 100)
        self.assertAlmostEqual(seeks[-1], 100 * per, places=3)
        start = seeks[-1]; mouse(wave, 'press', mid + 40); mouse(wave, 'release', mid + 40)
        self.assertAlmostEqual(seeks[-1], start + 40 * per, places=3)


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
        for needle in ('#task[data-anim="strip"]', '#task[data-state="failed"]:after', '#task.sweep', 'prefers-reduced-motion', 'var(--fill'):
            self.assertIn(needle, self.css)
        self.assertNotIn('data-anim="orbit"', self.css)
        self.assertIn("if(working&&known){mode='fill';", self.js)                     # fill only with a real percentage
        self.assertIn("else if(working){mode='strip';", self.js)                      # downloads and transcriptions
        self.assertRegex(self.js, r"state==='completed'&&before&&!\['completed','failed','cancelled','interrupted'\]")

    @unittest.skipUnless(__import__('shutil').which('node'), 'needs node')
    def test_states_in_a_real_browser(self):
        import shutil, subprocess
        script = Path(__file__).with_name('companion_anim_check.js')
        if not script.exists(): self.skipTest('browser check script not available')
        result = subprocess.run(['node', str(script), str(EXT.resolve())], capture_output=True, text=True, timeout=120)
        if 'Cannot find module' in result.stderr: self.skipTest('playwright not available')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


def reference_project(speakers=False, words=False, labels=None):
    """Shape of the real projects: contiguous ASR segments (end == next start), ~3 s each."""
    import uuid
    from app import transcription_project as data
    rows = []; start = 0.0
    texts = ['Hoje eu vou mostrar o carro novo.', 'Ele chegou ontem, finalmente.', 'Olha só o interior dele!', 'E o motor, pessoal?',
             'Bom demais.', 'Agora vamos dar uma volta.']
    for i, text in enumerate(texts):
        end = start + 3.0
        tokens = text.split(); step = 3.0 / len(tokens)
        row = dict(id=str(i), start=start, end=end, text=text, speaker_id=(labels[i] if labels else None), candidates=[],
                   ambiguous=False, overlap=False, words=[])
        if words:
            row['words'] = [dict(word=w, start=round(start + k * step, 3), end=round(start + (k + 1) * step - .05, 3),
                                 alignment_status='aligned', alignment_score=.9) for k, w in enumerate(tokens)]
        rows.append(row); start = end
    document = dict(metadata=dict(duration=start), speakers={k: dict(label=k) for k in sorted(set(filter(None, labels or [])))}, segments=rows, diarization=dict(turns=[], exclusive_turns=[]))
    return data.create(document, dict(kind='url', url='https://www.youtube.com/watch?v=FU-x4_Zs-MQ', title='t'),
                       dict(speakers=speakers, timecodes=True), uuid.uuid4().hex)


class C3Segmentation(unittest.TestCase):
    """03/11: simple transcripts (no diarization) showed 30-45 s blocks."""
    def test_without_diarization_every_segment_keeps_its_block(self):
        from app import transcription_project as data
        p = reference_project()
        groups = data.groups(p); self.assertEqual(len(groups), 6)
        self.assertEqual([(g['start'], g['end']) for g in groups], [(s['start'], s['end']) for s in p['document']['segments']])
        for timecodes in (True, False):                                  # showing/hiding times never regroups
            text, spans, headers, _ = data.render_review(p, False, timecodes)
            self.assertEqual(len(spans), 6); self.assertEqual(len([h for h in headers if h['kind'] == 'timecode']), 6 if timecodes else 0)

    def test_reliable_speakers_still_form_paragraphs_and_different_people_never_merge(self):
        from app import transcription_project as data
        p = reference_project(speakers=True, labels=['SPEAKER_00', 'SPEAKER_00', 'SPEAKER_01', 'SPEAKER_01', 'SPEAKER_00', None])
        self.assertEqual([g['ids'] for g in data.groups(p)], [['0', '1'], ['2', '3'], ['4'], ['5']])

    def test_exports_keep_every_segment(self):
        import tempfile
        from app import transcription_project as data
        p = reference_project(); folder = Path(tempfile.mkdtemp())
        data.export(p, folder / 'a.srt', 'srt', False, True); data.export(p, folder / 'a.txt', 'txt', False, True)
        self.assertEqual((folder / 'a.srt').read_text().count(' --> '), 6); self.assertEqual((folder / 'a.txt').read_text().count(' → '), 6)
        self.assertIn('00:00:03,000 --> 00:00:06,000', (folder / 'a.srt').read_text())


class C4Selection(unittest.TestCase):
    def pick(self, p, a, b):
        from app import transcription_project as data, review_selection as rs
        _, spans, *_ = data.render_review(p, False, True)
        text = data.render_review(p, False, True)[0]
        start = text.index(a); end = text.index(b) + len(b)
        return rs.selection(p, spans, start, end)

    def test_without_word_timing(self):
        p = reference_project()
        whole = self.pick(p, 'Ele chegou', 'finalmente.')             # one complete phrase -> exact segment limits
        self.assertFalse(whole['precise']); self.assertFalse(whole['approximate']); self.assertEqual((whole['start'], whole['end']), (3.0, 6.0))
        word = self.pick(p, 'chegou', 'chegou')                       # one word -> the phrase's limits, flagged approximate
        self.assertTrue(word['approximate']); self.assertEqual((word['start'], word['end']), (3.0, 6.0))
        several = self.pick(p, 'Ele chegou', 'motor, pessoal?')        # several phrases
        self.assertEqual((several['start'], several['end']), (3.0, 12.0)); self.assertFalse(several['approximate'])
        across = self.pick(p, 'finalmente', 'Olha')                  # crossing two segments, partially
        self.assertTrue(across['approximate']); self.assertEqual((across['start'], across['end']), (3.0, 9.0))

    def test_with_word_timing(self):
        p = reference_project(words=True)
        word = self.pick(p, 'chegou', 'chegou'); self.assertTrue(word['precise'])
        self.assertGreater(word['start'], 3.0); self.assertLess(word['end'], 6.0)
        phrase = self.pick(p, 'Ele chegou', 'finalmente.'); self.assertTrue(phrase['precise'])   # final '.' is not a missing word
        p['document']['segments'][1]['words'][1]['alignment_score'] = 0.0                       # unreliable word in the middle
        self.assertTrue(self.pick(p, 'Ele chegou', 'finalmente.')['precise'])
        p['document']['segments'][1]['words'][0]['start'] = None                               # unreliable first word
        edge = self.pick(p, 'Ele chegou', 'finalmente.'); self.assertFalse(edge['precise']); self.assertEqual((edge['start'], edge['end']), (3.0, 6.0))

    def test_review_plays_approximate_selection_and_warns(self):
        from app.ui import Window
        from app import transcription_project as data
        import uuid
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        with patch.dict(os.environ, DOWNLOADER_DATA=d.name):
            app = QApplication.instance() or QApplication([])
            w = Window(); w.download_queue.user_paused = True; self.addCleanup(lambda: (setattr(w, '_closing', True), w.close()))
            p = w.transcription_page; path = Path(d.name) / 'project.json'; data.save(reference_project(), path); p.load_project(path); QTest.qWait(50)
            text = p.preview.toPlainText(); s = text.index('chegou')
            from PySide6.QtGui import QTextCursor
            c = QTextCursor(p.preview.document()); c.setPosition(s); c.setPosition(s + 6, QTextCursor.MoveMode.KeepAnchor); p.preview.setTextCursor(c); p.review_cursor()
            self.assertTrue(p.review_player.selection_playable); self.assertIn('Aproximado', p.selection_info.text())
            self.assertEqual((p.review_player.context['start'], p.review_player.context['end']), (3.0, 6.0))
            self.assertIn('Aproximado', p.clip_note.text())                                        # a cut from here is flagged too


class RepeatDownload(Base):
    """03/11: adding the same video again downloaded nothing - yt-dlp found "Title [id].mp4" in the
    destination and reported that old file (a 240p request ended as the earlier 1080p file)."""
    @unittest.skipUnless(__import__('shutil').which('ffmpeg'), 'needs ffmpeg')
    def test_each_add_downloads_a_new_file_and_never_touches_the_old_one(self):
        import functools, hashlib, http.server, shutil, subprocess, threading
        media = self.root / 'media'; media.mkdir(); dest = self.root / 'dest'; dest.mkdir()
        subprocess.run([shutil.which('ffmpeg'), '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=320x240:rate=25:duration=2', '-f', 'lavfi',
                        '-i', 'sine=duration=2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', str(media / 'clip.mp4')], check=True)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(media)))
        server.RequestHandlerClass.log_message = lambda *a: None
        threading.Thread(target=server.serve_forever, daemon=True).start(); self.addCleanup(server.shutdown)
        w = self.window(); w.destination.setText(str(dest)); q = w.download_queue; q.user_paused = False; q.auto_run = True
        for n in range(3):
            w.url.setText(f'http://127.0.0.1:{server.server_address[1]}/clip.mp4'); q.add_current(); q.schedule()
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline and not (len(q.model.items) == n + 1 and q.model.items[-1]['status'] in ('completed', 'failed')):
                self.app.processEvents(); time.sleep(.02)
            self.assertEqual(q.model.items[-1]['status'], 'completed', q.model.items[-1].get('error'))
            if n == 0:
                first = Path(q.model.items[0]['path']); digest = hashlib.sha256(first.read_bytes()).hexdigest(); stamp = first.stat().st_mtime_ns
        self.assertEqual(sorted(p.name for p in dest.iterdir()), ['clip [clip] (2).mp4', 'clip [clip] (3).mp4', 'clip [clip].mp4'])
        self.assertEqual(len({i['path'] for i in q.model.items}), 3)
        self.assertEqual((hashlib.sha256(first.read_bytes()).hexdigest(), first.stat().st_mtime_ns), (digest, stamp))


class DownloadColors(Base):
    """03/11: downloading is green; yellow/orange stays for analysing (and a transcription processing)."""
    def test_queue_and_companion_palettes(self):
        import app.theme as theme
        from app.status_palette import COLORS
        self.assertEqual(COLORS['downloading'], COLORS['completed']); self.assertEqual(COLORS['analyzing'], theme.T('text_sec'))   # v1.0.3: neutral label (v1.0.6 palette)
        w = self.window(); w.navigate('classic'); q = w.download_queue
        identity = q.model.add(['https://example.org/v'], q.policy())[0]
        q.active_id = identity; q.phase = 'starting'; q.model.update(identity, status='running'); q.refresh()
        q.observe(dict(event='progress', percent=10.0, downloaded=10, total=100))
        self.assertIn(COLORS['downloading'], q.active_bar.styleSheet()); self.assertIn(COLORS['downloading'], q.active_badge.styleSheet())
        css = (EXT / 'popup.css').read_text(encoding='utf-8')
        self.assertIn('#task[data-state="finishing"] {--task-color:#3DDC97;}', css)
        self.assertIn('#task[data-state="processing"] {--task-color:#A9AAB1;}', css)          # v1.0.3: neutral label, green light

    def test_a_cut_is_processing_in_orange_without_an_invented_fill(self):
        """The Froid clip: FFmpeg cut for 69 s before any transfer event and the card said "Finalizando"."""
        from app.status_palette import COLORS
        w = self.window(); w.navigate('classic'); q = w.download_queue
        identity = q.model.add(['https://example.org/v'], q.policy())[0]
        q.active_id = identity; q.phase = 'starting'; q.model.update(identity, status='running'); q.refresh()
        q.observe(dict(event='stage', phase='processing', message='Cortando o trecho…'))
        self.assertEqual(q.active_badge.text(), 'Processando…'); self.assertIn(COLORS['processing'], q.active_badge.styleSheet())
        self.assertEqual(q.activity.kind, 'processing'); self.assertTrue(q.activity.running())     # the strip while cutting
        self.assertEqual(q.active_bar.value(), 0)                                                  # nothing transferred yet
        from app.companion_tasks import task_snapshot
        snap = task_snapshot(w, q.model.get(identity)); self.assertEqual(snap['state'], 'processing'); self.assertNotIn('filled', snap)
        # v1.0.3: once the cut's transfer report arrives it behaves like a normal download (hidden tail)
        q.observe(dict(event='progress', status='finished', percent=None, downloaded=5, total=0))
        q.observe(dict(event='stage', phase='finishing', message='Verificando arquivo…'))
        self.assertEqual(q.active_badge.text(), 'Baixando'); self.assertEqual((q.activity.kind, q.activity.fraction), ('progress', 1.0))
        snap = task_snapshot(w, q.model.get(identity)); self.assertEqual((snap['state'], snap['percent']), ('downloading', 100.0))

    def test_worker_marks_the_cut_and_ignores_bookkeeping_steps(self):
        src = Path('app/worker.py').read_text(encoding='utf-8')
        self.assertIn("if name in BOOKKEEPING:return", src); self.assertIn("if name == 'ClipGuard':", src)
        from yt_dlp.postprocessor import PostProcessor
        class ClipGuardPP(PostProcessor): pass
        self.assertEqual(ClipGuardPP.pp_key(), 'ClipGuard')                          # the name the hook really receives
        self.assertIn("emit('stage', phase='processing', message='Cortando o trecho…'", src)
        self.assertIn("emit('stage', phase='finishing', message='Verificando arquivo…'", src)


class PackagedEntryPoints(unittest.TestCase):
    """v1.0.1: every worker the app starts must be accepted by the packaged entry points too."""
    def test_cut_worker_is_dispatched_in_production(self):
        main = Path('main.py').read_text(encoding='utf-8'); production = Path('entry/production.py').read_text(encoding='utf-8')
        boot = Path('tools/macos/bootstrap.py').read_text(encoding='utf-8')
        started = set(re.findall(r"'(--[a-z-]+-worker|--worker)'", Path('app/transcript_clip_ui.py').read_text(encoding='utf-8')
                                 + Path('app/transcription_view.py').read_text(encoding='utf-8') + Path('app/ui.py').read_text(encoding='utf-8')))
        self.assertEqual(started, {'--worker', '--transcribe-worker', '--cut-worker'})
        for flag in started:
            self.assertIn(flag, main); self.assertIn(flag, production); self.assertIn("'" + flag + "'", boot)


class VerticalVideos(unittest.TestCase):
    """v1.0.2 (05/11): Shorts are vertical; "360p" picked 144x256 and "1080p" picked 608x1080."""
    def short(self):
        from app.catalog import summarize
        fmt = lambda i, w, h, tbr: dict(format_id=str(i), url='u', ext='mp4', width=w, height=h, vcodec='avc1.4d401f', acodec='none', tbr=tbr)
        formats = [fmt(1, 144, 256, 100), fmt(2, 360, 640, 300), fmt(3, 608, 1080, 600), fmt(4, 720, 1280, 900), fmt(5, 1080, 1920, 2000),
                   dict(format_id='a', url='u', ext='m4a', vcodec='none', acodec='mp4a.40.2', abr=128)]
        return summarize(dict(id='GR9lNJISviw', title='s', duration=18, formats=formats, extractor_key='Youtube'))

    def test_resolutions_of_a_short_use_the_short_side(self):
        from app.catalog import available_resolutions, automatic_selection
        from app.playlists import select_playlist_format
        c = self.short()
        self.assertEqual(available_resolutions(c, 'mp4'), [1080, 720, 608, 360, 144])       # 608x1080 is 608p, not "1080p"
        chosen, plan = automatic_selection(c, 'video', 'mp4', 1080)
        self.assertEqual((chosen['width'], chosen['frame_height']), (1080, 1920)); self.assertEqual(plan['format'], '5+a')
        chosen, _ = select_playlist_format(c, 'video', 'mp4', 360)                          # the Companion/queue "up to 360p"
        self.assertEqual((chosen['width'], chosen['frame_height']), (360, 640))

    def test_landscape_is_unchanged(self):
        from app.catalog import summarize, available_resolutions
        c = summarize(dict(id='x', title='t', duration=5, formats=[dict(format_id='1', url='u', ext='mp4', width=1920, height=1080, vcodec='avc1', acodec='mp4a.40.2'),
                                                                     dict(format_id='2', url='u', ext='mp4', width=None, height=720, vcodec='avc1', acodec='mp4a.40.2')]))
        self.assertEqual(available_resolutions(c, 'mp4'), [1080, 720])

    @unittest.skipUnless(__import__('shutil').which('ffmpeg'), 'needs ffmpeg')
    def test_vertical_file_is_verified_and_cut_as_its_p(self):
        import shutil, subprocess
        from app.verification import verify
        from app import transcript_clip
        d = Path(tempfile.mkdtemp()); src = d / 'short.mp4'
        subprocess.run([shutil.which('ffmpeg'), '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=360x640:rate=25:duration=3', '-f', 'lavfi', '-i', 'sine=duration=3',
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', str(src)], check=True)
        ff, fp = shutil.which('ffmpeg'), shutil.which('ffprobe')
        result = verify(src, ff, fp, True, True)
        self.assertEqual((result['height'], result['frame']), (360, '360x640'))
        events = []
        with patch('app.paths.media_tools', return_value=(ff, fp)):
            out = transcript_clip.cut(dict(id='a' * 32, source=str(src), start=0.5, end=2.0, destination=str(d / 'out')), emit=lambda name, **v: events.append((name, v)))
        self.assertTrue(Path(out).is_file())
        self.assertEqual(dict(events)['cut_complete']['height'], 360)                      # was "resolution differs" before

    def test_released_app_has_no_test_badge(self):
        src = Path('app/interface.py').read_text(encoding='utf-8')
        self.assertIn("('' if _version.RELEASE else ' · '+tr('TESTE'))", src)


class MacIcon(unittest.TestCase):
    """v1.0.3: the macOS icon was a 256 px PNG upscaled and drawn edge to edge (bigger than other apps)."""
    def test_icon_is_1024_on_apples_grid(self):
        from PIL import Image
        im = Image.open('assets/horizonte-macos.png'); self.assertEqual(im.size, (1024, 1024))
        alpha = im.getchannel('A')
        for corner in ((0, 0), (1023, 0), (0, 1023), (1023, 1023), (512, 40), (40, 512)): self.assertEqual(alpha.getpixel(corner), 0)  # transparent margin
        self.assertGreater(im.getpixel((512, 120))[3], 250); self.assertLess(max(im.getpixel((512, 120))[:3]), 60)  # graphite body starts at 100 px (824 grid)
        self.assertEqual(im.getpixel((512, 90))[3] < 128, True)
        self.assertIn("SOURCE/'assets/horizonte-macos.png'", Path('tools/macos/build_bundle.py').read_text(encoding='utf-8'))

    def test_dock_icon_on_macos_uses_it(self):
        import sys
        from app import paths
        with patch.object(sys, 'platform', 'darwin'): self.assertEqual(paths.app_icon().name, 'horizonte-macos.png')
        with patch.object(sys, 'platform', 'win32'): self.assertEqual(paths.app_icon().name, 'horizonte.ico')


class Release103(unittest.TestCase):
    """v1.0.3 (10/11): new approved logo; audio choices keep the video layout; Shorts/Reels cut."""
    LOGO_SHA = '92bb533d5d54cdc30a74a091794f9bd67f26d4e7e07d279065dffd6e194d78d4'

    def test_logo_files_are_the_approved_svg(self):
        import hashlib
        for f in ('assets/horizonte-logo.svg', 'companion/extension/logo.svg'):
            self.assertEqual(hashlib.sha256(Path(f).read_bytes()).hexdigest(), self.LOGO_SHA, f)
        from PIL import Image
        for s in (16, 32, 48, 128):
            self.assertEqual(Image.open(f'companion/extension/icon{s}.png').size, (s, s))
        self.assertEqual(Image.open('assets/horizonte.png').size, (256, 256))
        self.assertEqual({s for s in Image.open('assets/horizonte.ico').info['sizes']} >= {(16, 16), (32, 32), (48, 48), (256, 256)}, True)

    def test_brand_mark_is_drawn_from_the_svg(self):
        from PySide6.QtGui import QImage, QPainter
        from PySide6.QtCore import QRectF, Qt
        from app import visuals
        self.assertIsNotNone(visuals._logo_renderer())
        img = QImage(104, 104, QImage.Format.Format_ARGB32); img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img); visuals.paint_logo(p, QRectF(0, 0, 104, 104)); p.end()
        top, bottom = img.pixelColor(52, 22), img.pixelColor(30, 86)                 # light tip of the top shape, darker base of the left one
        self.assertGreater(top.alpha(), 200); self.assertGreater(bottom.alpha(), 200)
        self.assertGreater(top.lightness(), bottom.lightness())                      # the gradient survives (not flat polygons)

    def test_audio_choices_stay_beside_the_thumbnail(self):
        src = Path('app/ui.py').read_text(encoding='utf-8')
        self.assertIn("if required>side_space and not short and self.kind.currentData()=='audio':", src)
        self.assertIn("tr('Original (sem recodificar)') if self.container.currentData()=='original'", src)

    def test_reels_are_vertical_like_shorts(self):
        from app.catalog import summarize, available_resolutions, automatic_selection
        fmt = lambda i, w, h: dict(format_id=str(i), url='u', ext='mp4', width=w, height=h, vcodec='avc1', acodec='mp4a.40.2', tbr=w)
        c = summarize(dict(id='C0reel', title='r', duration=30, extractor_key='Instagram', formats=[fmt(1, 360, 640), fmt(2, 720, 1280), fmt(3, 1080, 1920)]))
        self.assertEqual(available_resolutions(c, 'mp4'), [1080, 720, 360])
        chosen, _ = automatic_selection(c, 'video', 'mp4', 720)
        self.assertEqual((chosen['width'], chosen['frame_height']), (720, 1280))


if __name__ == '__main__':
    unittest.main()
