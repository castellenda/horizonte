"""v1.0.6.1 c043 - Horizonte's personality: a line from a bank of 300 when a sticker is made (prompt 02/12).
Distribution tests are programmatic: no sticker is downloaded or made."""
import json
import random
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent

import tests.test_v106 as base
from app.personality import message_manager as mm

BANK = mm.MESSAGES / 'sticker_success_messages.json'


def manager(state, folder=None, seed=1):
    return mm.MessageManager('sticker_success', folder=folder, state_file=state, rng=random.Random(seed))


class Bank(unittest.TestCase):
    def test_300_unique_lines_with_permanent_ids(self):
        doc = json.loads(BANK.read_text(encoding='utf-8'))
        texts = [m['text'] for m in doc['messages']]; ids = [m['id'] for m in doc['messages']]
        self.assertEqual(len(texts), 300); self.assertEqual(len(set(texts)), 300); self.assertEqual(len(set(ids)), 300)
        self.assertTrue(all(not i.isdigit() for i in ids))                      # not positions
        self.assertIn('Absoluto cinema. ✋😐🤚', texts); self.assertIn('Um conselho de sete patos supervisionou a operação. 🦆', texts)
        self.assertFalse(any(t.startswith(('"', '“')) or t[:3].isdigit() for t in texts))   # no quotes, no numbering
        self.assertEqual(len(mm.load_bank('sticker_success')[0]), 300)


