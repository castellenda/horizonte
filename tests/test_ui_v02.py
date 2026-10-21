import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_QPA_FONTDIR'] = str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'Fonts')
from PySide6.QtWidgets import QApplication, QMessageBox
from app.ui import Window
from test_v02 import source


class CleanInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.environment = patch.dict(os.environ, {'DOWNLOADER_DATA': self.temp.name})
        self.environment.start()
        self.window = Window()
        self.window.url.setText('https://example.org/owned')
        self.window.auto_timer.stop()
        self.window.catalog_url = self.window.url.text()
        self.window.catalog = source()
        self.window.destination.setText(self.temp.name)
        self.window.rebuild_qualities()

    def tearDown(self):
        self.window.close()
        self.environment.stop()
        self.temp.cleanup()

    def test_default_is_automatic_with_panels_closed_and_unique_resolutions(self):
        w = self.window
        self.assertTrue(w.advanced.content.isHidden())
        self.assertTrue(w.operation_details.content.isHidden())
        self.assertFalse(w.manual.isChecked())
        self.assertEqual([w.quality.itemData(i) for i in range(w.quality.count())], [None, 1080, 720])
        self.assertEqual(w.table.rowCount(), len(w.catalog['formats']))
        self.assertTrue(w.download_button.isEnabled())
        import json
        version=json.loads((Path(__file__).resolve().parents[1]/'companion/extension/manifest.json').read_text(encoding='utf-8'))['version']
        self.assertEqual(w.windowTitle(), f'Horizonte Downloader {version} — candidata de teste')

    def test_simple_choice_starts_best_exact_plan_without_touching_advanced_table(self):
        w = self.window
        w.quality.setCurrentIndex(w.quality.findData(1080))
        with patch('app.ui.media_tools'), patch.object(w, 'start_job') as start:
            w.download()
        self.assertEqual(start.call_args.args[0]['plan']['format'], '1080best+aac')

    def test_manual_selection_preserved_until_simple_controls_change(self):
        w = self.window
        w.advanced.set_open(True); w.manual.setChecked(True)
        row = next(i for i, f in enumerate(w.rows) if f['format_id'] == '1080large')
        w.table.selectRow(row)
        self.assertEqual(w.selected_download()[1]['format'], '1080large+aac')
        w.advanced.set_open(False)
        self.assertTrue(w.manual.isChecked())
        self.assertIn('manual', w.selection_summary.text())
        w.quality.setCurrentIndex(w.quality.findData(720))
        self.assertFalse(w.manual.isChecked())
        self.assertEqual(w.selected_download()[1]['format'], '720+aac')

    def test_completed_remux_path_drives_both_open_actions_and_missing_file_handling(self):
        w = self.window
        file = Path(self.temp.name) / 'Final convertido, áudio.mkv'; file.write_bytes(b'fixture')
        w.handle_event({'event': 'complete', 'path': str(file), 'title': 'Owned', 'verification':
            {'bytes': 7, 'decoded_without_errors': True, 'video': ['h264'], 'audio': ['aac']}})
        self.assertEqual(w.stage.text(), 'Download concluído!')
        self.assertTrue(w.open_button.isEnabled()); self.assertTrue(w.folder_button.isEnabled())
        self.assertTrue(w.operation_details.content.isHidden())
        with patch('app.ui.QDesktopServices.openUrl', return_value=True) as opened:
            w.open_file()
            self.assertEqual(opened.call_args.args[0].toLocalFile(), str(file).replace('\\', '/'))
        with patch('app.ui.reveal_file') as revealed:
            w.open_folder(); revealed.assert_called_once_with(str(file))
        file.unlink()
        with patch('app.ui.QMessageBox.warning') as warning:
            w.open_folder(); self.assertTrue(warning.called)
        self.assertFalse(w.open_button.isEnabled()); self.assertFalse(w.folder_button.isEnabled())

    def test_progress_and_errors_are_plain_text_with_details_hidden(self):
        w = self.window
        w.handle_event({'event': 'progress', 'downloaded': 50, 'total': 100, 'speed': 10, 'eta': 5,
                        'percent': 50, 'overall_downloaded': 50, 'overall_total': 100, 'overall_eta': 5})
        self.assertIn('50%', w.metrics.text())
        self.assertNotIn('{', w.stage.text() + w.metrics.text())
        w.handle_event({'event': 'error', 'message': 'Network failed', 'detail': 'Traceback fixture'})
        self.assertNotIn('Traceback', w.stage.text())
        self.assertIn('Traceback', w.log.toPlainText())
        self.assertTrue(w.operation_details.content.isHidden())
