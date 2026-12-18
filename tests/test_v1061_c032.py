"""v1.0.6.1 c032 - the background texture (Configurações → Fundo) and the send key: green at the start, grey in the
conversation (green again with a link typed)."""
import os, tempfile, unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name, HORIZON_REDUCE_MOTION='1'); self.env.start()
    def tearDown(self):
        from app import theme
        theme.BACKDROP = False; theme.STYLE = theme.build_style(); self.env.stop(); self.temp.cleanup()
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        def close(): w.process = None; w._closing = True; w.close(); self.app.processEvents()
        self.addCleanup(close)
        return w


class Backdrop(Base):
    def test_five_kinds_in_the_settings_and_dotted_by_default(self):
        from app import backdrop, theme
        self.assertEqual([k for k, _ in backdrop.KINDS], ['pontos', 'liso', 'grao', 'grade', 'estudio'])
        w = self.window(); self.assertEqual(w.backdrop.kind, 'pontos'); self.assertTrue(theme.BACKDROP)   # dotted is the default
        choice = w.settings_panel.backdrop_choice
        self.assertEqual([choice.itemData(i) for i in range(choice.count())], [k for k, _ in backdrop.KINDS]); self.assertEqual(choice.currentData(), 'pontos')

    def test_each_texture_paints_and_is_remembered(self):
        from app import theme
        w = self.window(); w.resize(900, 600); w.show(); self.app.processEvents()
        for kind in ('grao', 'pontos', 'grade', 'estudio'):
            w.backdrop.set_kind(kind); self.assertTrue(theme.BACKDROP)
            self.assertIn('QWidget#shell, QWidget#mainPage { background: transparent; }', theme.STYLE)
            pm = w.backdrop.picture(); self.assertFalse(pm.isNull()); w.grab()
            self.assertEqual(w.store.get('backdrop'), kind)
        w.backdrop.set_kind('liso'); self.assertFalse(theme.BACKDROP)
        self.assertNotIn('QWidget#shell, QWidget#mainPage { background: transparent; }', theme.STYLE)


class InfiniteDots(Base):
    def test_the_dots_cover_the_window_and_follow_the_scrolling(self):
        from app import backdrop
        w = self.window(); w.resize(1000, 700); w.show(); self.app.processEvents()
        w.chat_download.set_dock(True, False); self.app.processEvents()   # the conversation is open (its area visible)
        b = w.backdrop; b.track(); area = w.chat_download.thread
        self.assertIn(id(area.verticalScrollBar()), b.bars)
        b.scrolled(area, 300); self.assertAlmostEqual(b.offset, 300 * backdrop.PARALLAX)   # slower than the content
        first = w.grab().toImage()
        b.scrolled(area, 308); second = w.grab().toImage()
        self.assertNotEqual(first, second)   # the pattern moved
        b.follow_visible(); self.assertEqual(b.offset, area.verticalScrollBar().value() * backdrop.PARALLAX)


class SendKey(Base):
    def test_green_at_the_start_grey_in_the_conversation(self):
        w = self.window(); p = w.chat_download; key = p.composer.send_button
        self.assertTrue(key.green())
        p.set_dock(True, False); self.assertFalse(key.green())
        p.composer.field.setText('https://youtu.be/x'); self.assertTrue(key.green())


if __name__ == '__main__':
    unittest.main()
