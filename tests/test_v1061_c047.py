"""v1.0.6.1 c047 (05/12) - history cards under the mouse: a light in the picture's colour, an outline, and a silent
preview of the downloaded file (canvas "Histórico — luz e prévia ao passar o mouse", option Suave)."""
import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QVBoxLayout, QWidget


class Hover(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'); self.env.start()

    def tearDown(self):
        self.env.stop(); self.temp.cleanup()

    def board(self, kind, name, content=b'x'):
        from app.history_view import Poster
        from app.history_hover import HoverPreview
        path = Path(self.temp.name) / name
        if content is not None: path.write_bytes(content)
        host = QWidget(); host.resize(900, 300); outer = QVBoxLayout(host); section = QWidget(); outer.addWidget(section)
        grid = QGridLayout(section); card = QFrame(); box = QVBoxLayout(card); box.setContentsMargins(0, 0, 0, 0)
        poster = Poster({'content_type': kind, 'path': str(path), 'title': 't'}, lambda: None); box.addWidget(poster)
        card.setFixedWidth(220); grid.addWidget(card, 0, 0)
        hp = HoverPreview(host); poster.hover = hp; host.show(); self.app.processEvents()
        self.keep = host
        return host, poster, hp

    def test_colour_from_the_picture(self):
        from app.history_hover import picture_color
        pm = QPixmap(64, 36); pm.fill(QColor('#203040')); p = QPainter(pm); p.fillRect(20, 10, 20, 12, QColor('#F08A3C')); p.end()
        c = picture_color(pm); self.assertGreater(c.red(), c.blue())   # the orange, not the dull blue-grey
        self.assertEqual(picture_color(None).name(), '#3ddc97')

    def test_light_and_outline_on_enter_and_off_on_leave(self):
        host, poster, hp = self.board('audio', 'a.mp3')
        hp.enter(poster); light = hp.lights[id(poster)]; light.glow.setCurrentTime(light.glow.duration()); self.app.processEvents()
        self.assertAlmostEqual(poster.hot, 1.0); self.assertTrue(light.halo.isVisible())
        self.assertIs(light.halo.parentWidget(), poster.parentWidget().parentWidget().parentWidget())   # under the whole list
        from app.theme import T
        self.assertEqual(light.halo.color.name(), QColor(T('accent')).name())   # c047b: the app's green, not the picture's colour
        hp.leave(poster); light.glow.setCurrentTime(light.glow.duration()); self.app.processEvents()
        self.assertEqual(poster.hot, 0.0); self.assertNotIn(id(poster), hp.lights)

    def test_each_card_fades_on_its_own(self):
        """c047b: going straight from one card to the next, the first one's outline goes out too (it stayed lit)."""
        from app.history_view import Poster
        host, first, hp = self.board('audio', 'a.mp3')
        second = Poster({'content_type': 'audio', 'path': first.record['path'], 'title': 't'}, lambda: None); second.hover = hp
        first.parentWidget().parentWidget().layout().addWidget(second, 0, 1); host.show(); self.app.processEvents()
        hp.enter(first); hp.lights[id(first)].glow.setCurrentTime(300)
        hp.enter(second)
        a, b = hp.lights[id(first)], hp.lights[id(second)]
        a.glow.setCurrentTime(a.glow.duration()); b.glow.setCurrentTime(b.glow.duration()); self.app.processEvents()
        self.assertEqual(first.hot, 0.0); self.assertAlmostEqual(second.hot, 1.0)

    def test_preview_fades_in(self):
        host, poster, hp = self.board('transcription', 't.srt', b'Ana: oi\n')
        hp.enter(poster)
        with patch.object(type(poster), 'underMouse', return_value=True): hp.begin()
        light = hp.lights[id(poster)]; self.assertEqual(light.show_anim.endValue(), 1.0); self.assertEqual(light.show_anim.duration(), 220)
        light.show_anim.setCurrentTime(light.show_anim.duration() // 2); self.assertTrue(0 < poster.show < 1)

    def test_preview_per_kind_after_the_pause(self):
        for kind, name, content in (('audio', 'a.mp3', b'x'), ('transcription', 't.srt', '1\n00:00:01,000 --> 00:00:02,000\nAna: olá\n'.encode()),
                                    ('image', 'i.jpg', b'x')):
            host, poster, hp = self.board(kind, name, content)
            hp.enter(poster)
            with patch.object(type(poster), 'underMouse', return_value=True): hp.begin()
            self.assertEqual(poster.anim, kind)
            if kind == 'transcription': self.assertEqual(poster.lines, ['Ana: olá'])
            hp.leave(poster); light = hp.lights.get(id(poster))
            if light is not None: light.show_anim.setCurrentTime(light.show_anim.duration())
            self.assertIsNone(poster.anim)

    def test_video_plays_the_file_itself(self):
        host, poster, hp = self.board('video', 'v.mp4')
        hp.enter(poster)
        with patch.object(type(poster), 'underMouse', return_value=True), patch.object(hp, 'play') as play: hp.begin()
        play.assert_called_once(); self.assertEqual(Path(play.call_args[0][1]).name, 'v.mp4')

    def test_no_preview_when_the_file_is_gone_or_motion_is_reduced(self):
        host, poster, hp = self.board('audio', 'gone.mp3', content=None)
        hp.enter(poster)
        with patch.object(type(poster), 'underMouse', return_value=True): hp.begin()
        self.assertIsNone(poster.anim)
        host, poster, hp = self.board('audio', 'a.mp3')
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='1'):
            hp.enter(poster)
            with patch.object(type(poster), 'underMouse', return_value=True): hp.begin()
        self.assertIsNone(poster.anim)

    def test_quick_pass_starts_nothing(self):
        from app.history_hover import DELAY_MS
        host, poster, hp = self.board('audio', 'a.mp3')
        hp.enter(poster); self.assertTrue(hp.wait.isActive()); self.assertEqual(hp.wait.interval(), DELAY_MS)
        hp.leave(poster); self.assertFalse(hp.wait.isActive())

    def test_transcript_lines_skip_numbers_and_timings(self):
        from app.history_hover import transcript_lines
        path = Path(self.temp.name) / 'x.vtt'; path.write_text('WEBVTT\n\n1\n00:00.000 --> 00:01.000\nOi\n\n2\n00:01.000 --> 00:02.000\nTchau\n', encoding='utf-8')
        self.assertEqual(transcript_lines(path), ['Oi', 'Tchau'])


if __name__ == '__main__':
    unittest.main()