class Cycle(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.state = Path(self.dir.name) / 'state.json'

    def tearDown(self): mm.flush(); self.dir.cleanup()

    def test_300_without_repeat_then_new_round(self):
        m = manager(self.state)
        first = [m.next(wait=True) for _ in range(300)]
        self.assertEqual(len(set(first)), 300)
        line_301 = m.next(wait=True)
        self.assertNotEqual(line_301, first[-1])                                 # new round never starts with the last one
        self.assertEqual(json.loads(self.state.read_text(encoding='utf-8'))['banks']['sticker_success']['round'], 2)

    def test_first_of_round_never_last_of_previous(self):
        for seed in range(40):
            state = Path(self.dir.name) / f's{seed}.json'; m = manager(state, seed=seed)
            lines = [m.next(wait=True) for _ in range(301)]
            self.assertNotEqual(lines[299], lines[300])

    def test_kept_after_closing_and_reopening(self):
        a = manager(self.state); seen = [a.next(wait=True) for _ in range(120)]
        b = manager(self.state, seed=99)                                          # the app was closed and opened again
        rest = [b.next(wait=True) for _ in range(180)]
        self.assertEqual(len(set(seen + rest)), 300)

    def test_simultaneous_successes_get_different_lines(self):
        m = manager(self.state); out = []; lock = threading.Lock()
        def work():
            for _ in range(25):
                line = m.next()
                with lock: out.append(line)
        threads = [threading.Thread(target=work) for _ in range(8)]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(len(out), 200); self.assertEqual(len(set(out)), 200)

    def test_missing_bank_gives_fallback(self):
        m = manager(self.state, folder=self.dir.name)
        self.assertEqual(m.next(wait=True), mm.FALLBACK)

    def test_broken_state_is_kept_aside_and_a_round_starts(self):
        self.state.write_text('{isto não é json', encoding='utf-8')
        line = manager(self.state).next(wait=True)
        self.assertTrue(line); kept = list(Path(self.dir.name).glob('state.json.broken-*'))
        self.assertEqual(len(kept), 1); self.assertEqual(kept[0].read_text(encoding='utf-8'), '{isto não é json')

    def test_edited_bank_keeps_history_by_id(self):
        doc = json.loads(BANK.read_text(encoding='utf-8'))
        folder = Path(self.dir.name) / 'bank'; folder.mkdir()
        (folder / 'sticker_success_messages.json').write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
        m = manager(self.state, folder=folder); used = {m.next(wait=True) for _ in range(10)}
        doc['messages'] = doc['messages'][5:] + [{'id': 'novo-1', 'text': 'Uma frase nova.'}]   # lines removed and added
        (folder / 'sticker_success_messages.json').write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
        m2 = manager(self.state, folder=folder)
        removed = {m['text'] for m in json.loads(BANK.read_text(encoding='utf-8'))['messages'][:5]}
        left = 296 - len(used - removed)                                          # the rest of this round, the new line included
        rest = [m2.next(wait=True) for _ in range(left)]
        self.assertEqual(len(set(rest)), left); self.assertFalse(used & set(rest)); self.assertIn('Uma frase nova.', rest)


class Screen(base.Base):
    def made(self, w, p, line=None):
        ex = p.ex
        from app.sticker import Frame
        ex.sticker = {'frame': Frame(), 'sound': True}
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / 'x.mp4'; clip.write_bytes(b'a'); out = Path(folder) / 'x (figurinha).mp4'; out.write_bytes(b'b' * 10)
            with patch('app.personality.say', return_value=line or 'Habemus figurinha! 🙌'):
                ex.sticker_made(str(clip), str(out))
        return ex

    def ready(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): p.send()
        self.catalog(w, 600)
        return w, p

    def test_line_replaces_the_bureaucratic_text_and_card_stays(self):
        w, p = self.ready(); ex = self.made(w, p)
        self.assertEqual(ex.sticker_line, 'Habemus figurinha! 🙌')
        self.assertIn('Habemus figurinha! 🙌', ex.intro_label.text() if hasattr(ex.intro_label, 'text') else '')
        self.assertIn('Figurinha criada', ex.done_text.text())                      # the indicator stays
        for button in (ex.play_button, ex.reveal_button): self.assertFalse(button.isHidden())
        self.assertTrue(ex.help_button.isHidden())   # c051: a small "?" beside the balloon instead (first sticker only)
        self.assertIn('Criar figurinha', ex.help_button.toolTip()); self.assertNotIn('som vai junto', ex.help_button.toolTip())

    def test_line_is_kept_with_the_exchange(self):
        w, p = self.ready(); ex = self.made(w, p, 'Checkpoint salvo.')
        with patch('app.personality.say', return_value='outra') as say:
            ex.sticker_made('/nao/existe.mp4', '/nao/existe (figurinha).mp4')
        say.assert_not_called(); self.assertEqual(ex.sticker_line, 'Checkpoint salvo.')

    def test_failure_has_no_success_line(self):
        w, p = self.ready(); ex = p.ex
        with patch('app.personality.say') as say:
            ex.sticker_failed('/tmp/x.mp4', 'falhou')
        say.assert_not_called(); self.assertTrue(ex.help_button.isHidden())


class FrameExact(base.Base):
    """c043 (user, 02/12): no frame buttons - the trecho bar itself moves frame by frame."""
    def ready(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): p.send()
        self.catalog(w, 121)
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        e = p.sticker; e.timeline.resize(650, 40); return w, p, e

    def test_drag_is_not_rounded_to_seconds(self):
        w, p, e = self.ready(); t = e.timeline
        t.grab = ('right', 0.0, e.start, e.length, t.window_x()); t.part = 'right'; t.drag(-78)
        self.assertNotEqual(e.length, round(e.length)); self.assertAlmostEqual(e.length * 30, round(e.length * 30), delta=.05)   # on a frame

    def test_option_drags_ten_times_slower(self):
        w, p, e = self.ready(); t = e.timeline; e.set_start(20, seek=False)
        t.grab = ('film', 100.0, e.start); t.part = 'move'; alt = Qt.KeyboardModifier.AltModifier
        t.drag(100, alt); t.drag(150, alt)
        self.assertAlmostEqual(20 - e.start, 50 / t.PX / 10, delta=.04)        # the film moves the other way, ten times slower

    def test_arrows_move_one_frame_and_shift_one_second(self):
        w, p, e = self.ready(); e.set_start(10, seek=False); e.timeline.part = 'move'
        e.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier))
        self.assertAlmostEqual(e.start, 10 + 1 / 30, places=2)
        e.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier))
        self.assertAlmostEqual(e.start, 11 + 1 / 30, places=2)
        e.timeline.part = 'right'; before = e.end()
        e.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Left, Qt.KeyboardModifier.NoModifier))
        self.assertAlmostEqual(e.end(), before - 1 / 30, places=2)
        self.assertEqual(e.start_field.text(), '0:11:01')                          # c045: timecode, frame 1

    def test_preview_shows_the_frame_being_chosen(self):
        w, p, e = self.ready(); e.player = MagicMock(); e.player.position.return_value = 0; e.chunk = (0.0, 121.0, '/tmp/p.mp4'); t = e.timeline
        e.set_start(10, seek=False)
        t.grab = ('left', 0.0, e.start, e.length, t.window_x()); t.part = 'left'; t.drag(-t.PX * 2)
        e.player.pause.assert_called(); e.player.setPosition.assert_called_with(int(round(e.start * 1000)))
        self.assertTrue(e.peeking); e.settled(); self.assertFalse(e.peeking)

    def test_exact_cut_downloads_whole_seconds_and_trims(self):
        w, p, e = self.ready(); e.set_range(17.4, 21.9, exact=True)
        offset = p.prepare_sticker_download()
        self.assertEqual(p.clip_values(), (17.0, 22.0)); self.assertAlmostEqual(offset, .4, places=3)
        from app.sticker import Frame, sticker_command
        command = sticker_command('ffmpeg', 'a', 'b', Frame(), 1920, 1080, length=4.5, offset=.4)
        self.assertEqual(command[command.index('-ss') + 1], '0.400'); self.assertIn('4.50', command)

    def test_fine_times(self):
        from app.sticker import fine, parse_fine, timecode
        self.assertEqual(timecode(17), '0:17:00'); self.assertEqual(timecode(506 + 25 / 30), '8:26:25'); self.assertEqual(timecode(17.5, 24), '0:17:12')
        self.assertEqual(fine(17.4), '0:17:12')
        self.assertAlmostEqual(parse_fine('8:26:25'), 506 + 25 / 30); self.assertEqual(parse_fine('3:17'), 197.0)
        self.assertIsNone(parse_fine('3:17:30')); self.assertIsNone(parse_fine('3:77')); self.assertEqual(parse_fine('3:17,4'), 197.4)


class LinkBalloon(base.Base):
    def test_tail_at_the_bottom_right(self):
        from app.chat_widgets import Bubble
        from PySide6.QtGui import QImage, QPainter as P
        b = Bubble(); b.set_link('YouTube', 'https://www.youtube.com/watch?v=abcdefghijk'); b.resize(b.sizeHint()); b.show()
        image = QImage(b.size(), QImage.Format.Format_ARGB32); image.fill(0)
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QRegion
        from PySide6.QtWidgets import QWidget
        b.render(image, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
        w, h = image.width(), image.height()
        self.assertGreater(image.pixelColor(w - 2, h - 2).alpha(), 0)            # the tail fills the bottom-right corner
        self.assertEqual(image.pixelColor(w - 2, 1).alpha(), 0)                   # the top-right corner stays round


if __name__ == '__main__':
    unittest.main()
