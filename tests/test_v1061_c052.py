"""v1.0.6.1 c052 (05/12) - tutorials, from the approved "Primeira vez" prototype: nothing on launch; a small scene in an
empty tool until it is used once; three invitations, once each (Figurinha, the first box, the WhatsApp "?"); then only
the "?" at the top. Tutorials are scene by scene with "Caguei"; the box tour lights the real cards."""
import os
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

import tests.test_v106 as base
import tests.test_v1061_c038 as c038


class Store(dict):
    def get(self, key, default=''): return dict.get(self, key, default)
    def set(self, key, value): self[key] = value


class Scenes(base.Base):
    def test_every_scene_draws_at_every_moment(self):
        from app import tutorials as t
        image = QImage(420, 300, QImage.Format.Format_ARGB32)
        for key, scenes in t.SCENES.items():
            self.assertEqual(len(scenes), len(t.CAPTIONS[key]))
            for draw in scenes:
                for moment in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 2.9, 3.0, 3.5, 3.99):
                    p = QPainter(image); draw(p, moment); p.end()
        self.assertEqual(len(t.SCENES['wa']), 3); self.assertTrue(all(len(t.SCENES[k]) == 4 for k in ('tr', 'bx', 'fg', 'im')))

    def test_tips_store(self):
        from app.tutorials import Tips
        tips = Tips(Store())
        self.assertFalse(tips.used('download')); tips.use('download'); self.assertTrue(tips.used('download'))
        self.assertFalse(tips.seen('tour')); tips.see('tour'); self.assertTrue(tips.seen('tour'))
        tips.know_modules(['text', 'player']); tips.know_modules(['search']); self.assertEqual(tips.known_modules(), {'text', 'player', 'search'})


class Card(base.Base):
    def test_scene_by_scene_and_caguei(self):
        from app import tutorials as t
        w = self.window(); w.resize(1100, 800); w.show(); self.app.processEvents()
        o = t.open_tutorial(w, 'bx')
        self.assertEqual(o.count.text(), '1/4'); self.assertFalse(o.back.isEnabled()); self.assertEqual(o.skip.text(), 'Caguei')
        o.forward(); o.forward(); o.forward()
        self.assertEqual(o.count.text(), '4/4'); self.assertTrue(o.next_b.done); self.assertIn('pasta', o.caption.text())
        o.prev(); self.assertEqual(o.n, 2)
        o.skip.click(); self.app.processEvents()
        self.assertTrue(w.store.get('tips_seen_tut_bx', '0') == '1')

    def test_escape_closes(self):
        from app import tutorials as t
        from PySide6.QtTest import QTest
        w = self.window(); w.show(); o = t.open_tutorial(w, 'wa'); self.assertEqual(o.count.text(), '1/3')
        QTest.keyClick(o, Qt.Key.Key_Escape); self.app.processEvents()
        self.assertTrue(o.isHidden())

    def test_nothing_opens_with_the_app(self):
        w = self.window(); w.show(); self.app.processEvents()
        self.assertIsNone(getattr(w, '_tutorial', None))

    def test_help_button_beside_settings(self):
        w = self.window(); bar = w.topbar
        row = bar.layout(); items = [row.itemAt(i).widget() for i in range(row.count())]
        self.assertLess(items.index(bar.help_button), items.index(bar.settings_button))
        self.assertEqual(bar.help_button.toolTip(), 'Tutoriais')

    def test_help_menu_puts_this_screen_first(self):
        from app import tutorials as t
        w = self.window(); w.navigate('images')
        acts = [x for x in t.build_help_menu(w, w.topbar.help_button).actions() if not x.isSeparator()]
        names = [x.text() for x in acts]
        self.assertIn('esta tela', names[0]); self.assertIn('imagens', names[0].lower()); self.assertEqual(len(names), 6)
        acts[0].trigger(); self.assertEqual(w._tutorial.key, 'im')


class Peeks(base.Base):
    def test_peek_in_each_empty_tool_until_used(self):
        w = self.window()
        self.assertIsNotNone(w.chat_download.peek); self.assertIsNotNone(w.transcription_page.chat.peek); self.assertIsNotNone(w.images_page.chat.peek)
        peek = w.chat_download.peek
        w.chat_download.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): w.chat_download.send()
        self.app.processEvents()
        self.assertEqual(w.store.get('tips_used_download', '0'), '1')
        self.assertTrue(peek.isHidden())
        self.assertIsNotNone(w.images_page.chat.peek)           # the other tools keep theirs

    def test_no_peek_after_use(self):
        w = self.window(); w.store.set('tips_used_images', '1'); w2 = self.window()
        self.assertIsNone(w2.images_page.chat.peek)

    def test_peek_opens_its_tutorial(self):
        w = self.window(); w.show(); w.navigate('transcribe'); self.app.processEvents()
        w.transcription_page.chat.peek.click(); self.app.processEvents()
        self.assertEqual(w._tutorial.key, 'tr')

    def test_peek_sits_under_the_hint(self):
        w = self.window(); w.resize(1100, 800); w.show(); w.navigate('images'); self.app.processEvents()
        s = w.images_page.chat; s.place()
        self.assertGreater(s.peek.y(), s.hint.y()); self.assertEqual(s.peek.x(), int((s.width() - s.peek.width()) / 2))


