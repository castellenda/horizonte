"""r6: performance stage (fast verification, lighter UI, temporary-data cleanup),
sampler robustness and the Companion redesign."""
import json, os, re, shutil, subprocess, sys, tempfile, time, types, unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QPushButton, QCheckBox
from app import perf_log, playlist_queue, storage_cleanup, verification
from app.version import MACOS_VERSION

FFMPEG, FFPROBE = shutil.which('ffmpeg'), shutil.which('ffprobe')
EXT = Path('companion/extension')


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name); self.env.start()

    def tearDown(self):
        self.env.stop(); self.temp.cleanup()


class Version(unittest.TestCase):
    def test_version_is_r6(self):
        self.assertEqual(MACOS_VERSION, '1.0.6')
        manifest = json.loads((EXT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['version'], '1.0.6')


@unittest.skipUnless(FFMPEG and FFPROBE, 'needs ffmpeg/ffprobe')
class FastVerification(Base):
    def media(self, seconds=16):
        out = self.root / 'clip.mp4'
        subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc=size=320x240:rate=25:duration={seconds}',
                        '-f', 'lavfi', '-i', f'sine=duration={seconds}', '-c:v', 'libx264', '-g', '25', '-c:a', 'aac',
                        '-shortest', str(out)], check=True)
        return out

    def test_healthy_file_passes_and_records_mode(self):
        result = verification.verify(self.media(), FFMPEG, FFPROBE, True, True, mode='fast')
        self.assertEqual(result['verification_mode'], 'fast'); self.assertTrue(result['decoded_without_errors'])
        self.assertEqual(verification.verify(self.media(), FFMPEG, FFPROBE, True, True)['verification_mode'], 'full')

    def test_corrupt_packets_are_rejected_even_when_ffmpeg_exits_zero(self):
        path = self.media(); data = bytearray(path.read_bytes())
        middle = len(data) // 2
        data[middle:middle + 4096] = os.urandom(4096)
        path.write_bytes(bytes(data))
        with self.assertRaises(RuntimeError):
            verification.verify(path, FFMPEG, FFPROBE, True, True, mode='fast')

    def test_truncated_file_is_rejected(self):
        path = self.media(); data = path.read_bytes()
        path.write_bytes(data[: int(len(data) * 0.6)])
        with self.assertRaises(RuntimeError):
            verification.verify(path, FFMPEG, FFPROBE, True, True, mode='fast')

    def test_fast_decodes_only_three_short_windows(self):
        calls = []
        real = verification.run_tool
        def spy(args, timeout):
            calls.append(args); return real(args, timeout)
        with patch.object(verification, 'run_tool', spy):
            verification.verify(self.media(), FFMPEG, FFPROBE, True, True, mode='fast')
        windows = [a for a in calls if '-ss' in a]
        self.assertEqual(len(windows), 3)
        self.assertTrue(all(a[a.index('-t') + 1] == str(verification.WINDOW_SECONDS) for a in windows))

    def test_worker_defaults_to_fast_and_honors_full(self):
        src = Path('app/worker.py').read_text(encoding='utf-8')
        self.assertIn("verify_mode", src)
        ui = Path('app/ui.py').read_text(encoding='utf-8')
        self.assertIn("'full_verification'", ui)


