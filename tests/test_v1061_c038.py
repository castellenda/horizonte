"""v1.0.6.1 c038 - canvas "Fim da transcrição → ferramenta → voltar" and "Pulos (parte 2)" (approved 01/12).

The jumps of the 01/12 video: the conversation changing width at the end of a transcription, the loading card
folding and a new card appearing, the box and the conversation crossing half see-through, the clip editor and the
player picture squashed or appearing in one frame, and dry page changes."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QVBoxLayout, QWidget

import tests.test_v1061_c036 as c036

APP = Path(__file__).resolve().parent.parent / 'app'


def wait(ms):
    from PySide6.QtTest import QTest
    QTest.qWait(ms)


class Swing(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def card(self):
        host = QWidget(); box = QVBoxLayout(host)
        top = QLabel('top'); part = QFrame(); part.setFixedWidth(240); QVBoxLayout(part).addWidget(QLabel('editor'))
        part.layout().addWidget(QLabel('second line')); bottom = QLabel('buttons')
        for widget in (top, part, bottom): box.addWidget(widget)
        host.resize(320, 260); host.show(); self.app.processEvents(); return host, part, bottom

    def test_opens_and_closes_without_squashing(self):
        from app.chat_widgets import swing
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            host, part, bottom = self.card(); natural = part.sizeHint().height(); part.hide(); self.app.processEvents()
            heights = []; swing(part, True)
            for _ in range(8): wait(40); heights.append(part.height() if part.isVisible() else -1)
            wait(400); self.assertTrue(part.isVisible()); self.assertGreaterEqual(part.height(), natural)   # (the test layout may give it more room)
            # while it moves the real widget is out (a picture at its natural size stands in) - never a squeezed editor
            self.assertTrue(all(h == -1 or h >= natural for h in heights), heights)
            self.assertEqual(host.layout().count(), 3)   # the temporary space is gone
            swing(part, False); wait(500); self.assertTrue(part.isHidden()); self.assertEqual(host.layout().count(), 3)
            host.close()

    def test_calm_is_immediate(self):
        from app.chat_widgets import swing
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='1'):
            host, part, bottom = self.card(); swing(part, False); self.assertTrue(part.isHidden())
            swing(part, True); self.assertFalse(part.isHidden()); host.close()

    def test_page_swap_is_opaque_and_short(self):
        from PySide6.QtGui import QPixmap, QColor
        from app.chat_widgets import PageSwap
        from app import motion as M
        host = QWidget(); host.resize(200, 120); host.show()
        old = QPixmap(200, 120); old.fill(QColor('#101113')); new = QPixmap(200, 120); new.fill(QColor('#202124'))
        swap = PageSwap(host, host.rect(), old, new); self.assertEqual(swap.floor.name(), '#101113')
        image = swap.grab().toImage(); self.assertEqual(image.pixelColor(5, 5).alpha(), 255)   # never see-through
        self.assertLessEqual(M.QUICK + M.FAST - M.STAGGER, 400); host.close()


class Transcription(c036.Base):
    def page(self):
        w = self.window(); w.navigate('transcribe'); return w, w.transcription_page

    def test_one_width_from_start_to_end(self):
        from app import transcription_chat as tc
        w, p = self.page(); wide = p.chat.cap
        with patch.object(p, 'start', lambda *a, **k: None): tc.begin(p, 'url', 'https://www.youtube.com/watch?v=abc')
        self.assertEqual(p.chat.cap, wide)
        source = (APP / 'transcription_chat.py').read_text(encoding='utf-8')
        begin = source[source.index('def begin('):source.index('def failed(')]
        self.assertNotIn('set_wide(False)', begin)

    def test_loading_card_turns_into_the_result(self):
        w, p = self.page(); w.resize(1100, 800); w.show(); self.app.processEvents()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            p.chat.begin('url', 'x'); p.chat.result.appear(0); wait(500)
            p.chat_stages.appear(0); wait(500); self.assertTrue(p.chat_stages.isVisible())
            p.chat_stages.morph_into(p.chat_review); wait(120)
            self.assertFalse(p.chat_stages.isVisible()); self.assertTrue(p.chat_review.isVisible())
            wait(500); self.assertTrue(p.chat_done.isVisible()); self.assertTrue(p.chat_review.shown)

    def test_card_grows_into_the_box_and_back(self):
        from app import transcription_chat as tc
        w, p = self.page(); w.resize(1100, 800); w.show(); self.app.processEvents()
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path)); tc.close_layer(p, animate=False)
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            # c045 (option B, 02/12): the cards fly out of the card (Flight); the conversation stays behind (chat_back)
            tc.open_layer(p); wait(60)
            grows = [c for c in p.chat.children() if isinstance(c, tc.Flight) and c.isVisible()]
            self.assertEqual(len(grows), 1); self.assertFalse(p.chat_layer.isVisible())
            wait(800); self.assertTrue(p.chat_layer.isVisible())
            self.assertFalse([c for c in p.chat.children() if isinstance(c, tc.Flight) and c.isVisible()])
            self.assertIsNotNone(p.chat_back); self.assertAlmostEqual(p.chat_back.opacity, tc.BACK_DIM); self.assertEqual(p.chat_back.blur, 1.0)
            done = []; tc.close_layer(p, lambda: done.append(1)); wait(60)
            shrink = [c for c in p.chat.children() if isinstance(c, tc.Flight) and c.isVisible()]
            self.assertEqual(len(shrink), 1); self.assertTrue(shrink[0].closing)
            wait(800); self.assertTrue(done); self.assertFalse(p.chat_layer.isVisible()); self.assertTrue(p.chat.thread.isVisible())

    def test_expander_is_opaque_and_eases_out_both_ways(self):
        from PySide6.QtCore import QRect
        from app.transcription_chat import Expander
        host = QWidget(); host.resize(400, 300)
        grow = Expander(host, QRect(20, 200, 200, 60), QRect(10, 10, 380, 280), None, None)
        grow.t = .5; self.assertGreater(grow.k(), .8)   # quick start, long settle
        grow.closing = True; grow.t = .5; self.assertLess(grow.k(), .2)   # closing also settles slowly on the card
        grow.t = .3; grow.closing = False; r = grow.rect_now(); grow.show()
        image = grow.grab().toImage(); self.assertEqual(image.pixelColor(int(r.center().x()), int(r.center().y())).alpha(), 255)
        host.close()

    def test_back_to_the_conversation_stands_out(self):
        w, p = self.page()
        self.assertEqual(p.toolbox.back_button.objectName(), 'toolPillAccent'); self.assertIn('←', p.toolbox.back_button.text())
        source = (APP / 'theme.py').read_text(encoding='utf-8'); self.assertIn('QPushButton#toolPillAccent', source)

    def test_transcribe_clip_row_uses_swing(self):
        source = (APP / 'transcription_chat.py').read_text(encoding='utf-8')
        self.assertIn('swing(p.chat_range, clip)', source); self.assertIn('swing(p.chat_count_row, index == 0)', source)


class Download(c036.Base):
    def test_clip_editor_and_player_never_squash(self):
        source = (APP / 'chat_download.py').read_text(encoding='utf-8')
        part = source[source.index('    def part_changed(self'):source.index('    def clip_changed(self')]
        self.assertIn('swing(card, True)', part); self.assertIn('swing(card, False)', part); self.assertNotIn('setMaximumHeight(int(200', part)
        player = (APP / 'inline_player.py').read_text(encoding='utf-8')
        fold = player[player.index('    def toggle_fold'):player.index('    # -- floating window')]
        self.assertIn('swing(self.stage', fold); self.assertNotIn('setFixedHeight(max(0, int(full * k)))', fold)

    def test_fold_picture_is_gone_before_the_space_closes(self):
        source = (APP / 'chat_widgets.py').read_text(encoding='utf-8')
        self.assertIn('ghost.opacity = max(0.0, 1 - t / .55)', source)

    def test_page_change_uses_pictures(self):
        source = (APP / 'ui.py').read_text(encoding='utf-8')
        self.assertIn('self.swap_page(old)', source); self.assertIn('PageSwap(self, rect, old, None)', source); self.assertIn('swap.new = self.grab(rect)', source)   # c055: pictured once laid out


if __name__ == '__main__':
    unittest.main()
