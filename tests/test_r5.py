"""r5: one test (or more) per correction of the r4 audit, plus the performance log."""
import errno, json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QApplication
from app import perf_log, transcript_clip as clip


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name); self.env.start()

    def tearDown(self):
        self.env.stop(); self.temp.cleanup()

    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        return w


@unittest.skipIf(os.name == 'nt', 'POSIX process groups')
class A2CancelStopsWholeTree(Base):
    def test_worker_leads_its_own_group(self):
        from app import worker
        job = Path(self.temp.name) / 'job.json'; job.write_text(json.dumps({'action': 'analyze', 'url': 'https://example.invalid/x'}))
        with patch('os.setsid') as setsid, patch.object(worker, 'execute'):
            self.assertEqual(worker.main(str(job)), 0)
        setsid.assert_called_once()

    def test_cancel_kills_grandchild_ffmpeg_like_process(self):
        w = self.window()
        marker = Path(self.temp.name) / 'child.pid'
        script = ("import os,subprocess,time,sys;os.setsid();"
                  f"p=subprocess.Popen(['sleep','60']);open({str(marker)!r},'w').write(str(p.pid));time.sleep(60)")
        process = QProcess(w); w.process = process; w.active_job = {'action': 'download'}
        process.start(sys.executable, ['-c', script]); self.assertTrue(process.waitForStarted(5000))
        deadline = time.monotonic() + 10
        while not marker.exists() and time.monotonic() < deadline: time.sleep(.05)
        child = int(marker.read_text())
        w.cancel(); process.waitForFinished(5000)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            try: os.kill(child, 0)
            except ProcessLookupError: break
            try: os.waitpid(child, os.WNOHANG)
            except ChildProcessError: pass
            time.sleep(.05)
        else:
            os.kill(child, 9); self.fail('grandchild survived the cancel (orphaned FFmpeg)')
        w.process = None


class A3PublishWithoutHardLinks(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()); self.addCleanup(lambda: __import__('shutil').rmtree(self.dir, True))

    def names(self):
        return lambda: clip.output_path(self.dir, 'video', 1, 2, '.mp4')

    def test_exfat_like_volume_falls_back_to_exclusive_rename(self):
        temp = self.dir / '.part.mp4'; temp.write_bytes(b'new')
        existing = clip.output_path(self.dir, 'video', 1, 2, '.mp4'); existing.write_bytes(b'old')
        target = clip.output_path(self.dir, 'video', 1, 2, '.mp4')
        with patch('os.link', side_effect=OSError(errno.EPERM, 'Operation not permitted')):
            final = clip.publish(temp, target, self.names())
        self.assertEqual(final.read_bytes(), b'new'); self.assertEqual(existing.read_bytes(), b'old')
        self.assertFalse(temp.exists()); self.assertIn('(2)', final.name)

    def test_name_taken_between_check_and_link_gets_next_name(self):
        temp = self.dir / '.part.mp4'; temp.write_bytes(b'new')
        target = clip.output_path(self.dir, 'video', 1, 2, '.mp4'); target.write_bytes(b'someone else')
        final = clip.publish(temp, target, self.names())
        self.assertEqual(target.read_bytes(), b'someone else'); self.assertEqual(final.read_bytes(), b'new')

    def test_other_errors_are_not_swallowed(self):
        temp = self.dir / '.part.mp4'; temp.write_bytes(b'new')
        with patch('os.link', side_effect=OSError(errno.ENOSPC, 'No space')):
            with self.assertRaises(OSError): clip.publish(temp, self.dir / 'x.mp4', self.names())


class A6FfmpegErrorsNeverFillAPipe(unittest.TestCase):
    def test_stderr_is_a_file_not_a_pipe(self):
        seen = {}
        class Fake:
            stdout = iter(())
            def __init__(self, args, **kw): seen.update(kw)
            def wait(self): return 1
            def poll(self): return 1
        source = Path(tempfile.mkdtemp()) / 'in.mp4'; source.write_bytes(b'x')
        job = clip.new_job(source, 0, 2, source.parent / 'Cortes')
        with patch.object(clip, 'probe', return_value=dict(video={'height': 720}, audio=True, duration=10)), \
             patch('subprocess.Popen', Fake):
            with self.assertRaises(RuntimeError): clip.cut(job, emit=lambda *a, **k: None)
        self.assertIsNot(seen['stderr'], subprocess.PIPE)
        self.assertFalse(any(p.name.endswith('.log') for p in (source.parent / 'Cortes').iterdir()))


class A4ExitKnowsAboutTheCut(Base):
    def test_active_workers_include_local_cut(self):
        from app.background import BackgroundController
        w = self.window()
        controller = BackgroundController.__new__(BackgroundController); controller.window = w
        self.assertFalse(controller.active_workers())
        w.transcription_page.clip_process = object()
        self.assertTrue(controller.active_workers())
        w.transcription_page.clip_process = None