class Cleanup(Base):
    def tree(self):
        data = self.root
        old = time.time() - 30 * 86400
        def make(rel, content=b'x' * 100, age=old):
            p = data / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(content); os.utime(p, (age, age))
            for parent in p.parents:
                if parent == data: break
                os.utime(parent, (age, age))
            return p
        make('download-temporary/abc/part.mp4')
        make('download-temporary/partial/keep-me/part.mp4')
        make('download-temporary/partial/locked/part.mp4')
        make('partial-downloads/locked.lock', b'')
        make('download-temporary/fresh/part.mp4', age=time.time())
        (data / 'playlist-queues').mkdir()
        done = data / 'playlist-queues/done.json'; done.write_text(json.dumps({'status': 'complete'})); os.utime(done, (old, old))
        live = data / 'playlist-queues/live.json'; live.write_text(json.dumps({'status': 'cancelled'})); os.utime(live, (old, old))
        make('jobs/old.json')
        make('review-player/preview.wav')
        make('transcription/project/audio.wav')
        make('history.json')
        return data

    def names(self, items):
        return sorted(str(Path(p).relative_to(self.root)) for p, _, _ in items)

    def test_auto_targets_only_old_eligible_items(self):
        data = self.tree()
        found = self.names(storage_cleanup.candidates(data, auto=True, keep_partial={'keep-me'}))
        self.assertIn('download-temporary/abc', found)
        self.assertIn('playlist-queues/done.json', found)
        self.assertIn('jobs/old.json', found)
        self.assertIn('review-player/preview.wav', found)
        for protected in ('download-temporary/fresh', 'download-temporary/partial/keep-me', 'download-temporary/partial/locked',
                          'playlist-queues/live.json', 'transcription/project/audio.wav', 'history.json'):
            self.assertNotIn(protected, found)

    def test_busy_never_touches_downloads_or_jobs(self):
        data = self.tree()
        found = self.names(storage_cleanup.candidates(data, auto=False, busy=True))
        self.assertFalse([f for f in found if f.startswith(('download-temporary', 'jobs'))])

    def test_remove_frees_and_refuses_outside_paths(self):
        data = self.tree(); outside = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, outside, True)
        (outside / 'file').write_text('x')
        items = storage_cleanup.candidates(data, auto=False)
        freed, errors = storage_cleanup.remove(items + [(outside / 'file', 1, 'x')], data)
        self.assertGreater(freed, 0); self.assertEqual(errors, [str(outside / 'file')])
        self.assertTrue((outside / 'file').exists())
        self.assertTrue((data / 'transcription/project/audio.wav').exists()); self.assertTrue((data / 'history.json').exists())
        self.assertFalse((data / 'download-temporary/abc').exists())

    def test_thumbnail_cache_trimmed_only_over_limit(self):
        data = self.root; (data / 'thumbnails').mkdir()
        for i in range(5):
            p = data / 'thumbnails' / f'{i}.png'; p.write_bytes(b'x' * 1000); os.utime(p, (i + 1, i + 1))
        with patch.object(storage_cleanup, 'THUMBNAIL_LIMIT', 10_000):
            self.assertEqual(storage_cleanup.candidates(data, auto=False), [])
        with patch.object(storage_cleanup, 'THUMBNAIL_LIMIT', 4000), patch.object(storage_cleanup, 'THUMBNAIL_TARGET', 3000):
            self.assertEqual(self.names(storage_cleanup.candidates(data, auto=False)), ['thumbnails/0.png', 'thumbnails/1.png'])

    def test_symlink_is_never_followed(self):
        data = self.root; outside = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, outside, True)
        (outside / 'precious').write_text('keep'); (data / 'download-temporary').mkdir()
        (data / 'download-temporary' / 'link').symlink_to(outside, target_is_directory=True)
        storage_cleanup.remove(storage_cleanup.candidates(data, auto=False), data)
        self.assertTrue((outside / 'precious').exists())

    def test_settings_show_and_clean(self):
        from app.ui import Window
        self.tree()
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        w.navigate('settings'); self.app.processEvents()
        w.clean_storage(); self.app.processEvents()
        self.assertFalse((self.root / 'download-temporary/abc').exists())
        self.assertTrue((self.root / 'transcription/project/audio.wav').exists())


class PlaylistFingerprint(Base):
    def test_unchanged_skips_hashing_when_size_and_time_match(self):
        f = self.root / 'a.mp4'; f.write_bytes(b'x' * 1000)
        expected = playlist_queue.fingerprint(f)
        with patch.object(playlist_queue, 'fingerprint', side_effect=AssertionError('hashed')):
            self.assertTrue(playlist_queue.unchanged(f, expected))
        f.write_bytes(b'y' * 1000); os.utime(f, ns=(expected['mtime_ns'] + 10**9,) * 2)
        self.assertFalse(playlist_queue.unchanged(f, expected))

    def test_old_manifests_without_mtime_still_validate(self):
        f = self.root / 'a.mp4'; f.write_bytes(b'x' * 1000)
        expected = playlist_queue.fingerprint(f); expected.pop('mtime_ns')
        self.assertTrue(playlist_queue.unchanged(f, expected))


class LighterInterface(Base):
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        return w

    def test_thumbnail_memory_is_bounded_lru(self):
        from app.thumbnails import ThumbnailLoader
        from PySide6.QtGui import QImage
        loader = ThumbnailLoader(); loader.MEMORY_ITEMS = 3
        for i in range(5): loader.remember(f'u{i}', QImage(1, 1, QImage.Format.Format_RGB32))
        self.assertEqual(list(loader.memory), ['u2', 'u3', 'u4'])
        self.assertIsNotNone(loader.cached('u2')); self.assertEqual(list(loader.memory)[-1], 'u2')

    def test_progress_events_skip_full_view_sync(self):
        w = self.window()
        with patch.object(type(w), 'sync_operation_view') as sync:
            w.state = 'downloading'
            for _ in range(20): w.handle_event({'event': 'progress', 'percent': 10.0, 'total': 100, 'downloaded': 10})
        self.assertLessEqual(sync.call_count, 1)

    def test_review_player_details_fold(self):
        from app.review_player import ReviewPlayer
        player = ReviewPlayer(); self.addCleanup(player.deleteLater)
        player.set_details_visible(False)
        self.assertTrue(all(widget.isHidden() for widget in player.details))
        player.set_details_visible(True)
        self.assertFalse(any(widget.isHidden() for widget in player.details))


class Sampler(unittest.TestCase):
    def test_children_cpu_is_never_negative_and_sampling_survives_errors(self):
        self.assertGreaterEqual(perf_log._children_cpu(), 0)
        meter = perf_log.Meter('download')
        with patch.object(perf_log, 'psutil', None, create=True):
            meter.sample()  # must not raise
        entry = meter.record('completed')
        self.assertNotIn('realtime_x', json.dumps(entry).lower().replace('"realtime_x": null', ''))


