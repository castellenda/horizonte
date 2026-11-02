import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.download_queue import DownloadQueue


class IndependentQueue(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'queue.json'
        self.queue = DownloadQueue(self.path)
        self.job = dict(action='queued_download', kind='video', container='mp4', height=1080,
                        destination=str(Path(self.temp.name) / 'out'))

    def test_settings_are_snapshotted_and_items_are_serial(self):
        ids = self.queue.add(['https://example.org/a', 'https://example.org/b'], self.job)
        self.job['height'] = 720
        self.assertEqual(self.queue.begin()['id'], ids[0])
        self.assertIsNone(self.queue.begin())
        self.assertEqual(self.queue.active['job']['height'], 1080)
        self.queue.update(ids[0], status='completed', path='verified.mp4')
        self.assertEqual(self.queue.begin()['id'], ids[1])

    def test_add_while_active_and_remove_only_waiting(self):
        first = self.queue.add(['https://example.org/a'], self.job)[0]
        self.queue.begin()
        second = self.queue.add(['https://example.org/b'], self.job)[0]
        self.assertFalse(self.queue.remove(first))
        self.assertTrue(self.queue.remove(second))
        self.assertEqual(self.queue.active['id'], first)

    def test_failure_and_cancel_do_not_block_next(self):
        ids = self.queue.add(['https://example.org/'+str(i) for i in range(3)], self.job)
        self.queue.begin(); self.queue.update(ids[0], status='failed', error='HTTP 404')
        self.assertEqual(self.queue.begin()['id'], ids[1])
        self.queue.update(ids[1], status='cancelled')
        self.assertEqual(self.queue.begin()['id'], ids[2])

    def test_restart_preserves_finished_and_recovers_interrupted(self):
        ids = self.queue.add(['https://example.org/a', 'https://example.org/b'], self.job)
        self.queue.begin(); self.queue.update(ids[0], status='completed', path='done.mp4')
        self.queue.begin()
        restored = DownloadQueue(self.path)
        self.assertEqual([i['status'] for i in restored.items], ['completed', 'pending'])
        self.assertEqual(restored.begin()['id'], ids[1])

    def test_bad_batch_has_no_partial_additions(self):
        with self.assertRaises(ValueError):
            self.queue.add(['https://example.org/a', 'not-a-url'], self.job)
        self.assertEqual(self.queue.items, [])
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError): DownloadQueue.links('https://user:password@example.org')
        with self.assertRaises(ValueError): DownloadQueue.links('\n')

    def test_failed_atomic_write_keeps_previous_state(self):
        self.queue.add(['https://example.org/a'], self.job)
        before = self.path.read_bytes()
        with patch('app.download_queue.os.replace', side_effect=OSError('disk full')):
            with self.assertRaises(OSError): self.queue.add(['https://example.org/b'], self.job)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(len(self.queue.items), 1)
        self.assertEqual(list(self.path.parent.glob('*.tmp')), [])

    def test_corrupt_state_is_not_overwritten(self):
        for content in ('[]', '{"schema":99,"items":[]}', 'broken'):
            self.path.write_text(content)
            with self.assertRaises(ValueError): DownloadQueue(self.path)
            self.assertEqual(self.path.read_text(), content)

    def test_clear_finished_keeps_active_and_pending(self):
        ids = self.queue.add(['https://example.org/'+str(i) for i in range(3)], self.job)
        self.queue.begin(); self.queue.update(ids[0], status='failed')
        self.queue.begin(); self.queue.clear_finished()
        self.assertEqual([i['id'] for i in self.queue.items], ids[1:])

    def test_batch_size_and_queue_bound_are_enforced(self):
        with self.assertRaises(ValueError): DownloadQueue.links('\n'.join(['https://example.org']*101))
        self.queue.LIMIT = 1
        with self.assertRaises(ValueError): self.queue.add(['https://example.org/a','https://example.org/b'], self.job)

    def test_playlist_url_does_not_expand_into_unbounded_metadata(self):
        from yt_dlp import YoutubeDL
        from app import worker
        observed=[]
        def extract(ydl,*args,**kwargs):
            observed.append(ydl.params)
            return {'_type':'playlist','entries':[]}
        with patch.object(YoutubeDL,'extract_info',extract):
            with self.assertRaisesRegex(ValueError,'vídeos individuais'):
                worker.execute(dict(self.job,url='https://example.org/playlist'))
        self.assertEqual(observed[0]['extract_flat'],'in_playlist')
        self.assertTrue(observed[0]['lazy_playlist'])

    def test_storage_failure_pauses_controller_instead_of_retry_loop(self):
        from PySide6.QtWidgets import QApplication
        from app.ui import Window
        app=QApplication.instance() or QApplication([])
        with patch.dict(os.environ,DOWNLOADER_DATA=str(Path(self.temp.name)/'state')):
            window=Window()
            try:
                view=window.download_queue
                view.model.add(['https://example.org/a'],self.job)
                view.auto_run=True
                with patch.object(view.model,'begin',side_effect=OSError('disk full')), patch('app.queue_view.QTimer.singleShot') as scheduled:
                    view.kick()
                    self.assertFalse(view.auto_run)
                    # r6 revisão: no permanent pause (there is no button to undo it); a delayed retry instead
                    self.assertFalse(view.user_paused);self.assertGreater(view.retry_after,0)
                    # one delayed retry (about 10 s), never an immediate retry loop
                    self.assertEqual(scheduled.call_count,1);self.assertGreaterEqual(scheduled.call_args.args[0],9000)
                self.assertEqual(view.model.items[0]['status'],'pending')
            finally:window.close()


if __name__ == '__main__': unittest.main()
