import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.catalog import summarize
from app.playlists import mixed_video_playlist, playlist_summary, safe_folder_name, select_playlist_format
from app.playlist_queue import QueueFile, QueueCancelled, run_queue


def playlist():
    return playlist_summary({'id': 'p1', 'title': 'My: playlist / demo', 'entries': [
        {'id': str(i), 'title': f'Video {i}', 'url': f'https://example.org/video/{i}'} for i in range(1, 4)]},
        'https://example.org/playlist')


def catalog(height=1080):
    return summarize({'title': 'Owned', 'formats': [
        {'format_id': 'a', 'url': 'https://example.org/a', 'vcodec': 'none', 'acodec': 'mp4a', 'ext': 'm4a'},
        {'format_id': 'v', 'url': 'https://example.org/v', 'vcodec': 'avc1', 'acodec': 'none', 'ext': 'mp4', 'height': height}]})


class DiscoveryTests(unittest.TestCase):
    def test_mixed_url_and_lightweight_placeholders(self):
        self.assertTrue(mixed_video_playlist('https://www.youtube.com/watch?v=id&list=pl'))
        self.assertTrue(mixed_video_playlist('https://youtu.be/id?list=pl'))
        self.assertFalse(mixed_video_playlist('https://www.youtube.com/playlist?list=pl'))
        self.assertFalse(mixed_video_playlist('https://www.youtube.com/watch?v=id'))
        result = playlist_summary({'title': 'P', 'entries': [None,
            {'id': 'abcdefghijk', 'ie_key': 'Youtube', 'title': 'Public'},
            {'url': 'https://example.org/private', 'availability': 'private'}]}, 'https://example.org/p')
        self.assertEqual(result['count'], 3)
        self.assertFalse(result['items'][0]['available'])
        self.assertTrue(result['items'][1]['available'])
        self.assertFalse(result['items'][2]['available'])
        self.assertNotIn('formats', result['items'][1])

    def test_windows_names_and_empty_playlist(self):
        for value in ('CON', 'LPT1.txt', '..', 'a/b:c?%'):
            name = safe_folder_name(value)
            self.assertNotIn('/', name); self.assertNotIn(':', name); self.assertNotIn('%', name)
            self.assertNotIn(name.upper(), ('CON', 'LPT1.TXT', '..'))
        with self.assertRaises(ValueError): playlist_summary({'entries': []}, 'https://example.org/p')

    def test_resolution_is_a_ceiling_with_per_item_fallback(self):
        selected, _ = select_playlist_format(catalog(720), 'video', 'mp4', 1080)
        self.assertEqual(selected['height'], 720)
        with self.assertRaises(ValueError): select_playlist_format(catalog(2160), 'video', 'mp4', 1080)
        selected, _ = select_playlist_format(catalog(2160), 'audio', 'mp3', 720)
        self.assertEqual(selected['format_id'], 'a')


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.test_root = (Path(__file__).resolve().parents[1] / 'data' / 'queue-test-temp').resolve()
        self.test_root.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=self.test_root)
        self.environment = patch.dict(os.environ, {'DOWNLOADER_DATA': str(Path(self.temp.name) / 'state')})
        self.environment.start()
        self.events = []
        self.downloads = []

    def tearDown(self):
        assert Path(self.temp.name).resolve().parent == self.test_root
        self.environment.stop(); self.temp.cleanup()

    def create(self, selected=(1, 2, 3), kind='video', container='mp4'):
        return QueueFile.create(playlist(), selected, {'kind': kind, 'container': container, 'height': 1080},
                                Path(self.temp.name) / 'output')

    def emit(self, event, **data): self.events.append(dict(event=event, **data))

    def download(self, job):
        self.downloads.append(job)
        path = Path(job['destination']) / (job['filename_prefix'] + 'Owned.' + job['container'])
        path.write_bytes(b'owned test fixture')
        return {'path': str(path), 'title': 'Owned', 'verification': {'decoded_without_errors': True}}

    def run_queue(self, queue, metadata=None, download=None, cancelled=None):
        with patch('app.playlist_queue.time.sleep'):
            return run_queue(queue, metadata or (lambda url: catalog()), download or self.download, self.emit, cancelled)

    def test_subset_is_ordered_numbered_and_folder_collision_is_avoided(self):
        first = self.create((3, 1)); second = self.create((1,))
        self.assertNotEqual(first.state['directory'], second.state['directory'])
        self.run_queue(first)
        self.assertEqual([j['filename_prefix'] for j in self.downloads], ['0001 - ', '0003 - '])
        self.assertEqual(first.state['status'], 'complete')

    def test_item_failure_does_not_abort_other_items(self):
        queue = self.create()
        def metadata(url):
            if url.endswith('/2'): raise RuntimeError('Private or unavailable')
            return catalog(720 if url.endswith('/1') else 1080)
        self.run_queue(queue, metadata)
        self.assertEqual([i['status'] for i in queue.state['items']], ['verified', 'failed', 'verified'])
        self.assertEqual(queue.state['items'][0]['actual_height'], 720)
        self.assertEqual(self.events[-1]['failed'], 1)

    def test_cancel_and_resume_skip_verified_without_reextracting_or_redownloading(self):
        queue = self.create()
        stopped = lambda: len(self.downloads) == 1
        self.run_queue(queue, cancelled=stopped)
        self.assertEqual(queue.state['status'], 'cancelled')
        calls = []
        restored = QueueFile.load(queue.path)
        self.run_queue(restored, metadata=lambda url: calls.append(url) or catalog())
        self.assertEqual(len(self.downloads), 3)
        self.assertEqual(len(calls), 2)
        self.assertTrue(any(e.get('skipped') for e in self.events))
        self.assertEqual(restored.state['status'], 'complete')

    def test_mid_item_interruption_is_persisted_and_recovered(self):
        queue = self.create((1, 2))
        def interrupted(job):
            (Path(job['destination']) / 'partial.part').write_bytes(b'partial')
            raise QueueCancelled()
        self.run_queue(queue, download=interrupted)
        self.assertEqual(queue.state['items'][0]['status'], 'running')
        self.assertEqual(QueueFile.latest_pending().path, queue.path)
        self.run_queue(QueueFile.load(queue.path))
        self.assertEqual(len(self.downloads), 2)

    def test_changed_completed_file_is_preserved_and_not_falsely_skipped(self):
        queue = self.create((1,)); self.run_queue(queue)
        file = Path(queue.state['items'][0]['result']['path']); file.write_bytes(b'changed by user')
        self.run_queue(QueueFile.load(queue.path))
        self.assertEqual(len(self.downloads), 1)
        self.assertEqual(file.read_bytes(), b'changed by user')
        self.assertEqual(self.events[-1]['failed'], 1)

    def test_audio_policy_and_concurrent_queue_lock(self):
        queue = self.create((1,), 'audio', 'mp3')
        self.run_queue(queue)
        self.assertEqual(self.downloads[0]['kind'], 'audio')
        self.assertFalse(self.downloads[0]['plan']['expect_video'])
        with queue.lease():
            with self.assertRaisesRegex(RuntimeError, 'outra janela'):
                with queue.lease(): pass

    def test_stale_lock_after_real_child_process_termination_can_be_recovered(self):
        queue = self.create((1,))
        child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'],
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        lock = queue.path.with_suffix('.lock')
        lock.write_text(str(child.pid))
        child.kill(); child.wait(timeout=10)
        self.run_queue(QueueFile.load(queue.path))
        self.assertEqual(len(self.downloads), 1)
        self.assertFalse(lock.exists())
