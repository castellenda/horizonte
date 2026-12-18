"""v1.0.6.1 c045 (02/12): the transcription box opens without hiding the conversation (canvas "Transcrição — abrir sem
apagar a conversa", option B); the conversation keeps Baixar's width; Fila without a focus frame; the pen hidden;
the two balloons with the same shape (the cards' corner); lighter frames for the Fila panel and the carried card."""
import os
from unittest.mock import patch

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPixmap

import tests.test_v106 as base


class Bar(base.Base):
    def test_fila_has_no_focus_frame_and_the_pen_is_hidden(self):
        w = self.window()
        self.assertEqual(w.topbar.queue_pill.focusPolicy(), Qt.FocusPolicy.NoFocus)
        self.assertTrue(w.topbar.new_button.isHidden()); self.assertEqual(w.topbar.settings_button.focusPolicy(), Qt.FocusPolicy.NoFocus)


class Balloons(base.Base):
    def test_same_shape_and_room(self):
        from app.chat_widgets import Bubble, ReplyText
        b = Bubble(); r = ReplyText('Achei o vídeo.')
        m = b.layout().contentsMargins()
        self.assertEqual((m.left(), m.top(), m.bottom()), (12, 8, 8)); self.assertEqual(m.right(), 16 + Bubble.TAIL)
        rm = r.contentsMargins(); self.assertEqual((rm.left() - ReplyText.TAIL, rm.right()), (12, 16))
        self.assertEqual(ReplyText.LINE_H, 34)
        from pathlib import Path   # the source file (inside the built app, theme is compiled)
        source = Path(__file__).resolve().parent.parent / 'app' / 'theme.py'
        self.assertIn('QLabel#replyText {{ font-size: 13.5px', source.read_text(encoding='utf-8'))


class QueueSlide(base.Base):
    def test_panel_slides_as_pictures_and_the_real_panel_lands(self):
        from PySide6.QtTest import QTest
        from app.queue_sheet import Slide
        w = self.window(); w.resize(1100, 760); w.show(); self.app.processEvents()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'), patch('app.queue_sheet.calm', return_value=False):
            w.show_queue_sheet(); QTest.qWait(40)
            sheet = w._queue_sheet
            slides = [s for s in w.findChildren(Slide) if s.isVisible()]
            self.assertEqual(len(slides), 1); self.assertFalse(sheet.isVisible())      # pictures move, not the panel
            QTest.qWait(800)
            self.assertFalse([s for s in w.findChildren(Slide) if s.isVisible()]); self.assertTrue(sheet.isVisible())
            sheet.close_sheet(); QTest.qWait(500); self.assertFalse(sheet.isVisible())


class Carried(base.Base):
    def test_large_card_is_carried_lighter_and_shadow_made_once(self):
        from PySide6.QtWidgets import QWidget
        from app.transcription_toolbox import DragLayer
        host = QWidget(); host.resize(900, 900); layer = DragLayer(host)
        pm = QPixmap(1400, 1600); pm.setDevicePixelRatio(2.0); pm.fill(Qt.GlobalColor.gray); layer.pixmap = pm
        light = layer.carried(); self.assertEqual(light.devicePixelRatio(), 1.0); self.assertEqual(light.width(), 700)
        self.assertIs(layer.carried(), light)
        small = QPixmap(400, 200); small.setDevicePixelRatio(2.0); layer.pixmap = small; self.assertIs(layer.carried(), small)
        a = layer.shadow(QRectF(0, 0, 300, 200)); b = layer.shadow(QRectF(0, 0, 300, 200)); self.assertIs(a[0], b[0])
        host.close()


class Film(base.Base):
    """c045 (canvas "Figurinha — trecho em fita"): the film under a still window, the needle, timecode, the map."""
    def ready(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): p.send()
        self.catalog(w, 1062)
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        e = p.sticker; e.timeline.resize(668, e.timeline.height()); return w, p, e

    def test_film_moves_under_the_still_window(self):
        w, p, e = self.ready(); t = e.timeline; e.set_start(505, seek=False)
        home = t.window_x(); self.assertAlmostEqual(home, (668 - 5 * t.PX) / 2)
        t.grab = ('film', 300.0, e.start); t.drag(300 - t.PX)       # dragging the film to the left goes forward in the video
        self.assertAlmostEqual(e.start, 506.0, places=2); self.assertAlmostEqual(t.window_x(), home)

    def test_needle_holds_a_frame_and_play_resumes(self):
        from unittest.mock import MagicMock
        w, p, e = self.ready(); t = e.timeline; e.set_start(505, seek=False)
        e.player = MagicMock(); e.player.position.return_value = 0; e.chunk = (0.0, 1062.0, '/tmp/p.mp4')
        t.grab = ('needle',); t.drag(t.x_of(506 + 25 / 30))
        self.assertAlmostEqual(t.needle_at, 506 + 25 / 30, places=3); self.assertFalse(e.playing)
        self.assertEqual(e.tc(t.needle_at), '8:26:25')
        e.toggle(); self.assertIsNone(t.needle_at); self.assertTrue(e.playing)

    def test_map_jumps_far(self):
        w, p, e = self.ready(); t = e.timeline; m = t.map_rect()
        t.grab = ('map',); t.drag(m.left() + m.width() / 2)
        self.assertAlmostEqual(e.start + e.length / 2, 531, delta=1)

    def test_frame_rate_from_the_analysis(self):
        from app.sticker import guess_fps
        catalog = {'formats': [{'fps': 25, 'frame_height': 360}, {'fps': 25, 'frame_height': 720}, {'fps': 50, 'frame_height': 1080}]}
        self.assertEqual(guess_fps(catalog), 25); self.assertIsNone(guess_fps({}))
        w, p, e = self.ready(); e.video_fps = 25; self.assertEqual(e.tc(10.5), '0:10:12'); self.assertIn('125 quadros', e.length_text())

    def test_thumbs_one_per_second(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import MagicMock
        w, p, e = self.ready()
        with tempfile.TemporaryDirectory() as folder:
            for i in (1, 2, 3):
                pm = QPixmap(20, 12); pm.fill(Qt.GlobalColor.red); pm.save(str(Path(folder) / f'{i:05d}.jpg'))
            e.thumbs_ready(folder, 100.0, MagicMock())
        self.assertEqual(sorted(e.timeline.thumbs), [100, 101, 102])