class A7PlaylistFolderInCompanion(Base):
    def test_completed_playlist_folder_is_available_on_posix_paths(self):
        from app.companion_tasks import available_file
        w = self.window()
        folder = Path(self.temp.name) / 'Minha playlist'; folder.mkdir(); media = folder / '0001 - vídeo.mp4'; media.write_bytes(b'media')
        w.store.record_verified('k', 'v', media, dict(decoded_without_errors=True, bytes=5), dict(source_url='https://example.invalid/v', content_type='video'))
        item = dict(status='completed', path=str(folder), manifest=str(Path(self.temp.name) / 'q.json'))
        self.assertEqual(available_file(w, item), folder.resolve())


class M1ResolvedPlaylistsStopOfferingResume(Base):
    def write(self, name, status, item_status):
        folder = Path(self.temp.name) / 'playlist-queues'; folder.mkdir(exist_ok=True)
        state = dict(schema=1, id=name, playlist={'title': name, 'url': 'https://example.invalid/p'}, policy={},
                     directory=self.temp.name, items=[dict(index=1, status=item_status)], status=status)
        path = folder / (name + '.json'); path.write_text(json.dumps(state)); return path

    def test_finished_with_errors_is_not_resumable_but_cancelled_is(self):
        from app.playlist_queue import QueueFile
        self.write('done', 'complete_with_errors', 'failed')
        self.assertIsNone(QueueFile.latest_pending())
        time.sleep(.01); cancelled = self.write('stopped', 'cancelled', 'pending')
        self.assertEqual(QueueFile.latest_pending().path, cancelled.resolve())
        with patch.object(QueueFile, 'load', wraps=QueueFile.load) as load:
            QueueFile.latest_pending(); self.assertEqual(load.call_count, 1)  # cached scan: only the hit is read


class M2QueueDoesNotJumpToTop(Base):
    def test_scroll_only_when_a_new_download_becomes_active(self):
        w = self.window(); q = w.download_queue
        job = q.policy(); job.update(action='download', plan={'format': '1', 'parts': []})
        ids = q.model.add(['https://example.invalid/a', 'https://example.invalid/b'], job)
        q.model.update(ids[0], status='running'); q.active_id = ids[0]
        with patch.object(q.table, 'scrollToTop') as scroll:
            q.refresh(); q.refresh(); q.refresh()
        self.assertEqual(scroll.call_count, 1)
        q.active_id = None


class M3M4IdentityAndMessages(unittest.TestCase):
    def test_single_version_source(self):
        from app import version
        self.assertEqual(version.MACOS_VERSION, '1.0.1-r5')
        with patch.object(sys, 'platform', 'darwin'):
            import importlib; v = importlib.reload(version)
            self.assertIn('1.0.1-r5', v.window_title()); self.assertEqual(v.APP_ID_VERSION, '1.0.1-r5')
        importlib.reload(version)

    def test_macos_messages_are_translated(self):
        from PySide6.QtCore import QCoreApplication, QTranslator
        QCoreApplication.instance() or QApplication([])
        translator = QTranslator(); self.assertTrue(translator.load('horizonte_en', str(Path(__file__).parents[1] / 'translations')))
        for text in ('O macOS não conseguiu abrir o arquivo. Verifique o aplicativo padrão.',
                     'O macOS não conseguiu abrir a pasta da playlist.', 'Registrar o desempenho de downloads e transcrições'):
            self.assertTrue(translator.translate('Horizonte', text))
        source = (Path(__file__).parents[1] / 'app/ui.py').read_text(encoding='utf-8')
        self.assertIn("tr('O macOS não conseguiu abrir o arquivo.", source)

    def test_companion_manifest_is_valid_utf8_text(self):
        manifest = json.loads((Path(__file__).parents[1] / 'companion/extension/manifest.json').read_text(encoding='utf-8'))
        self.assertIn('comunicação', manifest['description']); self.assertNotIn('Ã', manifest['description'])


class LinkClearedAfterAdding(Base):
    def test_add_current_clears_the_link_field(self):
        w = self.window()
        with patch.object(w, 'start_job'):
            w.url.setText('https://example.org/video'); w.download_queue.add_current()
        self.assertEqual(w.url.text(), ''); self.assertEqual(len(w.download_queue.model.items), 1)


