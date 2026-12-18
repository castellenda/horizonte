"""v1.0.6.1 c053 (05/12) - "NOMES E TERMOS opcional" folds (closed unless there are terms) and its example sits in
the middle of the field; the tour's invitation comes in softly; the first box's default setup is made before the box
is laid out (after, the cards jumped)."""
import os
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tests.test_v1061_c038 as c038


class Terms(c038.c036.Base):
    def page(self):
        w = self.window(); w.navigate('transcribe'); return w, w.transcription_page

    def test_only_name_and_optional_and_folds(self):
        from app import transcription_chat as tc
        w, p = self.page(); w.resize(1100, 800); w.show(); self.app.processEvents()
        head = p.chat_terms_head
        self.assertEqual(head.caption.text(), 'NOMES E TERMOS'); self.assertEqual(head.hint.text(), 'opcional')
        self.assertFalse(p.chat_terms_inside_open); self.assertTrue(p.chat_terms.isHidden())
        tc.fold_terms(p); self.app.processEvents(); self.assertTrue(p.chat_terms_inside_open); self.assertFalse(p.chat_terms.isHidden())
        tc.fold_terms(p); self.app.processEvents(); self.assertTrue(p.chat_terms.isHidden())

    def test_open_when_there_are_terms(self):
        w, p = self.page(); p.chat_terms.add('NVIDIA')
        p.chat_terms.value(); from app.transcription_chat import save_terms; save_terms(p, ['NVIDIA'])
        w2, p2 = self.page(); self.assertTrue(p2.chat_terms_inside_open); self.assertEqual(p2.chat_terms_head.badge.text(), '1')

    def test_example_centred_in_the_field(self):
        from app import transcription_chat as tc
        w, p = self.page(); w.resize(1100, 800); w.show(); tc.fold_terms(p); self.app.processEvents()
        box = p.chat_terms; box.resize(640, 60); box.flow.setGeometry(box.rect()); f = p.chat_terms.field
        top, bottom = f.y(), box.height() - f.y() - f.height()
        self.assertLessEqual(abs(top - bottom), 1, (top, bottom))


class Soft(c038.c036.Base):
    def test_invitation_fades_in_and_rises(self):
        from app import tutorials as t
        from PySide6.QtTest import QTest
        w = self.window(); w.show(); host = w.centralWidget()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            inv = t.Invite(host, host, 'a', 'b', 'Ver', lambda: None, at=lambda i: (24, 100))
            self.assertGreater(inv.rise, 0)
            inv._appear.setCurrentTime(inv._appear.duration()); self.app.processEvents(); self.assertEqual(inv.rise, 0); self.assertEqual(inv.y(), 100); self.assertTrue(inv.isVisible())

    def test_default_setup_before_the_box_is_laid_out(self):
        from app import transcription_chat as tc
        w = self.window(); w.navigate('transcribe'); p = w.transcription_page; w.resize(1200, 850); w.show()
        p.toolbox.set_tool('trecho', False); p.toolbox.save()
        seen = []
        real = tc.place_layer
        with patch.object(tc, 'place_layer', side_effect=lambda q: (seen.append(q.toolbox.is_default()) if q.chat_layer_open else None, real(q))):
            path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path))
            if not p.chat_layer_open: tc.open_layer(p, animate=False)
        self.assertTrue(seen and seen[0])


class StickerBits(c038.c036.Base):
    def test_preview_waits_for_play(self):
        from app.sticker import StickerEditor
        e = StickerEditor(600); self.assertFalse(e.playing)
        e.load('https://x', 30); self.assertFalse(e.playing)

    def test_sticker_invitation_low_in_the_window(self):
        from app import tutorials as t
        w = self.window(); w.resize(1100, 800); w.show(); self.app.processEvents()
        inv = t.invite_sticker(w, w.topbar.help_button); self.app.processEvents()
        host = w.centralWidget(); self.assertGreater(inv.y() + inv.height(), host.height() - 200)
        self.assertLess(abs(inv.x() + inv.width() / 2 - host.width() / 2), 2)


class GrowsFromInvite(c038.c036.Base):
    def test_sticker_tutorial_grows_out_of_the_invitation(self):
        from app import tutorials as t
        w = self.window(); w.resize(1100, 800); w.show(); self.app.processEvents()
        inv = t.invite_sticker(w, w.topbar.help_button); self.app.processEvents(); where = inv.geometry()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            inv.go(); o = w._tutorial
            self.assertEqual(o.key, 'fg'); self.assertIsNotNone(o.ghost)
            self.assertLess(abs(o.ghost_rect.center().y() - where.center().y()), 2)   # starts where the invitation was
