"""v1.0.6.1 c035 - the corrections from the 29/11 video (canvas "Correções do vídeo (c035)", option A for the clip card)."""
import os, tempfile, unittest
from unittest.mock import MagicMock, patch

from PySide6.QtWidgets import QApplication


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name, HORIZON_REDUCE_MOTION='1'); self.env.start()
    def tearDown(self): self.env.stop(); self.temp.cleanup()
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        def close(): w.process = None; w._closing = True; w.close(); self.app.processEvents()
        self.addCleanup(close)
        return w


class TopAndDownload(Base):
    def test_the_refero_tab_rail(self):
        from app import topbar
        self.assertTrue(topbar.REFERO_NAV)
        w = self.window(); sw = w.topbar.switcher
        self.assertEqual(sw.height(), topbar.R_TAB_H + 2 * topbar.R_PAD)
        self.assertLess(sw.width(), 4 * topbar.TAB_W)   # smaller than the old rail
        widths = [t.width() for t in sw.tabs.values()]; self.assertNotEqual(len(set(widths)), 1)   # as wide as their names
        sw.select('history', animate=False); self.assertEqual((sw.pill_x, sw.pill_w), sw.slots['history'])
        sw.grab()

    def test_options_card_columns_trecho_and_no_manual_format(self):
        w = self.window(); p = w.chat_download
        self.assertEqual([b.text() for b in p.part_segments.buttons], ['Inteiro', 'Trecho'])
        self.assertTrue(p.manual_link.isHidden())
        self.assertEqual(p.quality_button.height(), p.format_button.height())
        self.assertEqual(p.start_button.width(), p.queue_button.width())

    def test_the_quality_button_follows_the_best_label(self):
        from PySide6.QtWidgets import QComboBox
        from app.chat_widgets import ComboMenuButton
        combo = QComboBox(); combo.addItem('Melhor disponível'); b = ComboMenuButton(combo)
        combo.setItemText(0, '1080p'); self.assertEqual(b.text(), '1080p')

    def test_menu_pill_keeps_room_on_both_sides(self):
        from app.chat_widgets import MenuPill
        b = MenuPill(); b.setText('Máxima · 1280×720'); hint = b.sizeHint().width()
        self.assertGreaterEqual(hint, b.fontMetrics().horizontalAdvance('Máxima · 1280×720') + MenuPill.SIDE + 20)
        b.resize(hint, 32); b.grab()


class Transcription(Base):
    def page(self):
        w = self.window(); w.navigate('transcribe'); p = w.transcription_page
        p.start = lambda *a, **k: None
        return w, p

    def test_search_card_keeps_only_speakers_and_timecodes(self):
        w, p = self.page()
        self.assertFalse(p.toolbox.cards['search'].content.isAncestorOf(p.copy_button))
        self.assertTrue(p.chat_parked.isAncestorOf(p.copy_button)); self.assertTrue(p.chat_parked.isHidden())
        self.assertTrue(p.chat_parked.isAncestorOf(p.copy_options))   # c036: Locutores/Timecodes left the search too
        if hasattr(p, 'replace_row'): self.assertTrue(p.chat_parked.isAncestorOf(p.replace_row))

    def test_clip_card_is_option_a(self):
        w, p = self.page()
        self.assertTrue(p.clip_box.isAncestorOf(p.clip_strip)); self.assertTrue(p.clip_title.isHidden())
        self.assertTrue(p.clip_pair.isAncestorOf(p.clip_action)); self.assertTrue(p.clip_pair.isAncestorOf(p.clip_enqueue))
        p.project = {'document': {'metadata': {'duration': 30}}, 'source': {}}
        p.clip_start.setText('00:00:16'); p.clip_end.setText('00:00:27'); self.assertEqual(p.clip_length.text(), '11 s')
        a, b, total = p.clip_strip.span(); self.assertAlmostEqual(a, 16 / 30); self.assertAlmostEqual(b, 27 / 30); self.assertEqual(total, 30)
        p.clip_strip.resize(240, 34); p.clip_strip.grab()
        self.assertTrue(callable(p.clip_fly))

    def test_quiet_corner_and_animated_look(self):
        from app import transcription_toolbox as tb
        self.assertTrue(tb.QUIET_CORNER)
        w, p = self.page(); box = p.toolbox; card = box.cards['trecho']
        self.assertTrue(card.handle.isHidden()); self.assertEqual(card.corner.objectName(), 'toolCornerQuiet')
        box.set_look('panels'); self.assertEqual(box.geo, tb.LOOKS['panels'])
        box.set_look('cards'); self.assertEqual(box.geo, tb.LOOKS['cards'])

    def test_flight_to_the_queue_runs(self):
        from PySide6.QtTest import QTest
        from app import clip_card
        w = self.window(); w.resize(1000, 700); w.show(); self.app.processEvents()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            clip_card.fly_to_queue(w, w.topbar.queue_pill, '⤓ 00:16–00:27')   # c045: the pen is hidden
            QTest.qWait(120); chips = w.centralWidget().findChildren(clip_card.FlyChip); self.assertTrue(chips)
            QTest.qWait(1400); self.assertFalse([c for c in w.centralWidget().findChildren(clip_card.FlyChip) if c.isVisible()])


class Wave(Base):
    def test_slower_and_pause_stops_it(self):
        import time
        from app.review_player import Waveform
        wave = Waveform(); wave.resize(400, 50); wave.show(); wave.peaks = [.5] * 600; wave.seconds = 120.0
        self.assertAlmostEqual(wave.step() * 600 / 120.0, Waveform.SLOW)   # 10 px per second on a long clip
        wave.seconds = 8.0; self.assertLessEqual(wave.step() * 600 / 8.0, 40.0)   # a short clip nearly fits
        playing = [True]; wave.is_playing = lambda: playing[0]
        wave.follow(.2, True, .01); time.sleep(.03); wave.glide_step(); moved = wave.shown
        playing[0] = False; wave.glide_step(); self.assertFalse(wave.glide.isActive()); self.assertEqual(wave.shown, wave.position)
        wave.grab()


class Backgrounds(Base):
    def test_dotted_first_and_smaller_grid(self):
        from app import backdrop
        self.assertEqual(backdrop.KINDS[0][0], 'pontos'); self.assertEqual(backdrop.DEFAULT, 'pontos')
        w = self.window(); b = w.backdrop; b.kind = 'grade'; tile = b.pattern(1.0); self.assertEqual((tile.width(), tile.height()), (48, 48))


if __name__ == '__main__':
    unittest.main()
