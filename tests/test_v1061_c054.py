"""v1.0.6.1 c054 (05/12, canvas "Fundo com profundidade", option A) - the dotted background steps back with the work:
the box going down after a link (91%, rising 1/4 of the box's way), the transcription box open (85%, a third fainter).
Nothing with reduced motion, nothing for the other textures."""
import os
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tests.test_v1061_c038 as c038


class Depth(c038.c036.Base):
    def bd(self, w):
        b = w.backdrop; b.set_kind('pontos'); return b

    def test_start_screen_is_flat(self):
        w = self.window(); w.resize(1100, 800); w.show(); self.app.processEvents()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            self.assertEqual(self.bd(w).depth(), (1.0, 0.0, 0.0))

    def settle(self, b):
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='1'): b.settle_step()   # jump to the end

    def test_sending_steps_back(self):
        w = self.window(); w.resize(1100, 800); w.show(); self.app.processEvents(); b = self.bd(w)
        p = w.chat_download; p.place(); p.dock = 1.0; p.place(); self.settle(b)
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            scale, lift, fade = b.depth()
        self.assertAlmostEqual(scale, 0.92); self.assertGreater(lift, 0); self.assertLessEqual(lift, 8); self.assertEqual(fade, 0.0)

    def test_dots_glide_slower_than_the_box(self):
        from app.backdrop import GLIDE_MS
        w = self.window(); w.resize(1100, 800); w.show(); self.app.processEvents(); b = self.bd(w)
        p = w.chat_download; p.place()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            p.dock = 0.3; p.place(); p.dock = 0.6; p.place(); b.settle.stop()       # the box on its way: one glide, not a copy
            key = id(p); t0, s0, b0, s1, b1 = b.tween[key]; self.assertEqual(s1, 1.0)
            b.tween[key] = (t0 - 0.2, s0, b0, s1, b1); b.settle_step(); mid = b.depth()[0]
            self.assertTrue(0.92 < mid < 0.99, mid)                 # still on its way 0.2 s later (c054c)
            self.assertGreater(b.glide_left()[1], 0)
            b.tween[key] = (t0 - GLIDE_MS / 1000.0, s0, b0, s1, b1); b.settle_step(); self.assertAlmostEqual(b.depth()[0], 0.92, places=3)
            self.assertEqual(b.glide_left(), (0.0, 0))

    def test_box_is_the_deepest_step(self):
        from app import transcription_chat as tc
        w = self.window(); w.navigate('transcribe'); p = w.transcription_page; w.resize(1200, 850); w.show(); b = self.bd(w)
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path))
        if not p.chat_layer_open: tc.open_layer(p, animate=False)
        self.app.processEvents(); p.chat.dock = 1.0; p.chat.place(); self.settle(b)
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            scale, lift, fade = b.depth()
        self.assertAlmostEqual(scale, 0.88); self.assertAlmostEqual(fade, 0.35)
        tc.close_layer(p, animate=False); self.settle(b)
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            self.assertAlmostEqual(b.depth()[0], 0.92)

    def test_reduced_motion_and_other_textures_stay_flat(self):
        w = self.window(); w.resize(1100, 800); w.show(); b = self.bd(w); p = w.chat_download; p.dock = 1.0; p.place()
        self.assertEqual(b.depth(), (1.0, 0.0, 0.0))               # the base class runs with reduced motion
        b.set_kind('grade')
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            self.assertEqual(b.depth(), (1.0, 0.0, 0.0))

    def test_paints_without_error(self):
        w = self.window(); w.resize(900, 700); w.show(); b = self.bd(w); p = w.chat_download; p.dock = 1.0; p.place()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            img = w.grab()
        self.assertFalse(img.isNull())


class FirstMessage(c038.c036.Base):
    """c054d (option A): the conversation's first message comes from 106% and settles with the dots."""
    def test_first_message_settles_from_nearer(self):
        from app.chat_widgets import DEPTH_FROM, DEPTH_MS
        from PySide6.QtTest import QTest
        w = self.window(); w.resize(1100, 800); w.show(); w.navigate('images'); self.app.processEvents()
        s = w.images_page.chat
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            s.begin('YouTube', 'https://www.youtube.com/watch?v=abcdefghijk')
            block = s.turn.user_block; QTest.qWait(320)
            g = block.ghost
            self.assertIsNotNone(g); self.assertGreater(g.scale, 1.0); self.assertLessEqual(g.scale, 1 + DEPTH_FROM)
            left = w.backdrop.glide_left()[1]; QTest.qWait(left + 120)
            self.assertEqual(w.backdrop.glide_left(), (0.0, 0))
        self.assertTrue(g.isHidden() or g.scale == 1.0)                  # c054e: the message ends with the dots

    def test_later_messages_as_before(self):
        from PySide6.QtTest import QTest
        w = self.window(); w.resize(1100, 800); w.show(); w.navigate('images'); self.app.processEvents(); s = w.images_page.chat
        s.dock = 1.0; s.place(); self.app.processEvents()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            s.begin('YouTube', 'https://www.youtube.com/watch?v=abcdefghijk'); QTest.qWait(160)
            g = s.turn.user_block.ghost
            self.assertIsNotNone(g); self.assertEqual(g.scale, 1.0)


class LessMotion(c038.c036.Base):
    """c054f (user, 05/12): the first message only settles (no side spring); Horizonte's mark comes after it."""
    def test_first_message_no_side_jump(self):
        from PySide6.QtTest import QTest
        w = self.window(); w.resize(1100, 800); w.show(); w.navigate('images'); self.app.processEvents(); s = w.images_page.chat
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            s.begin('YouTube', 'https://www.youtube.com/watch?v=abcdefghijk'); QTest.qWait(330)
            g = s.turn.user_block.ghost; right = g.dx + g.width() * g.scale
            self.assertAlmostEqual(right, g.width(), places=3)        # the right edge stays put: it only settles

    def test_mark_waits_for_the_message(self):
        from app.chat_widgets import REPLY_AFTER
        from app import motion as M
        w = self.window(); w.resize(1100, 800); w.show(); w.navigate('images'); self.app.processEvents(); s = w.images_page.chat
        calls = []
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            with patch('app.chat_widgets.BotAvatar.pop', lambda self, delay=0: calls.append(delay)):
                s.begin('YouTube', 'https://www.youtube.com/watch?v=abcdefghijk')
        self.assertEqual(calls, [M.FAST + REPLY_AFTER]); self.assertGreater(REPLY_AFTER, M.MESSAGE * 0.55)