class PerformanceLog(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()); self.addCleanup(lambda: __import__('shutil').rmtree(self.dir, True))
        ticks = iter(range(0, 10_000, 2))  # a fake clock: each reading is 2 s later
        clock = patch('app.perf_log.time.monotonic', side_effect=lambda: float(next(ticks))); clock.start(); self.addCleanup(clock.stop)

    def test_download_phases_metrics_and_privacy(self):
        m = perf_log.Meter('download', container='mp4')
        m.observe({'event': 'catalog', 'catalog': {'duration': 600, 'extractor': 'Youtube', 'title': 'SECRET TITLE'}})
        m.observe({'event': 'progress'})
        m.observe({'event': 'stage', 'message': 'Combinando vídeo e áudio…'})
        m.observe({'event': 'stage', 'message': 'Verificando arquivo…'})
        m.observe({'event': 'complete', 'path': '/Users/me/secret.mp4', 'title': 'SECRET TITLE',
                   'verification': {'bytes': 50 * 1048576, 'duration': '600', 'height': 1080, 'video': ['h264'], 'audio': ['aac']},
                   'metadata': {'source_url': 'https://secret.example/v', 'platform': 'YouTube', 'content_type': 'video'}})
        m.phases['transfer'] = 10.0
        entry = m.record('completed')
        self.assertEqual(entry['bytes'], 50 * 1048576); self.assertEqual(entry['mb_s'], 5.0)
        self.assertEqual(entry['height'], 1080); self.assertEqual(entry['platform'], 'YouTube')
        self.assertIn('merge', entry['phases']); self.assertIn('verify', entry['phases'])
        text = json.dumps(entry)
        for secret in ('SECRET', 'secret.example', '/Users/'): self.assertNotIn(secret, text)

    def test_transcription_phases_and_realtime_factor(self):
        m = perf_log.Meter('transcription', mode='simples')
        for e in ({'event': 'stage', 'message': 'Analisando o link…'}, {'event': 'metadata', 'duration': 120, 'platform': 'YouTube'},
                  {'event': 'stage', 'message': 'Extraindo o áudio temporário…'}, {'event': 'device', 'device': 'mlx', 'compute_type': 'float16'},
                  {'event': 'stage', 'message': 'Transcrevendo bloco 1/1…'}, {'event': 'complete', 'duration': 120, 'segments': 30, 'device': 'mlx'}):
            m.observe(e)
        entry = m.record('completed')  # fake clock: 6 phase changes x 2 s + start = ~12-14 s wall
        self.assertEqual(entry['device'], 'mlx'); self.assertAlmostEqual(entry['realtime_x'], 120 / entry['wall_s'], places=2)
        self.assertTrue({'analysis', 'audio', 'recognition'} <= set(entry['phases']))

    def test_append_rotate_and_summary_every_20_downloads(self):
        for i in range(19):
            perf_log.write(dict(kind='download', outcome='completed', wall_s=10 + i, mb_s=5.0, app='1.0.1-r5'), self.dir)
            self.assertFalse(perf_log.count('download', self.dir))
        perf_log.write(dict(kind='download', outcome='completed', wall_s=30, mb_s=6.0, app='1.0.1-r5'), self.dir)
        self.assertTrue(perf_log.count('download', self.dir))
        summary = (self.dir / 'resumo.md').read_text(encoding='utf-8')
        self.assertIn('| Download |', summary); self.assertIn('20', summary)
        big = self.dir / 'desempenho.jsonl'
        with big.open('a') as f: f.write('x' * (perf_log.MAX_BYTES + 1) + '\n')
        perf_log.write(dict(kind='cut', outcome='completed'), self.dir)
        self.assertTrue((self.dir / 'desempenho.1.jsonl').is_file()); self.assertEqual(len(big.read_text().splitlines()), 1)

    def test_disabled_setting_writes_nothing(self):
        class Store:
            def get(self, key, default=''): return '0'
        m = perf_log.Meter('download')
        with patch.object(perf_log, 'write') as write: self.assertIsNone(m.finish(Store(), 'completed'))
        write.assert_not_called()

    def test_sampler_measures_cpu_and_memory_of_a_real_process(self):
        try: import psutil  # noqa: F401
        except ImportError: self.skipTest('psutil')
        app = QApplication.instance() or QApplication([])
        process = QProcess(); process.start(sys.executable, ['-c', 'import time\nx=bytearray(30_000_000)\nt=time.time()\nwhile time.time()-t<1.2: pass'])
        self.assertTrue(process.waitForStarted(5000))
        m = perf_log.Meter('cut'); m.process = process; __import__('time').sleep(.8); m.sample()
        process.waitForFinished(5000)
        self.assertGreater(m.peak_rss, 20_000_000); self.assertGreater(sum(m.cpu.values()), .3)


class VendoredYtDlp(unittest.TestCase):
    def test_candidate_uses_the_updated_yt_dlp(self):
        import yt_dlp
        from yt_dlp.version import __version__
        self.assertEqual(__version__, '2026.10.26')
        self.assertIn('vendor', Path(yt_dlp.__file__).parts)


if __name__ == '__main__':
    unittest.main()
