"""v1.0.6.1 c034 - the "Refero" look (canvas, approved 29/11): flat keys and panels, your message as a grey balloon
with a thin green crescent and a green tag, Horizon's reply in the Limpa balloon, a short grey line for the resting
box, a soft floor instead of the heavy shadow, dimmer dots, the side spring entry and the centred waveform."""
import os, tempfile, unittest
from unittest.mock import patch

from PySide6.QtCore import QRect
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


class Look(Base):
    def test_flat_keys_and_the_green_tag(self):
        from app import theme
        self.assertTrue(theme.REFERO)
        if theme.mode() == 'dark':
            style = theme.build_style()
            self.assertIn('background: #26272B', style); self.assertIn('background: #18191C', style)
            self.assertIn('QLabel#bubbleBadge { background: rgba(61,220,151,31)', style)

    def test_bubble_has_no_tail_and_a_short_link(self):
        from app.chat_widgets import Bubble, short_link
        self.assertEqual(short_link('https://www.youtube.com/watch?v=abc'), 'youtube.com/watch?v=abc')
        self.assertEqual(short_link('x.com/p/1'), 'x.com/p/1')
        b = Bubble(); b.set_link('YouTube', 'https://www.youtube.com/watch?v=dAHVN6CLZg4&list=RDdAHVN6CLZg4')
        self.assertFalse(b.text.text().startswith('https://')); self.assertEqual(b.text.toolTip()[:8], 'https://')
        m = b.layout().contentsMargins(); self.assertEqual((m.left(), m.right()), (12, 16 + b.TAIL))   # c043 (02/12): the user asked for the tail back, bottom right
        b.resize(300, 36); b.grab()   # paints (grey balloon + crescent)


class RestingBox(Base):
    def test_the_box_rests_as_a_short_line_and_the_floor_follows_the_dock(self):
        from app import chat_widgets
        self.assertTrue(chat_widgets.LINE_REST)
        w = self.window(); w.resize(1000, 700); w.show(); self.app.processEvents()
        page = w.chat_download; rester = page.rester
        line = rester.pill(QRect(100, 600, 684, 58)); self.assertEqual((line.width(), line.height()), (120, 5))
        self.assertLessEqual(abs(line.center().x() - QRect(100, 600, 684, 58).center().x()), 1)
        shadow = getattr(page.composer, 'shadow', None)
        self.assertTrue(shadow is None or shadow.isHidden())   # start screen: no floor
        page.set_dock(True, False); self.app.processEvents(); page.composer.follow_shadow()
        shadow = page.composer.shadow; self.assertTrue(shadow.isVisible())
        self.assertEqual(shadow.geometry().bottom(), page.height() - 1); self.assertEqual(shadow.width(), page.width())
        page.composer.set_rest(1.0); page.composer.grab()


class Spring(Base):
    def test_the_side_spring_lands_in_place(self):
        from app.chat_widgets import spring_offset, SPRING_ENTRY, MOTIONS
        self.assertTrue(SPRING_ENTRY); self.assertIn('spring_in', MOTIONS); self.assertIn('spring_out', MOTIONS)
        self.assertEqual(spring_offset(0, 36), 36); self.assertAlmostEqual(spring_offset(.7, 36), -2)
        self.assertAlmostEqual(spring_offset(1, 36), 0); self.assertAlmostEqual(spring_offset(.7, -24), 2)

    def test_the_spring_really_runs_with_motion_on(self):
        from PySide6.QtWidgets import QLabel, QWidget, QVBoxLayout
        from PySide6.QtTest import QTest
        from app.chat_widgets import Block
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            host = QWidget(); box = QVBoxLayout(host); host.resize(400, 200)
            blocks = [Block(QLabel('mensagem')), Block(QLabel('resposta'))]
            for b in blocks: box.addWidget(b)
            host.show(); self.app.processEvents()
            blocks[0].appear(0, kind='spring_in'); blocks[1].appear(0, kind='spring_out')
            QTest.qWait(150); self.assertTrue(any(b.ghost is not None and b.ghost.isVisible() for b in blocks))
            QTest.qWait(900)
            for b in blocks: self.assertTrue(b.content().isVisible()); self.assertIsNone(b.run)
            host.close()


class CentredWave(Base):
    def test_the_wave_glides_between_reports_and_holds_when_paused(self):
        import time
        from app.review_player import Waveform
        wave = Waveform(); wave.resize(400, 50); wave.show(); wave.peaks = [.5] * 600
        self.assertTrue(wave.CENTRED)
        wave.follow(.2, True, .1); self.assertTrue(wave.glide.isActive())
        time.sleep(.05); wave.glide_step(); self.assertGreater(wave.shown, 0.0)
        wave.follow(.3, False, .1); self.assertFalse(wave.glide.isActive()); self.assertAlmostEqual(wave.shown, .3)
        wave.grab()


if __name__ == '__main__':
    unittest.main()
