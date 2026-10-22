"""Queue presentation integration: reuse existing plans and playlist manifests."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from app.ui import Window
from app.download_queue import DownloadQueue
from test_v02 import source


class UnifiedQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,DOWNLOADER_DATA=self.temp.name)
        self.env.start();self.window=Window();self.queue=self.window.download_queue
        self.window.destination.setText(str(Path(self.temp.name)/'exports'))

    def tearDown(self):
        self.queue.auto_run=False;self.queue.active_id=None
        self.window._closing=True;self.window.close();self.app.processEvents()
        self.env.stop();self.temp.cleanup()

    def test_entry_does_not_auto_analyze_and_raw_links_reuse_existing_plan(self):
        w=self.window;q=self.queue
        with patch.object(w,'start_job') as start:
            w.url.setText('https://example.org/video')
            self.assertFalse(w.auto_timer.isActive())
            w.add_url_button.click();q.kick()
            self.assertEqual(start.call_args.args[0]['action'],'analyze')
            self.assertFalse(w.url.text())
            q.observe(dict(event='catalog',catalog=source()))
            q.worker_finished(0,False);self.app.processEvents()
            self.assertEqual(start.call_args.args[0]['action'],'download')
            self.assertIn('plan',start.call_args.args[0])
            self.assertIsNone(w.catalog) # Background metadata must not change preferences.

    def test_playlist_group_uses_existing_engine_and_keeps_only_available_entries(self):
        w=self.window;q=self.queue
        playlist=dict(title='Owned playlist',url='https://example.org/playlist',items=[
            dict(index=1,available=True),dict(index=2,available=False),dict(index=3,available=True)])
        with patch.object(w,'start_job') as start:
            w.url.setText(playlist['url']);q.add_current();q.kick()
            q.observe(dict(event='playlist',playlist=playlist));q.worker_finished(0,False)
            self.app.processEvents();job=start.call_args.args[0]
            self.assertEqual(job['action'],'playlist_download')
            self.assertEqual(job['selected'],[1,3])
            self.assertEqual(len(q.model.items),1)
            q.observe(dict(event='queue_complete',failed=1,directory=self.temp.name))
            q.auto_run=False;q.worker_finished(0,False)
            self.assertEqual(q.model.items[0]['status'],'failed')

    def test_recovered_playlist_continues_manifest_instead_of_new_discovery(self):
        q=self.queue
        identity=q.model.add(['https://example.org/p'],q.policy())[0]
        q.model.update(identity,manifest=str(Path(self.temp.name)/'saved-playlist.json'))
        with patch.object(self.window,'start_job') as start:
            q.auto_run=True;q.kick()
            self.assertEqual(start.call_args.args[0],dict(action='playlist_download',manifest=str(Path(self.temp.name)/'saved-playlist.json')))

    def test_main_entry_while_downloading_snapshots_new_preferences(self):
        w=self.window;q=self.queue
        first=q.model.add(['https://example.org/one'],q.policy())[0]
        q.model.begin();q.active_id=first
        with patch.object(w,'busy',return_value=True):
            w.set_busy(True)
            self.assertTrue(w.url.isEnabled());self.assertTrue(w.kind.isEnabled())
            w.download_workspace.defaults.height.setCurrentIndex(w.download_workspace.defaults.height.findData(720))
            w.url.setText('https://example.org/two');q.add_current()
        self.assertEqual(len(q.model.items),2)
        self.assertIsNone(q.model.items[0]['job']['height'])
        self.assertEqual(q.model.items[1]['job']['height'],720)
        q.row_action(q.model.items[1]['id'])
        self.assertEqual(len(q.model.items),1)

    def test_batch_scopes_are_saved_atomically(self):
        q=self.queue
        urls=['https://example.org/a','https://example.org/b']
        with patch('app.download_queue.os.replace',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):q.model.add(urls,q.policy(),scopes=['video','playlist'])
        self.assertFalse(q.model.items)
        q.model.add(urls,q.policy(),scopes=['video','playlist'])
        restored=DownloadQueue(q.model.path)
        self.assertEqual([item['job']['scope'] for item in restored.items],['video','playlist'])

    def test_clipboard_entry_routes_single_and_multiple_links(self):
        w=self.window;q=self.queue;q.user_paused=True
        self.app.clipboard().setText('https://example.org/single');w.paste_button.click()
        self.assertEqual(w.url.text(),'https://example.org/single')
        self.app.clipboard().setText('https://example.org/one\nhttps://example.org/two');w.paste_button.click()
        self.assertIs(q.input,w.url)
        self.assertEqual(len(q.input.toPlainText().splitlines()),2)
        w.add_url_button.click()
        self.assertEqual(len(q.model.items),2)
        self.assertFalse(q.batch.toggle.isChecked())

    def test_optional_playlist_selection_is_snapshotted(self):
        from test_playlist_ui import playlist
        from PySide6.QtCore import Qt
        w=self.window;q=self.queue;q.user_paused=True
        w.url.setText('https://example.org/playlist');w.show_playlist(playlist())
        w.playlist_table.item(0,0).setCheckState(Qt.CheckState.Unchecked)
        w.download_workspace.add_analyzed()
        job=q.model.items[0]['job']
        self.assertEqual(job['action'],'playlist_download')
        self.assertEqual(job['selected'],[3])
        w.select_playlist_items(False)
        self.assertEqual(job['selected'],[3])

    def test_filters_keep_ids_and_progress_bound_to_the_correct_rows(self):
        q=self.queue
        ids=q.model.add(['https://example.org/'+str(i) for i in range(3)],q.policy())
        q.model.update(ids[0],status='running',percent=20);q.active_id=ids[0];q.phase='downloading'
        q.model.update(ids[2],status='completed');q.refresh()
        q.set_filter('completed')
        self.assertEqual(q.table.rowCount(),1);self.assertEqual(q.selected_id(),None)
        self.assertEqual(q.table.item(0,0).data(256),ids[2])
        q.model.get(ids[0])['percent']=44;q.update_progress() # Active row is hidden.
        q.set_filter('active')
        self.assertEqual(q.table.rowCount(),2)
        self.assertEqual(q.active_bar.value(),44)
        q.row_checks[ids[1]].setChecked(True);q.remove_selected()
        self.assertIsNone(q.model.get(ids[1]));self.assertIsNotNone(q.model.get(ids[2]))
        self.assertEqual(q.active_id,ids[0])

    def test_filters_keep_global_counts_and_actions_across_languages(self):
        q=self.queue
        ids=q.model.add(['https://example.org/'+str(i) for i in range(3)],q.policy(),title='Configurações')
        q.model.update(ids[1],status='completed');q.model.update(ids[2],status='failed')
        q.set_filter('active')
        self.assertIn('(3)',q.heading.text());self.assertEqual(q.table.rowCount(),1)
        self.assertFalse(q.clear_button.isHidden())
        self.window.interface_language.setCurrentIndex(self.window.interface_language.findData('en'))
        self.assertEqual(q.filter,'active');self.assertIn('1 completed',q.summary.text())
        self.assertEqual(q.table.item(0,0).text(),'Configurações')
        q.clear_button.click()
        self.assertEqual([item['id'] for item in q.model.items],[ids[0],ids[2]]) # Only completed records are cleared.

    def test_transcription_percent_labels_follow_unknown_and_known_progress(self):
        p=self.window.transcription_page
        p.handle_event(dict(event='audio_progress',percent=None,downloaded=2048))
        self.assertEqual(p.audio_percent.text(),'—')
        p.handle_event(dict(event='audio_progress',percent=47,downloaded=2048))
        self.assertEqual(p.audio_percent.text(),'47%')
        p.handle_event(dict(event='transcription_progress',percent=63,eta=1))
        self.assertEqual(p.audio_percent.text(),'100%');self.assertEqual(p.transcription_percent.text(),'63%')