class CompanionRedesign(unittest.TestCase):
    css = (EXT / 'popup.css').read_text(encoding='utf-8')

    def test_light_and_dark_tokens(self):
        self.assertIn('prefers-color-scheme:light', self.css)
        for token in ('--bg', '--surface', '--ink', '--accent', '--task-color'):
            self.assertIn(token, self.css)

    def test_both_theme_palettes_match_app(self):
        import app.theme as theme
        from app.status_palette import COLORS, _RAW
        previous = theme.mode()
        try:
            for mode in ('dark', 'light'):
                theme.set_mode(mode)
                for state in _RAW:
                    self.assertIn(f'#task[data-state="{state}"] {{--task-color:{COLORS[state]};}}', self.css)
        finally:
            theme.set_mode(previous)

    def test_single_style_layer_and_fixed_width(self):
        self.assertNotIn('radial-gradient', self.css)  # the old stacked layers are gone
        self.assertIn('html{width:380px', self.css)

    def test_closed_app_message_is_not_duplicated(self):
        js = (EXT / 'popup.js').read_text(encoding='utf-8')
        self.assertNotIn("$('task-error').textContent=t(result?.code||'error')", js)

    def test_html_ids_unchanged(self):
        html = (EXT / 'popup.html').read_text(encoding='utf-8')
        for name in ('connection', 'tab-download', 'transcribe', 'url', 'enqueue', 'task', 'state', 'progress', 'task-error', 'result'):
            self.assertRegex(html, rf'id="{name}"')


