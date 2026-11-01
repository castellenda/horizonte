import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
from app.ui import Window
from app.playlists import playlist_summary
from app.playlist_queue import QueueFile
from app import worker


def playlist():
    return playlist_summary({'title': 'Owned playlist', 'entries': [
        {'id': '1', 'url': 'https://example.org/1', 'title': 'One'}, None,
        {'id': '3', 'url': 'https://example.org/3', 'title': 'Three'}]}, 'https://example.org/playlist')


class PlaylistInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.test_root = (Path(__file__).resolve().parents[1] / 'data' / 'playlist-ui-test-temp').resolve()
        self.test_root.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=self.test_root)
        self.environment = patch.dict(os.environ, {'DOWNLOADER_DATA': self.temp.name})
        self.environment.start()
        self.window = Window()
        self.window.destination.setText(str(Path(self.temp.name) / 'downloads'))
        self.window.url.setText('https://example.org/playlist'); self.window.auto_timer.stop()
        self.window.show_playlist(playlist())

    def tearDown(self):
        self.window.process = None
        self.window.close()
        self.environment.stop()
        assert Path(self.temp.name).resolve().parent == self.test_root
        self.temp.cleanup()

    def test_playlist_listing_selection_and_ceiling_controls(self):
        w = self.window
        self.assertEqual(w.playlist_table.rowCount(), 3)
        self.assertEqual(w.selected_playlist_indices(), [1, 3])
        self.assertTrue(w.advanced.isHidden())
        self.assertEqual(w.quality.itemText(1), 'Até 8K — 4320p')
        w.select_playlist_items(False)
        self.assertEqual(w.selected_playlist_indices(), [])
        self.assertFalse(w.download_button.isEnabled())
        w.select_playlist_items(True)
        self.assertEqual(w.selected_playlist_indices(), [1, 3])

    def test_audio_playlist_job_and_final_folder_are_distinct_from_single_file(self):
        w = self.window
        w.kind.setCurrentIndex(w.kind.findData('audio'))
        w.container.setCurrentIndex(w.container.findData('mp3'))
        with patch('app.ui.media_tools'), patch('app.ui.QMessageBox.question', return_value=QMessageBox.StandardButton.Yes), patch.object(w, 'start_job') as start:
            w.download()
        job = start.call_args.args[0]
        self.assertEqual(job['selected'], [1, 3])
        self.assertEqual(job['policy']['kind'], 'audio')
        self.assertEqual(job['action'], 'playlist_download')
        w.handle_event({'event': 'queue_complete', 'verified': 2, 'failed': 0, 'unavailable': 1,
                        'total': 2, 'directory': self.temp.name, 'last_path': None})
        self.assertTrue(w.folder_button.isEnabled())
        with patch('app.ui.QDesktopServices.openUrl', return_value=True) as opened:
            w.open_folder()
        self.assertEqual(opened.call_args.args[0].toLocalFile(), self.temp.name.replace('\\', '/'))

    def test_resume_restores_original_selection_and_policy(self):
        w = self.window
        queue = QueueFile.create(playlist(), [3], {'kind': 'video', 'container': 'mkv', 'height': 720}, self.temp.name)
        with patch('app.ui.media_tools'), patch.object(w, 'start_job') as start:
            w.resume_playlist()
        self.assertEqual(start.call_args.args[0]['manifest'], str(queue.path))
        self.assertEqual(w.selected_playlist_indices(), [3])
        self.assertEqual(w.container.currentData(), 'mkv')
        self.assertEqual(w.quality.currentData(), 720)

    def test_mixed_url_dialog_passes_chosen_scope(self):
        w = self.window
        w.url.setText('https://www.youtube.com/watch?v=abc&list=pl'); w.auto_timer.stop()
        first, second, third = object(), object(), object()
        with patch('app.ui.QMessageBox') as box, patch.object(w, 'start_job') as start:
            box.return_value.addButton.side_effect = [first, second, third]
            box.return_value.clickedButton.return_value = first
            w.analyze()
        self.assertEqual(start.call_args.args[0]['scope'], 'video')

    @__import__('unittest').skipUnless(__import__('sys').platform=='win32','r6: Windows-only (taskkill); POSIX group cancel is covered by tests/test_r5.py')
    def test_cancel_signals_manifest_and_targets_only_worker_tree(self):
        w = self.window
        queue = QueueFile.create(playlist(), [1], {'kind': 'video', 'container': 'mp4', 'height': None}, self.temp.name)
        w.queue_manifest = str(queue.path); w.queue_active = True
        w.process = MagicMock(); w.process.processId.return_value = 987654
        with patch('app.ui.subprocess.run') as kill:
            kill.return_value.returncode = 0
            w.cancel()
        self.assertTrue(queue.cancel_path.exists())
        self.assertEqual(kill.call_args.args[0], ['taskkill', '/PID', '987654', '/T', '/F'])
        self.assertEqual(kill.call_args.kwargs['creationflags'], subprocess.CREATE_NO_WINDOW)


class WorkerDiscoveryTests(unittest.TestCase):
    def test_flat_playlist_discovery_does_not_request_child_metadata(self):
        info = {'_type': 'playlist', 'title': 'P', 'entries': [{'id': 'one', 'url': 'https://example.org/one'}]}
        events = []
        with patch('yt_dlp.YoutubeDL') as ydl, patch('app.worker.emit', lambda event, **value: events.append(dict(event=event, **value))):
            ydl.return_value.__enter__.return_value.extract_info.return_value = info
            worker.execute({'action': 'analyze', 'url': 'https://example.org/playlist', 'scope': 'playlist'})
            self.assertEqual(ydl.call_args.args[0]['extract_flat'], 'in_playlist')
            self.assertFalse(ydl.call_args.args[0]['noplaylist'])
            self.assertEqual(ydl.return_value.__enter__.return_value.extract_info.call_count, 1)
        self.assertEqual(events[-1]['event'], 'playlist')
