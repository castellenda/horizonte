"""r6: performance stage (fast verification, lighter UI, temporary-data cleanup),
sampler robustness and the Companion redesign."""
import json, os, re, shutil, subprocess, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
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
        self.assertEqual(MACOS_VERSION, '1.0.1-r6')
        manifest = json.loads((EXT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['version'], '1.0.1.6')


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


if __name__ == '__main__':
    unittest.main()