class CompletionGlowRow(Base):
    """Mint outline that crosses a queue row once on the real transition to 'completed'."""
    def setUp(self):
        super().setUp()
        os.environ['HORIZON_REDUCE_MOTION'] = '0'
        from app.ui import Window
        self.w = Window(); self.q = self.w.download_queue; self.q.auto_run = False; self.q.user_paused = True
        self.w.resize(1200, 800); self.w.show(); self.w.navigate('classic'); self.app.processEvents()

    def tearDown(self):
        os.environ.pop('HORIZON_REDUCE_MOTION', None)
        self.q.active_id = None; self.w._closing = True; self.w.close(); self.app.processEvents()
        super().tearDown()

    def glows(self):
        from app.completion_glow import CompletionGlow
        return [g for g in self.q.table.viewport().findChildren(CompletionGlow) if g.isVisible()]

    def wait(self, ms):
        from PySide6.QtTest import QTest
        QTest.qWait(ms)

    def run_item(self, outcome='completed', url='https://example.org/v'):
        identity = self.q.model.add([url], self.q.policy())[0]
        self.q.refresh(); self.q.active_id = identity; self.q.phase = 'processing'
        self.q.model.update(identity, status='running'); self.q.refresh()
        if outcome == 'completed':
            self.q.completion = dict(path=str(self.root / 'v.mp4'), verification=dict(bytes=10, decoded_without_errors=True))
        elif outcome == 'failed':
            self.q.worker_error = 'boom'
        with patch.object(self.q, 'schedule'):
            self.q.worker_finished(0 if outcome == 'completed' else 1, outcome == 'cancelled')
        self.app.processEvents()
        return identity

    def test_completed_row_glows_once_then_everything_stops(self):
        identity = self.run_item()
        glows = self.glows(); self.assertEqual(len(glows), 1)
        glow = glows[0]; row = self.q._row_ids.index(identity)
        self.assertTrue(glow.geometry().intersects(self.q.table.visualRect(self.q.table.model().index(row, 0))))
        self.assertTrue(glow.testAttribute(__import__('PySide6.QtCore', fromlist=['Qt']).Qt.WidgetAttribute.WA_TransparentForMouseEvents))
        self.wait(400); self.assertGreater(glow.get_progress(), 0)
        for _ in range(5): self.q.refresh()          # repeated updates of the same state never replay
        self.assertEqual(len(self.glows()), 1)
        self.wait(1100); self.assertEqual(self.glows(), [])
        self.assertEqual(self.q.glows, {})

    def test_cancelled_never_glows_and_failed_turns_red_then_stays(self):
        self.run_item('cancelled', 'https://example.org/c')
        self.assertEqual(self.glows(), [])
        failed = self.run_item('failed')
        glows = self.glows(); self.assertEqual(len(glows), 1)
        glow = glows[0]; self.assertEqual(glow.kind, 'failed'); self.assertFalse(glow.resting)
        self.wait(1400)
        self.assertEqual(self.glows(), [glow]); self.assertTrue(glow.resting); self.assertIsNone(glow.animation)
        self.q.refresh(); self.app.processEvents(); self.assertEqual(self.glows(), [glow])   # survives refreshes
        # the failed row's own action is now an X that removes it (only when clicked)
        row = self.q._row_ids.index(failed); cell = self.q.table.cellWidget(row, 0)
        self.assertEqual(cell.findChildren(QCheckBox), [])                # the X takes the selector's place
        action = [b for b in cell.findChildren(QPushButton) if b.property('rowRemove')][0]
        self.assertEqual(action.toolTip(), 'Remover da lista')
        right = self.q.table.cellWidget(row, 2).findChildren(QPushButton)[0]
        self.assertNotEqual(right.toolTip(), 'Remover da lista')
        with patch.object(self.q, 'error'): right.click()                 # right button shows details, never removes
        self.assertIsNotNone(self.q.model.get(failed))
        action.click(); self.app.processEvents(); self.wait(50)
        self.assertIsNone(self.q.model.get(failed)); self.assertEqual(self.glows(), [])


    def test_selector_is_centered_between_wall_and_thumbnail_and_clear_of_outline(self):
        from app.visuals import ThumbnailBox
        identity = self.run_item()
        for state in ('completed', 'failed'):
            if state == 'failed': identity = self.run_item('failed', 'https://example.org/f')
            row = self.q._row_ids.index(identity); cell = self.q.table.cellWidget(row, 0)
            control = (cell.findChildren(QCheckBox) or [b for b in cell.findChildren(QPushButton) if b.property('rowRemove')])[0]
            slot = control.parentWidget(); thumb = cell.findChildren(ThumbnailBox)[0]
            left_gap = slot.geometry().left(); right_gap = thumb.geometry().left() - slot.geometry().right() - 1
            self.assertEqual(left_gap, right_gap)
            self.assertGreaterEqual(left_gap, 10)                            # the outline (1.5 px) never touches it
            self.assertLessEqual(abs(control.geometry().center().x() - slot.width() / 2), 1)
    def test_failed_rows_loaded_later_are_marked_without_animation(self):
        self.run_item('failed'); self.wait(1300)
        from app.ui import Window
        other = Window(); other.resize(1200, 800); other.show(); other.navigate('classic'); self.app.processEvents()
        self.addCleanup(lambda: (setattr(other, '_closing', True), other.close(), self.app.processEvents()))
        marks = list(other.download_queue.glows.values())
        self.assertEqual(len(marks), 1); self.assertTrue(marks[0].resting); self.assertIsNone(marks[0].animation)

    def test_red_mark_leaves_when_row_is_no_longer_failed(self):
        identity = self.run_item('failed'); self.wait(1300)
        self.q.model.update(identity, status='pending'); self.q.refresh(); self.app.processEvents(); self.wait(50)
        self.assertEqual(self.glows(), [])

    def test_transfer_at_100_percent_without_final_file_does_not_glow(self):
        identity = self.q.model.add(['https://example.org/v'], self.q.policy())[0]
        self.q.active_id = identity; self.q.phase = 'downloading'; self.q.model.update(identity, status='running', percent=100)
        self.q.refresh(); self.app.processEvents()
        self.assertEqual(self.glows(), [])

    def test_sequential_completions_each_glow_independently(self):
        first = self.run_item(url='https://example.org/a'); self.wait(300)
        second = self.run_item(url='https://example.org/b')
        self.assertEqual(set(self.q.glows), {first, second}); self.assertEqual(len(self.glows()), 2)
        self.wait(1300); self.assertEqual(self.glows(), [])

    def test_history_loaded_completed_items_do_not_glow(self):
        self.run_item(); self.wait(1300)
        from app.ui import Window
        other = Window(); other.show(); self.app.processEvents()
        self.addCleanup(lambda: (setattr(other, '_closing', True), other.close(), self.app.processEvents()))
        from app.completion_glow import CompletionGlow
        self.assertEqual(other.download_queue.model.items[0]['status'], 'completed')
        self.assertEqual(other.download_queue.table.viewport().findChildren(CompletionGlow), [])

    def test_row_removed_during_animation_stops_it(self):
        identity = self.run_item(); self.assertEqual(len(self.glows()), 1)
        self.q.model.clear_completed(); self.q.refresh(); self.wait(80)
        self.assertEqual(self.glows(), [])

    def test_window_closing_during_animation_is_safe(self):
        self.run_item(); self.w._closing = True; self.w.close(); self.wait(200)

    def test_reduced_motion_shows_static_outline(self):
        os.environ['HORIZON_REDUCE_MOTION'] = '1'
        self.run_item(); glow = self.glows()[0]
        self.assertTrue(glow.still); self.assertIsNone(glow.animation)
        self.wait(1100); self.assertEqual(self.glows(), [])

    def test_color_follows_theme(self):
        import app.theme as theme
        from app.completion_glow import glow_color
        previous = theme.mode()
        try:
            theme.set_mode('dark'); dark = glow_color().name()
            theme.set_mode('light'); light = glow_color().name()
        finally: theme.set_mode(previous)
        self.assertNotEqual(dark, light)
        self.assertEqual(dark.upper(), theme.DARK['accent_hover'].upper())