class Invites(c038.c036.Base):
    def page(self):
        w = self.window(); w.navigate('transcribe'); return w, w.transcription_page

    def test_box_invitation_once_then_tour_lights_real_cards(self):
        from app import transcription_chat as tc, tutorials as t
        w, p = self.page(); w.resize(1200, 850); w.show(); self.app.processEvents()
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path))
        if not p.chat_layer_open: tc.open_layer(p, animate=False)
        self.app.processEvents(); t.box_opened(p)
        self.assertIsNotNone(p._tour_invite); self.assertEqual(w.store.get('tips_seen_invite_tour'), '1')
        tour = t.start_box_tour(p)
        self.assertGreaterEqual(len(tour.stops), 3); self.assertEqual(tour.stops[-1]['module'], 'MONTE DO SEU JEITO')
        r = tour.rect_now; self.assertFalse(r.isNull())
        tour.forward(); self.assertEqual(tour.n, 1)
        tour.finish(); self.assertEqual(w.store.get('tips_seen_tour'), '1')
        self.assertTrue(set(p.toolbox.cards) <= t.tips_for(w).known_modules())

    def test_new_card_gets_one_novo_stop(self):
        from app import tutorials as t
        w, p = self.page(); w.show()
        tips = t.tips_for(w); tips.see('tour'); tips.know_modules(['text'])
        with patch('app.tutorials.QTimer.singleShot') as later: t.box_opened(p)
        if any(not c.isHidden() and i != 'text' for i, c in p.toolbox.cards.items()): later.assert_called_once()

    def test_sticker_invitation_only_once(self):
        from app import tutorials as t
        w = self.window(); w.show(); anchor = w.topbar.help_button
        self.assertIsNotNone(t.invite_sticker(w, anchor)); self.assertIsNone(t.invite_sticker(w, anchor))

    def test_invitation_goes_by_itself(self):
        from app import tutorials as t
        w = self.window(); w.show()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            inv = t.Invite(w.centralWidget(), w.topbar.help_button, 'a', 'b', 'Ver', lambda: None); inv.tick.stop()
            for _ in range(170): inv.step()
        self.assertTrue(inv.isHidden())

    def test_whatsapp_dot_opens_the_tutorial(self):
        import tests.test_v1061_c043 as c043
        from app import tutorials as t
        case = c043.Screen('test_line_is_kept_with_the_exchange'); case.app = self.app; case.temp = self.temp; case.window = self.window
        w, p = case.ready(); ex = case.made(w, p); ex.show_help()
        self.assertEqual(w._tutorial.key, 'wa')


class Polish(c038.c036.Base):
    """c052b (user, 05/12): the card grows out of what was clicked; arrows instead of Voltar/Próximo; the box
    invitation stays inside the window; the first box gets the default setup once, then the person's own is kept."""
    def page(self):
        w = self.window(); w.navigate('transcribe'); return w, w.transcription_page

    def test_card_grows_from_the_peek_and_shrinks_back(self):
        from app import tutorials as t
        from PySide6.QtTest import QTest
        w = self.window(); w.resize(1100, 800); w.show(); self.app.processEvents()
        peek = w.chat_download.peek
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            o = t.open_tutorial(w, 'bx', origin=peek)
            self.assertIsNotNone(o.ghost); self.assertTrue(o.card.isHidden())
            start = o.origin_rect(); self.assertLess(start.width(), o.card.width())
            QTest.qWait(t.OPEN_MS + 150)
            self.assertIsNone(o.ghost); self.assertTrue(o.card.isVisible())
            gone = []; o.destroyed.connect(lambda *_: gone.append(1))
            o.close_it(); self.assertIsNotNone(o.ghost); QTest.qWait(t.CLOSE_MS + 150)
            self.assertTrue(gone)

    def test_arrows_not_words(self):
        from app import tutorials as t
        w = self.window(); w.show(); o = t.open_tutorial(w, 'im')
        self.assertIsInstance(o.next_b, t.ArrowButton); self.assertIsInstance(o.back, t.ArrowButton)
        self.assertEqual(o.skip.text(), 'Caguei'); self.assertFalse(o.back.isEnabled())

    def test_box_invitation_inside_the_window_and_default_setup_once(self):
        from app import transcription_chat as tc, tutorials as t
        w, p = self.page(); w.resize(1200, 850); w.show(); self.app.processEvents()
        p.toolbox.set_tool('trecho', False); p.toolbox.save(); self.assertFalse(p.toolbox.is_default())
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path))
        if not p.chat_layer_open: tc.open_layer(p, animate=False)
        self.app.processEvents(); t.box_opened(p); inv = p._tour_invite; self.app.processEvents()
        self.assertTrue(p.toolbox.is_default())                                   # the tour's tools are there
        g = inv.geometry(); self.assertTrue(p.chat.rect().contains(g), (g, p.chat.rect()))
        p.toolbox.set_tool('trecho', False); p.toolbox.save()                       # the person changes it
        t.tips_for(w).see('tour'); t.box_opened(p)
        self.assertFalse(p.toolbox.is_default())                                  # and it stays as they left it
