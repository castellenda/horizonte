"""v1.0.6.1 c051 (05/12) - the film's pills grow smoothly under the mouse, and the WhatsApp help is a small "?"
beside Horizonte's balloon on the first sticker ever made (the "? Como usar no WhatsApp" button is hidden)."""
import os, tempfile
from pathlib import Path
from unittest.mock import patch

import tests.test_v1061_c043 as c043


class Help(c043.Screen):
    def test_dot_only_on_the_first_sticker(self):
        w, p = self.ready()
        with patch.object(type(p.ex), 'show_help_dot') as dot:
            ex = self.made(w, p)
            from PySide6.QtTest import QTest
            QTest.qWait(900)
        dot.assert_called_once(); self.assertTrue(ex.help_button.isHidden())
        self.assertEqual(w.store.get('sticker_help_seen', '0'), '1')
        self.assertFalse(ex.first_sticker_help())    # the next stickers go without it

    def test_dot_sits_beside_the_balloon_and_explains(self):
        w, p = self.ready(); ex = self.made(w, p)
        ex.show_help_dot(); dot = ex.help_dot   # c053: in the buttons' row, right after "Mostrar na pasta"
        self.assertEqual(ex.tail.indexOf(dot), ex.tail.indexOf(ex.reveal_button) + 1); self.assertEqual(dot.width(), 34)
        self.assertIn('Criar figurinha', dot.toolTip())


class Pills(c043.Screen):
    def test_pill_grows_smoothly(self):
        w, p = self.ready()
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        t = p.sticker.timeline
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            t.hover_edge = 'left'; t.grow_pills()
            run = t.grow_runs['left']; self.assertEqual(run.duration(), 150); self.assertEqual(run.endValue(), 1.0)
            run.setCurrentTime(75); self.assertTrue(0 < t.grown['left'] < 1)
            run.setCurrentTime(150); self.assertEqual(t.grown['left'], 1.0)
            t.hover_edge = None; t.grow_pills(); self.assertEqual(t.grow_runs['left'].endValue(), 0.0)