@unittest.skipUnless(FFMPEG, 'needs ffmpeg')
class MergedPartsStayInStaging(Base):
    """01/11 bug: a song downloaded as MP4 left three files (final + .f401.mp4 + .f140.m4a)."""
    def test_real_yt_dlp_merge_leaves_only_the_final_file(self):
        import functools, http.server, threading
        from yt_dlp import YoutubeDL
        from yt_dlp.postprocessor import PostProcessor
        from app.worker import keep_parts_in_staging
        media = self.root / 'media'; media.mkdir()
        subprocess.run([FFMPEG, '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=160x120:duration=2', '-c:v', 'libx264', str(media / 'v.mp4')], check=True)
        subprocess.run([FFMPEG, '-v', 'error', '-f', 'lavfi', '-i', 'sine=duration=2', '-c:a', 'aac', str(media / 'a.m4a')], check=True)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(media)))
        server.RequestHandlerClass.log_message = lambda *a: None
        threading.Thread(target=server.serve_forever, daemon=True).start(); self.addCleanup(server.shutdown)
        base = f'http://127.0.0.1:{server.server_port}/'
        results = {}
        for fixed in (False, True):
            home = self.root / f'home{fixed}'; staging = self.root / f'staging{fixed}'; home.mkdir(); staging.mkdir()
            info = {'id': 'x1', 'title': 'Song', 'extractor': 'test', 'extractor_key': 'Test', 'webpage_url': base,
                    'formats': [{'format_id': '401', 'url': base + 'v.mp4', 'ext': 'mp4', 'vcodec': 'avc1', 'acodec': 'none', 'protocol': 'http'},
                                {'format_id': '140', 'url': base + 'a.m4a', 'ext': 'm4a', 'vcodec': 'none', 'acodec': 'mp4a', 'protocol': 'http'}]}
            options = {'format': '401+140', 'paths': {'home': str(home), 'temp': str(staging)}, 'keepvideo': True, 'quiet': True,
                       'no_warnings': True, 'noprogress': True, 'outtmpl': '%(title)s [%(id)s].%(ext)s', 'merge_output_format': 'mp4',
                       'ffmpeg_location': str(Path(FFMPEG).parent), 'postprocessors': [{'key': 'FFmpegVideoRemuxer', 'preferedformat': 'mp4'}]}
            with YoutubeDL(options) as ydl:
                if fixed:
                    class Keep(PostProcessor):
                        def run(self, data, staging=staging): keep_parts_in_staging(data, staging); return [], data
                    ydl.add_post_processor(Keep(ydl), when='post_process')
                ydl.process_ie_result(info, download=True)
            results[fixed] = sorted(p.name for p in home.iterdir())
        self.assertEqual(len(results[False]), 3)                       # reproduces the reported bug
        self.assertEqual(results[True], ['Song [x1].mp4'])

    def test_files_outside_staging_are_left_alone(self):
        from app.worker import keep_parts_in_staging
        staging = self.root / 'staging'; staging.mkdir()
        inside, outside = str(staging / 'a.f1.mp4'), str(self.root / 'kept.mp4')
        info = {'filepath': str(staging / 'a.mp4'), '__files_to_move': {inside: '', outside: '', str(staging / 'sub.vtt'): str(self.root / 'sub.vtt')}}
        keep_parts_in_staging(info, staging)
        self.assertEqual(set(info['__files_to_move']), {outside, str(staging / 'sub.vtt')})

    def test_worker_registers_the_filter(self):
        self.assertIn("ydl.add_post_processor(KeepPartsInStaging(ydl), when='post_process')", Path('app/worker.py').read_text(encoding='utf-8'))


@unittest.skipIf(os.name == 'nt', 'ps fallback is POSIX')
class SamplerWithoutPsutil(unittest.TestCase):
    def test_ps_reads_the_whole_process_group(self):
        child = subprocess.Popen([sys.executable, '-c', 'import os,time;os.setsid();x=bytearray(60*10**6);time.sleep(3)'])
        self.addCleanup(child.wait); time.sleep(1)
        meter = perf_log.Meter('download'); meter.use_ps = True
        meter.process = type('P', (), {'processId': lambda self: child.pid})()
        meter.sample()
        self.assertEqual(meter.samples, 1); self.assertGreater(meter.peak_rss, 50 * 2**20)
        self.assertEqual(meter.fields['memory_source'], 'ps')


