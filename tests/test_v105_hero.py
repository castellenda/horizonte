"""v1.0.5: AI-assistant style start of Baixar and Transcrever (centred bar that rises, page fades in)."""
import os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name); self.env.start()
    def tearDown(self): self.env.stop(); self.temp.cleanup()
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        return w


class DownloadStart(Base):
    def test_empty_queue_starts_on_the_centred_bar_and_analyse_reveals_the_page(self):
        w = self.window(); hero = w.download_hero
        self.assertTrue(hero.hero); self.assertTrue(w.preview_card.isHidden()); self.assertTrue(w.download_queue.isHidden())
        self.assertFalse(hero.head_box.isHidden()); self.assertTrue(w.new_download_button.isHidden())
        w.url.setText('nada')
        with patch('app.ui.QMessageBox.warning') as warning: w.analyze()
        warning.assert_called_once(); self.assertTrue(hero.hero)  # an invalid link keeps the start screen
        w.url.setText('https://example.org/video')
        with patch.object(w, 'start_job') as start: w.analyze()
        start.assert_called_once(); self.assertFalse(hero.hero); self.assertFalse(w.preview_card.isHidden()); self.assertFalse(w.download_queue.isHidden())
        self.assertFalse(w.new_download_button.isHidden())
        self.assertEqual(hero.bar.maximumWidth(), 16777215)

    def test_items_in_the_list_skip_the_start_and_new_download_returns_to_it(self):
        w = self.window(); q = w.download_queue
        q.model.add(['https://example.org/a'], q.policy()); q.refresh()
        self.assertFalse(w.download_hero.hero)
        w.new_download(); self.assertTrue(w.download_hero.hero)
        q.refresh(); self.assertTrue(w.download_hero.hero)  # the user asked for it: stays
        self.assertIn('(1)', w.hero_list_button.text()); self.assertFalse(w.hero_list_button.isHidden())
        w.hero_list_button.click(); self.assertFalse(w.download_hero.hero)

    def test_adding_from_anywhere_leaves_the_start(self):
        w = self.window(); q = w.download_queue
        q.add(['https://example.org/b'], q.policy(), start=False)
        self.assertFalse(w.download_hero.hero); self.assertFalse(q.isHidden())


class TranscriptionStart(Base):
    def test_start_screen_forwards_the_link_and_the_work_area_appears(self):
        w = self.window(); p = w.transcription_page
        self.assertTrue(p.hero.hero); self.assertTrue(p.work_area.isHidden())
        p.hero_url.setText('https://www.youtube.com/watch?v=dQw4w9WgXcQ')
        with patch.object(p, 'start') as start:
            p.hero_go.click()
        start.assert_called_once_with('analyze'); self.assertEqual(p.url.text(), 'https://www.youtube.com/watch?v=dQw4w9WgXcQ')
        from app.transcription_hero import leave
        leave(p, animate=False)
        self.assertFalse(p.hero.hero); self.assertFalse(p.work_area.isHidden()); self.assertTrue(p.hero_bar.isHidden())
        self.assertFalse(p.new_button.isHidden())
        p.new_button.click(); self.assertTrue(p.hero.hero); self.assertEqual(p.hero_url.text(), '')

    def test_file_mode_uses_the_page_file_chooser(self):
        w = self.window(); p = w.transcription_page
        p.hero_source.setCurrentIndex(1); self.assertTrue(p.hero_url.isHidden())
        with patch.object(p, 'choose_file') as choose: p.hero_go.click()
        choose.assert_called_once(); self.assertEqual(p.source.currentData(), 'local')


if __name__ == '__main__':
    unittest.main()
