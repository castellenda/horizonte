"""Offline regressions for URL revisions, images and queue extraction phases."""
import os
import tempfile
import unittest
from unittest.mock import Mock, patch
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication
from app.ui import Window
from app.download_queue import DownloadQueue
from app.i18n import set_locale
from test_v02 import source

A = 'https://vimeo.com/826026805'
B = 'https://example.invalid/new'


class PreviewLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name)
        self.env.start()
        self.w = Window()
        self.q = self.w.download_queue
        self.q.user_paused = True

    def tearDown(self):
        self.q.auto_run = False; self.q.active_id = None
        self.w._closing = True; self.w.close(); self.app.processEvents()
        self.env.stop(); self.temp.cleanup()

    def analyzed(self):
        self.w.url.setText(A)
        self.w.catalog = source(); self.w.catalog_url = A
        self.w.update_preview()

    def arm_analysis(self):
        self.w.pending_url = self.w.url.text().strip()
        self.w.analysis_revision = self.w.url_revision
        self.w.active_job = dict(action='analyze', url=self.w.pending_url)
        self.w.reset_preview('loading')

    def test_url_change_clears_all_old_metadata_and_thumbnail(self):
        self.analyzed()
        self.w.thumbnail.set_image(QPixmap(10,10))
        self.w.url.setText(B)
        self.assertIsNone(self.w.catalog); self.assertIsNone(self.w.catalog_url)
        self.assertIsNone(self.w.playlist)
        self.assertTrue(self.w.thumbnail.image.isNull())
        self.assertEqual(self.w.thumbnail.duration, '')
        self.assertEqual(self.w.preview_state, 'pending')
        self.assertFalse(self.w.title.toolTip()); self.assertFalse(self.w.author.text())
        self.assertFalse(self.w.download_button.isEnabled())
        self.assertTrue(self.w.platform.isHidden()); self.assertTrue(self.w.details.isHidden())

    def test_delayed_image_cannot_restore_previous_preview(self):
        self.w.url.setText(A)
        callbacks = []
        with patch.object(self.w.thumbnails, 'load', side_effect=lambda url, callback: callbacks.append(callback)):
            self.w.display_preview(dict(title='Old title', thumbnail='https://example.invalid/image'), A)
        self.w.url.setText(B)
        callbacks[0](QPixmap(10,10))
        self.assertTrue(self.w.thumbnail.image.isNull())
        self.assertNotEqual(self.w.title.text(), 'Old title')

    def test_failed_analysis_has_no_previous_preview(self):
        self.analyzed(); self.w.url.setText(B); self.arm_analysis()
        self.assertEqual(self.w.preview_state, 'loading')
        self.w.handle_event(dict(event='error', message='Vimeo client failure'))
        self.assertEqual(self.w.preview_state, 'error')
        self.assertEqual(self.w.operation_state, 'error')
        self.assertIsNone(self.w.catalog); self.assertTrue(self.w.thumbnail.image.isNull())
        self.assertFalse(self.w.download_button.isEnabled())

    def test_delayed_catalog_playlist_and_error_are_discarded_after_a_b_a(self):
        self.w.url.setText(A); self.arm_analysis()
        self.w.url.setText(B); self.w.url.setText(A)
        for event in (dict(event='catalog', catalog=source()),
                      dict(event='playlist', playlist=dict(title='Stale playlist')),
                      dict(event='error', message='Stale error')):
            self.w.handle_event(event)
        self.assertIsNone(self.w.catalog); self.assertIsNone(self.w.playlist)
        self.assertEqual(self.w.preview_state, 'pending')
        self.assertNotEqual(self.w.operation_state, 'error')

    def test_matching_new_analysis_is_accepted(self):
        self.w.url.setText(B); self.arm_analysis()
        self.w.handle_event(dict(event='catalog', catalog=source()))
        self.assertEqual(self.w.catalog_url, B)
        self.assertEqual(self.w.preview_state, 'ready')

    def test_worker_exit_without_result_clears_loading_state(self):
        self.w.url.setText(B); self.arm_analysis(); self.w.process = Mock()
        with patch.object(self.w, 'read_output'), patch.object(self.q, 'worker_finished'):
            self.w.finished(1)
        self.assertEqual(self.w.preview_state, 'error')
        self.assertEqual(self.w.operation_state, 'error')

    def test_queue_removal_clears_old_error_without_deleting_records_elsewhere(self):
        ids=self.q.model.add([A],self.q.policy())
        self.q.model.update(ids[0],status='failed',error='Old failure')
        self.q.refresh();self.q.selected_ids=set(ids)
        self.w.operation_state='error';self.w.stage.setText('Old failure');self.q.error('Old failure')
        self.q.remove_selected()
        self.assertEqual(self.w.operation_state,'idle')
        self.assertNotIn('Old failure',self.w.stage.text())
        self.assertTrue(self.q.notice.isHidden());self.assertFalse(self.q.model.items)

    def test_no_resume_button_without_pending_playlist_after_busy_cycle(self):
        with patch('app.ui.QueueFile.latest_pending',return_value=None):
            self.w.set_busy(False)
            self.assertTrue(self.w.resume_button.isHidden())
            self.assertFalse(self.w.resume_button.isEnabled())
            self.assertFalse(self.w.resume_button.toolTip())

    def test_cancelled_playlist_with_all_items_verified_is_not_resumable(self):
        from pathlib import Path
        directory=Path(self.temp.name)/'playlist-queues';directory.mkdir()
        (directory/'fixture.json').write_text('{}',encoding='utf-8')
        queue=Mock();queue.state=dict(status='cancelled',items=[dict(status='verified')])
        with patch('app.ui.QueueFile.load',return_value=queue):
            self.w.set_busy(False)
            self.assertTrue(self.w.resume_button.isHidden())
            self.assertFalse(self.w.resume_button.isEnabled())

    def test_adding_new_item_clears_old_operation_error(self):
        self.w.operation_state='error';self.w.stage.setText('Old failure');self.q.error('Old failure')
        self.q.add([A],self.q.policy())
        self.assertEqual(self.w.operation_state,'idle')
        self.assertTrue(self.q.notice.isHidden())

    def test_stale_worker_exit_preserves_pending_new_url(self):
        self.w.url.setText(A); self.arm_analysis(); self.w.process = Mock()
        self.w.url.setText(B)
        with patch.object(self.w, 'read_output'), patch.object(self.q, 'worker_finished'):
            self.w.finished(1)
        self.assertEqual(self.w.preview_state, 'pending')
        self.assertEqual(self.w.operation_state, 'idle')

    def test_queue_analysis_failure_persists_without_starting_download(self):
        ids = self.q.model.add([A], self.q.policy())
        self.q.model.begin(); self.q.active_id = ids[0]; self.q.phase = 'analyzing'
        self.q.refresh()
        self.assertEqual(self.q.status_text(self.q.model.get(ids[0])), 'Analisando…')
        self.assertIn('0 baixando', self.q.summary.text())
        self.q.observe(dict(event='error', message='web client login required'))
        with patch.object(self.w, 'start_job') as start, patch.object(self.q, 'schedule'):
            self.q.worker_finished(1, False)
        start.assert_not_called()
        item = DownloadQueue(self.q.model.path).get(ids[0])
        self.assertEqual(item['status'], 'failed')
        self.assertEqual(item['error_phase'], 'analyzing')
        self.assertEqual(self.q.status_text(item), 'Falha na análise')
        self.assertIsNone(item['path'])
        for language, text in (('en', 'Analysis failed'), ('es', 'Error de análisis'), ('de', 'Analyse fehlgeschlagen')):
            set_locale(language)
            self.assertEqual(self.q.status_text(item), text)
        set_locale('pt_BR')

    def test_queue_preparation_becomes_downloading_only_after_transfer_event(self):
        ids = self.q.model.add([A], self.q.policy())
        self.q.model.begin(); self.q.active_id = ids[0]; self.q.phase = 'prepared'
        with patch.object(self.w, 'start_job'):
            self.q.start_prepared(ids[0], dict(action='download'))
        self.assertEqual(self.q.phase, 'starting')
        self.assertEqual(self.q.status_text(self.q.model.get(ids[0])), 'Preparando download…')
        self.q.observe(dict(event='progress', percent=1, total=100, downloaded=1))
        self.assertEqual(self.q.phase, 'downloading')
        self.assertEqual(self.q.status_text(self.q.model.get(ids[0])), 'Baixando')

    def test_edit_during_queue_does_not_discard_its_analysis(self):
        ids = self.q.model.add([A], self.q.policy())
        self.q.model.begin(); self.q.active_id = ids[0]; self.q.phase = 'analyzing'
        self.w.active_job = dict(action='analyze', url=A)
        self.w.url.setText(B)
        self.w.handle_event(dict(event='catalog', catalog=source()))
        self.assertIsNotNone(self.q.analysis)
        self.assertIsNone(self.w.catalog)