class RepeatAnalyzedCard(Base):
    def test_add_again_after_short_guard(self):
        from app.ui import Window
        from test_v02 import source
        w = Window(); q = w.download_queue; q.auto_run = False; q.user_paused = True
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        url = 'https://www.youtube.com/watch?v=abc'
        w.url.setText(url); w.catalog = source(); w.catalog_url = url; w.card_controller.refresh()
        b = w.enqueue_button; self.assertEqual(b.text(), 'Adicionar à fila'); self.assertTrue(b.isEnabled())
        q.add_analyzed(); q.add_analyzed()                                  # double click: one item
        self.assertEqual(len(q.model.items), 1)
        self.assertEqual(b.text(), 'Adicionado à fila'); self.assertFalse(b.isEnabled())
        w.card_controller.recent = (w.card_controller.recent[0], time.monotonic() - 5); w.card_controller.refresh()
        # r6 revisão: held while the same configuration waits/downloads (no accidental duplicate)
        self.assertEqual(b.text(), 'Adicionado à fila'); self.assertFalse(b.isEnabled())
        q.model.update(q.model.items[0]['id'], status='completed'); w.card_controller.refresh()
        self.assertEqual(b.text(), 'Adicionar novamente'); self.assertTrue(b.isEnabled()); self.assertEqual(b.objectName(), 'primary')
        q.add_analyzed(); self.assertEqual(len(q.model.items), 2)
        q.model.update(q.model.items[1]['id'], status='failed'); w.card_controller.recent = None; w.card_controller.refresh()
        self.assertTrue(b.isEnabled()); self.assertEqual(b.objectName(), 'primary')                 # after an error: green again
        q.model.update(q.model.items[1]['id'], status='cancelled'); w.card_controller.refresh(); self.assertTrue(b.isEnabled())

    def test_inner_glow_paints_inside_the_row(self):
        from PySide6.QtCore import QRect
        from PySide6.QtWidgets import QWidget
        from app.completion_glow import CompletionGlow
        os.environ['HORIZON_REDUCE_MOTION'] = '0'; self.addCleanup(os.environ.pop, 'HORIZON_REDUCE_MOTION', None)
        host = QWidget(); host.resize(600, 80); host.show(); self.addCleanup(host.deleteLater)
        glow = CompletionGlow(host, lambda: QRect(0, 10, 600, 60)); glow.animation.stop(); glow.set_progress(0.2)
        image = glow.grab().toImage()
        # v1.0.3 (Opcao A): completion = the bottom line flashes full width with a soft halo just above it
        for x in (5, 300, 594): self.assertGreater(image.pixelColor(x, 58).alpha(), 200, x)
        self.assertGreater(image.pixelColor(300, 53).alpha(), 0)          # halo
        self.assertEqual(image.pixelColor(300, 20).alpha(), 0)            # the row itself is untouched
        glow.finish()



class MusicTranscription(Base):
    """01/11: a song transcribed only 15 lines (to 2:45 of 3:07): Silero VAD kept 43 s of 187 s."""
    def test_policy_decision(self):
        from app import speech_activity as sa
        wav = self.root / 'x.wav'
        import wave
        with wave.open(str(wav), 'wb') as out: out.setnchannels(1); out.setsampwidth(2); out.setframerate(16000); out.writeframes(b'\0\0' * 16000)
        with patch.object(sa, 'measure', return_value=(0.99, 0.23)): self.assertEqual(sa.policy(wav)[0], False)   # the song
        with patch.object(sa, 'measure', return_value=(0.88, 1.0)): self.assertEqual(sa.policy(wav)[0], True)    # the interview
        with patch.object(sa, 'measure', return_value=(0.2, 0.15)): self.assertEqual(sa.policy(wav)[0], True)    # speech with long silences
        with patch.object(sa, 'measure', side_effect=RuntimeError): self.assertEqual(sa.policy(wav)[0], True)    # failure keeps VAD
        self.assertTrue(sa.policy(self.root / 'missing.wav')[0])

    def test_low_confidence_loops_are_dropped_but_real_repeats_stay(self):
        from app.speech_activity import drop_low_confidence_repeats
        rows = [dict(text='Bueno', avg_logprob=-0.23), dict(text='Bueno', avg_logprob=-0.23), dict(text='Bueno', avg_logprob=-0.72),
                dict(text='bueno ', avg_logprob=-0.72), dict(text='Outra', avg_logprob=-0.9)]
        kept, dropped = drop_low_confidence_repeats(rows)
        self.assertEqual([r['text'] for r in kept], ['Bueno', 'Bueno', 'Outra']); self.assertEqual(dropped, 2)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'needs ffmpeg')
    def test_real_vad_measure_on_synthetic_music_and_silence(self):
        try: import faster_whisper.vad  # noqa
        except Exception: self.skipTest('faster_whisper not installed')
        from app import speech_activity as sa
        music = self.root / 'music.wav'; quiet = self.root / 'quiet.wav'
        subprocess.run([FFMPEG, '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=220:duration=20', '-f', 'lavfi', '-i', 'anoisesrc=d=20:a=0.05',
                        '-filter_complex', 'amix=inputs=2', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(music)], check=True)
        subprocess.run([FFMPEG, '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=16000:cl=mono', '-t', '10', '-c:a', 'pcm_s16le', str(quiet)], check=True)
        use, info = sa.policy(music); self.assertFalse(use); self.assertEqual(info['mode'], 'music')
        use, info = sa.policy(quiet); self.assertTrue(use)

    def test_engine_transcribes_music_blocks_without_vad_and_says_so(self):
        import test_v06
        case = test_v06.TranscriptionEngine('test_timestamp_rounding_and_long_hours'); case.setUp(); self.addCleanup(case.tearDown)
        seen = []
        class Model:
            def __init__(self, *a, **k): pass
            def transcribe(self, *a, **k):
                seen.append(k.get('vad_filter'))
                return iter([types.SimpleNamespace(start=2, end=3, text='Verso', avg_logprob=-0.2)]), types.SimpleNamespace(language='pt')
        from app import speech_activity
        with patch.object(speech_activity, 'policy', return_value=(False, dict(mode='music', active=0.99, vad_speech=0.23))):
            case.execute(200, model_factory=Model)
        self.assertEqual(seen, [False])
        self.assertTrue(any('música detectada' in e.get('message', '') for e in case.events if e['event'] == 'log'))
        seen.clear(); case2 = test_v06.TranscriptionEngine('test_timestamp_rounding_and_long_hours'); case2.setUp(); self.addCleanup(case2.tearDown)
        with patch.object(speech_activity, 'policy', return_value=(True, dict(mode='speech', active=0.9, vad_speech=0.95))):
            case2.execute(200, model_factory=Model)
        self.assertEqual(seen, [True])                                      # speech keeps the old path


