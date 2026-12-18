"""v1.0.6.1 c055 (05/12) - your message no longer goes right and back; Transcrever's "+" without its square; the
page swap pictures the new tool once it is polished and laid out (the cards "moved" on the first return)."""
import os
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tests.test_v1061_c038 as c038


class Bits(c038.c036.Base):
    def test_message_has_no_side_spring(self):
        from PySide6.QtTest import QTest
        w = self.window(); w.resize(1100, 800); w.show(); w.navigate('images'); self.app.processEvents(); s = w.images_page.chat
        s.dock = 1.0; s.place(); self.app.processEvents()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            s.begin('YouTube', 'https://www.youtube.com/watch?v=abcdefghijk')
            for _ in range(6):
                QTest.qWait(50); g = s.turn.user_block.ghost
                if g is not None and g.isVisible(): self.assertEqual(g.dx, 0.0)

    def test_plus_without_square(self):
        from app import theme
        self.assertIn('QPushButton#composerPlus {{ background: transparent; border: none;', open(theme.__file__, encoding='utf-8').read())

    def test_swap_waits_for_the_page(self):
        from PySide6.QtGui import QPixmap
        from PySide6.QtTest import QTest
        w = self.window(); w.resize(900, 600); w.show(); self.app.processEvents()
        old = QPixmap(10, 10); old.fill()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            w.swap_page(old); swap = w._page_swap
            self.assertIsNone(swap.new)                   # not pictured in the same turn
            QTest.qWait(30); self.assertIsNotNone(swap.new)
