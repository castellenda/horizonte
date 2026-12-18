"""c037 (canvas "Movimento - todas as animações", approved 30/11): one motion rule for the whole app.

The guard: no animation takes a loose number of milliseconds - durations come from app/motion.py.
Plus the rule itself (nothing longer than 500 ms, closing quicker than opening) and the new entrance
(the block is never revealed through the opening space; it rises whole, with a fade)."""
import os
import re
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget, QLabel

APP = Path(__file__).resolve().parent.parent / 'app'
# calls that take a duration in ms as their 2nd argument / their only argument
PATTERNS = [
    re.compile(r'\banimate\(\s*[\w.]+\s*,\s*(\d+)'),          # animate(owner, 420, ...)
    re.compile(r'\brun\(\s*\w+\s*,\s*(\d+)'),                 # run(front, 420, ...) (animate imported as run)
    re.compile(r'\.setDuration\(\s*(\d+)\s*\)'),              # QVariantAnimation / QPropertyAnimation
    re.compile(r'\.appear\(\s*([1-9]\d*)'),                   # Block.appear(delay) - delays come from the rule too
    re.compile(r'\.pop\(\s*([1-9]\d*)\s*\)'),                 # BotAvatar.pop(delay)
    re.compile(r'\.draw_in\(\s*([1-9]\d*)\s*\)'),
    re.compile(r'\bset_glow\([^,]+,\s*(\d+)\s*\)'),
    re.compile(r'\bdock_with\(\s*(\d+)'),
]
# not movements: loops and light sweeps that set their own pace (the shimmer, the gliding light, the spinner)
ALLOWED = {'completion_glow.py': {'ORBIT_MS'}, 'motion.py': set()}


def loose_numbers():
    found = []
    for path in sorted(APP.glob('*.py')):
        if path.name == 'motion.py': continue
        for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            code = line.split('#', 1)[0]
            for pattern in PATTERNS:
                for match in pattern.finditer(code):
                    found.append(f'{path.name}:{number}: {match.group(0)}')
    return found


class MotionRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_no_loose_durations(self):
        self.assertEqual(loose_numbers(), [], 'use app/motion.py (STAGGER, MICRO, QUICK, FAST, MEDIUM, SLOW, EMPHASIS)')

    def test_scale_and_rules(self):
        from app import motion as M
        self.assertEqual((M.STAGGER, M.MICRO, M.QUICK, M.FAST, M.MEDIUM, M.SLOW, M.EMPHASIS), (40, 80, 150, 250, 350, 400, 500))
        for name in ('PANEL', 'CARD', 'PLAYER', 'BUBBLE', 'TEXT_SWAP'):
            opening, closing = getattr(M, name)
            self.assertLessEqual(opening, M.LONGEST, name); self.assertLess(closing, opening, name)
        self.assertEqual(M.clamp(900), 500); self.assertEqual(M.closing(400), 240)
        self.assertLessEqual(max(M.SEQUENCE), 300)   # message -> reply -> card -> options: a conversation, not four events
        self.assertAlmostEqual(M.smooth().valueForProgress(0.5), 0.96, places=1)   # starts quickly, settles long

    def test_entrances_use_the_rule(self):
        from app import chat_widgets as W, motion as M
        self.assertEqual(W.MOTIONS['rise'], M.SLOW); self.assertEqual(W.MOTIONS['grow'], M.SLOW)
        self.assertEqual(W.MOTIONS['cascade'], M.SLOW); self.assertEqual(W.MOTIONS['spring_in'], M.MESSAGE)
        self.assertLessEqual(max(W.MOTIONS.values()), M.LONGEST)

    def test_block_rises_whole_not_clipped(self):
        """The picture lives on the block's parent while the space opens: nothing cuts it."""
        from app.chat_widgets import Block, Ghost
        host = QWidget(); box = QVBoxLayout(host); label = QLabel('Card'); label.setFixedHeight(60)
        block = Block(label); box.addWidget(block); host.resize(300, 200); host.show(); self.app.processEvents()
        block.shown = True; block.show(); self.app.processEvents()
        early = block.prepare()
        self.assertIsNotNone(early); self.assertEqual(early[1], 60)   # the picture is taken before the movement
        lift = Ghost(host); block.lift = lift; lift.pixmap = early[2]
        self.assertIs(lift.parentWidget(), host); self.assertIsNot(lift.parentWidget(), block)
        block.settle(); self.assertTrue(lift.isHidden()); host.close()

    def test_soft_focus_picture(self):
        from PySide6.QtGui import QPixmap, QColor
        from app.chat_widgets import Ghost
        pm = QPixmap(120, 60); pm.fill(QColor('#3DDC97'))
        ghost = Ghost(None, pm); ghost.blur = 1.0
        soft = ghost.soft(); self.assertIsNotNone(soft); self.assertLess(soft.width(), pm.width())
        self.assertIs(ghost.soft(), soft)   # made once

    def test_copy_feedback_has_no_graphics_effect(self):
        from app.copy_feedback import CopyFeedback
        parent = QWidget(); notice = CopyFeedback(parent)
        self.assertIsNone(notice.graphicsEffect()); self.assertEqual(notice.fade.duration(), 250)

    def test_player_closes_quicker(self):
        from app import motion as M
        source = (APP / 'inline_player.py').read_text(encoding='utf-8')
        self.assertIn('swing(self.stage, not folding', source)   # c038: opens 350 (MEDIUM), folds 250 (FAST), never squashed
        self.assertEqual(M.PLAYER, (350, 250))

    def test_layer_has_no_top_down_reveal(self):
        source = (APP / 'transcription_chat.py').read_text(encoding='utf-8')
        start = source.index('def open_layer'); end = source.index('def toggle_wide')
        self.assertNotIn('front.sweep = min', source[start:end])
        self.assertIn('M.STAGGER', source[start:end])


if __name__ == '__main__':
    unittest.main()