@unittest.skipUnless(FFMPEG, 'needs ffmpeg')
class ContinuousWaveform(Base):
    def player(self):
        from app.review_player import ReviewPlayer
        audio = self.root / 'whole.wav'
        subprocess.run([FFMPEG, '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=30', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(audio)], check=True)
        player = ReviewPlayer(); self.addCleanup(player.deleteLater)
        return player, dict(sample_audio=str(audio), sample_audio_offset=0.0)

    def wait_loaded(self, player):
        from PySide6.QtTest import QTest
        for _ in range(100):
            QTest.qWait(50)
            if player.waveform.peaks and player.loaded_key == player.context['key']: return
        self.fail('waveform not prepared')

    def test_whole_media_when_continuous_and_interval_again_when_unticked(self):
        player, source = self.player()
        player.set_context(source, 10.0, 12.0); player.prepare_selection(); self.wait_loaded(player)
        self.assertAlmostEqual(player.duration, 2.0, places=1); self.assertEqual(player.timeline.value(), 0)
        player.continuous.setChecked(True); self.assertEqual(player.waveform.peaks, [])   # no stale waveform while loading
        player.prepare_selection(); self.wait_loaded(player)
        self.assertAlmostEqual(player.duration, 30.0, places=1); self.assertEqual(player.begin, 0.0)
        self.assertEqual(player.timeline.value(), 10000)                                  # cursor at the selection start
        a, b = player.waveform.region; self.assertAlmostEqual(a, 10 / 30, places=2); self.assertAlmostEqual(b, 12 / 30, places=2)
        self.assertAlmostEqual(player.waveform.position, 10 / 30, places=2)
        player.continuous.setChecked(False); player.prepare_selection(); self.wait_loaded(player)
        self.assertAlmostEqual(player.duration, 2.0, places=1)

    def test_changing_selection_while_loading_never_shows_old_waveform(self):
        player, source = self.player()
        player.continuous.setChecked(True)
        player.set_context(source, 5.0, 6.0); player.prepare_selection()
        player.set_context(source, 20.0, 22.0); self.assertEqual(player.waveform.peaks, [])
        player.prepare_selection(); self.wait_loaded(player)
        self.assertEqual(player.timeline.value(), 20000)


