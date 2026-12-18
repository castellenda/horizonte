"""v1.0.6.1 c048 (05/12) - work on another tab (canvas "Abas", option D): the download bar's green-to-blue passes
through the tab's letters while it runs, and a dot (green, red on error) stays when it ends until the tab is opened."""
import os, unittest
from types import SimpleNamespace
from unittest.mock import patch

from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QApplication


class Queue:
    def __init__(self): self.items = []
    @property
    def active(self): return next((i for i in self.items if i['status'] == 'running'), None)
    def get(self, identity): return next((i for i in self.items if i['id'] == identity), None)


class Tabs(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.env = patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'); self.env.start()
        from app.topbar import SectionSwitcher, WorkWatch
        self.queue = Queue(); self.page = SimpleNamespace(busy=lambda: False, terminal=None, current_action='transcribe')
        self.images = SimpleNamespace(pending={})
        self.window = SimpleNamespace(download_queue=SimpleNamespace(model=self.queue), transcription_page=self.page,
                                      images_page=self.images, busy=lambda: False, operation_state='idle')
        self.switcher = SectionSwitcher(); self.switcher.select('transcribe', animate=False)
        self.watch = WorkWatch(self.window, self.switcher); self.watch.poll.stop()

    def tearDown(self): self.env.stop()

    def test_download_shows_on_the_download_tab_while_elsewhere(self):
        tab = self.switcher.tabs['download']
        self.queue.items = [dict(id='a', status='running', percent=42.0, title='Homem Chorando'), dict(id='b', status='pending', title='x')]
        self.watch.check()
        self.assertTrue(tab.working); self.assertTrue(self.watch.frame.isActive())
        self.assertIn('42%', tab.toolTip()); self.assertIn('+1 na fila', tab.toolTip())
        self.assertIsInstance(tab.ink(0, 60), QPen)
        self.queue.items[0]['status'] = 'completed'; self.queue.items[1]['status'] = 'completed'; self.watch.check()
        self.assertFalse(tab.working); self.assertEqual(tab.mark, 'done'); self.assertFalse(self.watch.frame.isActive())
        self.watch.opened('download'); self.assertIsNone(tab.mark)

    def test_error_leaves_a_red_dot(self):
        tab = self.switcher.tabs['download']
        self.queue.items = [dict(id='a', status='running', title='t')]; self.watch.check()
        self.queue.items[0]['status'] = 'failed'; self.watch.check()
        self.assertEqual(tab.mark, 'error')

    def test_transcription_on_its_tab_while_you_download(self):
        self.switcher.select('download', animate=False)
        tab = self.switcher.tabs['transcribe']
        self.page.busy = lambda: True; self.watch.check(); self.assertTrue(tab.working)
        self.page.busy = lambda: False; self.page.terminal = 'completed'; self.watch.check()
        self.assertEqual(tab.mark, 'done')

    def test_no_dot_when_it_ends_on_its_own_tab(self):
        self.switcher.select('download', animate=False)
        tab = self.switcher.tabs['download']
        self.queue.items = [dict(id='a', status='running', title='t')]; self.watch.check()
        self.queue.items[0]['status'] = 'completed'; self.watch.check()
        self.assertIsNone(tab.mark)

    def test_its_own_tab_keeps_the_colour_and_the_clock_phase(self):
        """c048b: on its own (selected) tab the colour keeps passing; the phase comes from the clock (no restart)."""
        self.switcher.select('download', animate=False); tab = self.switcher.tabs['download']
        self.queue.items = [dict(id='a', status='running', title='t')]; self.watch.check()
        self.assertTrue(tab.working); self.assertTrue(self.watch.frame.isActive())
        with patch.object(self.watch, 'clock', return_value=1.25): self.watch.step()
        self.assertAlmostEqual(tab.phase, .5)
        self.switcher.select('transcribe', animate=False)
        with patch.object(self.watch, 'clock', return_value=1.30): self.watch.step()
        self.assertAlmostEqual(tab.phase, .52)

    def test_download_bar_keeps_up_while_hidden(self):
        """c048b: the card's bar did not move while another screen was on, then jumped."""
        from app.chat_widgets import GradientProgress
        bar = GradientProgress(); bar.resize(200, 6)
        bar.set_value(.2); bar.tick(); bar.set_value(.7); bar.tick()     # hidden: catches up at once, timer stops
        self.assertAlmostEqual(bar.value, .7); self.assertFalse(bar.timer.isActive())
        bar.set_value(.9); bar.show(); self.assertAlmostEqual(bar.value, .9); self.assertTrue(bar.timer.isActive())

    def test_a_link_being_looked_at_is_not_work(self):
        """c048c: sending a link (analysis, the chat asking the options) does not light the tabs."""
        self.window.busy = lambda: True; self.window.operation_state = 'analyzing'
        self.page.busy = lambda: True; self.page.current_action = 'analyze'
        self.watch.check()
        self.assertFalse(self.switcher.tabs['download'].working); self.assertFalse(self.switcher.tabs['transcribe'].working)
        self.window.operation_state = 'downloading'; self.page.current_action = 'transcribe'; self.watch.check()
        self.assertTrue(self.switcher.tabs['download'].working); self.assertTrue(self.switcher.tabs['transcribe'].working)

    def test_images_even_a_quick_save(self):
        tab = self.switcher.tabs['images']
        self.watch.kick('images'); self.assertTrue(tab.working)                  # ended before any look: still shown
        with patch.object(self.watch, 'clock', return_value=self.watch.clock() + 5): self.watch.check()
        self.assertFalse(tab.working); self.assertEqual(tab.mark, 'done')
        self.watch.forced.clear()
        self.images.pending = {1: ('save', 'u', 't', 'a', None)}; self.watch.check(); self.assertTrue(tab.working)
        self.images.pending = {}; self.images.last_save_failed, self.images.last_save_saved = 2, 0; self.watch.check()
        self.assertEqual(tab.mark, 'error')

    def test_reduced_motion_is_a_still_tint(self):
        tab = self.switcher.tabs['download']
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='1'):
            pen = tab.ink(0, 60)
        self.assertEqual(pen.brush().gradient(), None)


if __name__ == '__main__':
    unittest.main()