class SharedTimecodeAndQueueFromTranscript(Base):
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        return w

    def test_both_screens_use_the_same_field_and_nothing_is_cut(self):
        from app.partial_download_ui import TimecodeEdit
        w = self.window(); p = w.transcription_page
        self.assertIsInstance(w.partial_controls.start, TimecodeEdit); self.assertIsInstance(p.clip_start, TimecodeEdit)
        p.clip_start.setText('00:01:22')
        needed = p.clip_start.fontMetrics().horizontalAdvance('00:01:22')
        self.assertGreater(p.clip_start.width(), needed + 10)
        w.resize(760, 600); self.app.processEvents(); self.assertGreater(p.clip_start.width(), needed + 10)

    def load(self, w, url='https://www.youtube.com/watch?v=FU-x4_Zs-MQ&list=RDghNz-xBQ7cY&index=2', duration=187.16):
        from app import transcript_clip_ui as ui
        p = w.transcription_page
        p.project = dict(source=dict(kind='url', url=url, title='Colômbia'), document=dict(metadata=dict(duration=duration)))
        ui.select(p, 82.95, 86.412)
        return p, ui

    def test_hints_removed_errors_still_visible(self):
        w = self.window(); p, ui = self.load(w)
        self.assertFalse(hasattr(p, 'review_hint') and p.review_hint.isVisibleTo(p))
        self.assertEqual(p.clip_note.text(), '')
        p.clip_start.setText('00:01:30'); p.clip_end.setText('00:01:20'); ui.refresh(p)
        self.assertIn('antes do fim', p.clip_note.text()); self.assertFalse(p.clip_enqueue.isEnabled())

    def test_several_intervals_go_straight_to_the_queue_and_stay_frozen(self):
        w = self.window(); p, ui = self.load(w); q = w.download_queue
        page = w.pages.currentIndex()
        self.assertFalse(p.clip_enqueue.isHidden()); p.clip_enqueue.click(); p.clip_enqueue.click()   # double click
        self.assertEqual(len(q.model.items), 1); self.assertEqual(w.pages.currentIndex(), page)      # stays on the transcription
        first = q.model.items[0]; self.assertEqual((first['job']['clip']['start'], first['job']['clip']['end']), (82, 87))
        self.assertEqual(first['job']['url'], first['job']['clip']['source_url']); self.assertEqual(first['job']['clip']['video_id'], 'FU-x4_Zs-MQ')
        self.assertIn('adicionado', p.clip_status.text().lower())
        p.clip_enqueue_guard = 0; ui.select(p, 161.29, 165.25); p.clip_enqueue.click()
        self.assertEqual(len(q.model.items), 2)
        self.assertEqual((q.model.items[0]['job']['clip']['start'], q.model.items[0]['job']['clip']['end']), (82, 87))  # unchanged
        self.assertEqual((q.model.items[1]['job']['clip']['start'], q.model.items[1]['job']['clip']['end']), (161, 166))
        self.assertEqual(q.model.items[1]['job']['action'], 'queued_download')
        self.assertTrue(q.user_paused)                                    # respects a paused queue

    def test_local_sources_and_other_sites_get_no_url_action(self):
        w = self.window(); p, ui = self.load(w, url='https://vimeo.com/123')
        self.assertTrue(p.clip_enqueue.isHidden())
        p.clip_enqueue.click(); self.assertEqual(len(w.download_queue.model.items), 0)

    def test_interval_beyond_media_is_refused(self):
        w = self.window(); p, ui = self.load(w, duration=100.0)
        p.clip_enqueue.click(); self.assertEqual(len(w.download_queue.model.items), 1)
        p.clip_enqueue_guard = 0; ui.select(p, 98.0, 120.0); p.clip_enqueue.click()
        self.assertEqual(len(w.download_queue.model.items), 1); self.assertIn('duração', p.clip_status.text())


class LiveTheme(Base):
    def test_logo_switches_live_saves_and_matches_a_fresh_start(self):
        import numpy as np
        import app.theme as theme
        from app.ui import Window
        os.environ['HORIZON_REDUCE_MOTION'] = '1'; self.addCleanup(os.environ.pop, 'HORIZON_REDUCE_MOTION', None)
        previous = theme.mode(); self.addCleanup(lambda: (theme.set_mode(previous), QApplication.instance().setStyleSheet(theme.STYLE)))
        theme.set_mode('dark'); theme.track_styles(); QApplication.instance().setStyleSheet(theme.STYLE)
        def grab(window):
            window.resize(1100, 700); window.show(); window.navigate('settings'); self.app.processEvents()
            image = window.grab().toImage().convertToFormat(window.grab().toImage().Format.Format_RGB32)
            return np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine())[:, :image.width() * 4].copy()
        w = Window(); self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        dark = grab(w)
        w.brand_mark.on_click(); self.app.processEvents()
        self.assertEqual(theme.mode(), 'light'); self.assertEqual(json.loads((self.root / 'appearance.json').read_text())['appearance'], 'light')
        self.assertEqual(w.appearance.currentData(), 'light')
        live = grab(w)
        fresh = Window(); self.addCleanup(lambda: (setattr(fresh, '_closing', True), fresh.close(), self.app.processEvents()))
        self.assertLess((np.abs(grab(fresh).astype(int) - live.astype(int)) > 30).mean(), 0.01)   # same as starting in light
        self.assertGreater((np.abs(dark.astype(int) - live.astype(int)) > 30).mean(), 0.3)
        w.brand_mark.on_click(); self.app.processEvents(); self.assertEqual(theme.mode(), 'dark')

    def test_reveal_grows_from_the_logo_and_logo_turns(self):
        import app.theme as theme
        from PySide6.QtTest import QTest
        from app.ui import Window
        os.environ['HORIZON_REDUCE_MOTION'] = '0'; self.addCleanup(os.environ.pop, 'HORIZON_REDUCE_MOTION', None)
        previous = theme.mode(); self.addCleanup(lambda: (theme.set_mode(previous), QApplication.instance().setStyleSheet(theme.STYLE)))
        w = Window(); w.resize(900, 600); w.show(); self.app.processEvents()
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        w.toggle_theme(); reveal = w._theme_reveal
        mark = w.topbar.brand_mark   # v1.0.6: the logo of the top bar (the sidebar is hidden)
        center = mark.mapTo(w, mark.rect().center())
        self.assertAlmostEqual(reveal.center.x(), center.x(), delta=1); self.assertAlmostEqual(reveal.center.y(), center.y(), delta=1)
        QTest.qWait(250); self.assertGreater(reveal._radius, 0); self.assertNotEqual(mark.angle, 0)
        QTest.qWait(700); self.assertEqual(mark.angle, 0.0)
        from app.theme_toggle import Reveal
        self.assertEqual([r for r in w.findChildren(Reveal) if r.isVisible()], [])


if __name__ == '__main__':
    unittest.main()
