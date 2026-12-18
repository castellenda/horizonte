"""v1.0.6.1 c028 - option A ("Tecla iluminada") look, chat balloons, the link box that keeps its centre (no light),
H.264 before AV1, Imagens unmarked with Selecionar tudo / Desmarcar tudo, the player's note when no picture comes."""
import os, tempfile, unittest
from unittest.mock import MagicMock, patch

from PySide6.QtWidgets import QApplication


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name, HORIZON_REDUCE_MOTION='1'); self.env.start()
    def tearDown(self): self.env.stop(); self.temp.cleanup()
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        def close(): w.process = None; w._closing = True; w.close(); self.app.processEvents()
        self.addCleanup(close)
        return w


class Formats(unittest.TestCase):
    def catalog(self, *formats):
        return {'formats': [dict(format_id=str(i), has_video=True, has_audio=False, ext='mp4', selection_rank=10 - i, **f) for i, f in enumerate(formats)]}

    def test_h264_before_av1_at_the_same_size(self):
        from app.catalog import available_formats
        c = self.catalog(dict(height=1080, fps=30, vcodec='av01.0.08M.08'), dict(height=1080, fps=30, vcodec='vp09.00.40.08'), dict(height=1080, fps=30, vcodec='avc1.640028'))
        self.assertTrue(available_formats(c, 'video', 'mkv', 1080)[0]['vcodec'].startswith('avc1'))
        self.assertTrue(available_formats(c, 'video', 'mp4', 1080)[0]['vcodec'].startswith('avc1'))

    def test_av1_when_it_is_the_only_one_at_that_size(self):
        from app.catalog import available_formats
        c = self.catalog(dict(height=2160, fps=30, vcodec='av01.0.12M.08'), dict(height=1080, fps=30, vcodec='avc1.640028'))
        self.assertEqual(available_formats(c, 'video', 'mp4')[0]['height'], 2160)   # the chosen quality is kept

    def test_frame_rate_is_kept_before_the_codec(self):
        from app.catalog import available_formats
        c = self.catalog(dict(height=1080, fps=60, vcodec='av01.0.09M.08'), dict(height=1080, fps=30, vcodec='avc1.640028'))
        self.assertEqual(available_formats(c, 'video', 'mp4', 1080)[0]['fps'], 60)


class Look(Base):
    def test_option_a_keys_in_the_style(self):
        from app import theme
        old = theme.REFERO; theme.REFERO = False; self.addCleanup(setattr, theme, 'REFERO', old)   # c034: the lit keys stay available
        style = theme.build_style()
        self.assertIn('QPushButton#pillSmallPrimary', theme.tecla_style(theme.DARK))
        self.assertIn('qlineargradient', style); self.assertIn('QFrame#segTrack', style)

    def test_balloons(self):
        from app.chat_widgets import Bubble, ReplyText
        from app import theme
        old = theme.REFERO; theme.REFERO = False; self.addCleanup(setattr, theme, 'REFERO', old)   # c034: the tailed balloon stays available
        bubble = Bubble(); bubble.set_link('YouTube', 'https://www.youtube.com/watch?v=x')
        self.assertEqual(bubble.layout().contentsMargins().right(), 14 + Bubble.TAIL)   # room for the tail
        reply = ReplyText('Achei o vídeo. Como você quer baixar?'); reply.resize(600, 40); reply.grab()
        self.assertEqual(reply.objectName(), 'replyText'); self.assertEqual(reply.contentsMargins().left(), ReplyText.TAIL + 12)   # c045: the link balloon's room
        from app.chat_download import text_label
        self.assertIsInstance(text_label('x'), ReplyText); self.assertNotIsInstance(text_label('x', 'cardTitle'), ReplyText)


class LinkBox(Base):
    def test_the_box_keeps_its_centre_and_opens_to_the_card_width(self):
        from app import chat_widgets
        old = chat_widgets.LINE_REST; chat_widgets.LINE_REST = False; self.addCleanup(setattr, chat_widgets, 'LINE_REST', old)   # c034: the pill stays available
        self.assertFalse(chat_widgets.GROW_GLOW)   # the light around the growing box is off
        w = self.window(); w.resize(1300, 900); w.navigate('transcribe'); shell = w.transcription_page.chat
        shell.resize(1200, 800); shell.set_dock(True, False); shell.composer.hero = False
        rester = shell.rester; rester.go(0.0); shell.place()
        open_ = shell.composer.geometry(); self.assertEqual(open_.width(), chat_widgets.ComposerRest.OPEN_W)
        rester.go(1.0); pill = shell.composer.geometry()
        self.assertEqual((pill.width(), pill.height()), (196, 34))
        self.assertLessEqual(abs(pill.center().x() - open_.center().x()), 1); self.assertLessEqual(abs(pill.center().y() - open_.center().y()), 1)
        rester.go(.5); half = shell.composer.geometry()
        self.assertLessEqual(abs(half.center().y() - open_.center().y()), 1)   # never slides up or down
        self.assertEqual(shell.composer.glow if hasattr(shell.composer, 'glow') else 0.0, 0.0)


class Images(Base):
    def test_photos_come_unmarked_with_select_all_and_clear(self):
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice
        from PySide6.QtGui import QColor, QImage
        def picture():
            image = QImage(40, 50, QImage.Format.Format_RGB32); image.fill(QColor('#3DDC97'))
            data = QByteArray(); buffer = QBuffer(data); buffer.open(QIODevice.OpenModeFlag.WriteOnly); image.save(buffer, 'JPG'); return bytes(data)
        w = self.window(); w.navigate('images'); page = w.images_page
        page.url.setText('https://www.instagram.com/p/C1abcDEF_gh/')
        page.show_analysis(dict(source='instagram', url='https://www.instagram.com/p/C1abcDEF_gh/', id='C1abcDEF_gh', author='fulano', title='t',
                                images=[dict(index=i, url='https://x/%d.jpg' % i, width=40, height=50, format='jpg', data=picture()) for i in (1, 2, 3)]))
        self.assertFalse(any(t.isChecked() for t in page.tiles)); self.assertFalse(page.ig_save.isEnabled())
        if getattr(page, 'chat', None) is not None:
            self.assertEqual(page.pick_buttons['all'].text(), 'Selecionar tudo'); self.assertEqual(page.pick_buttons['none'].text(), 'Desmarcar tudo')
            self.assertFalse(page.pick_buttons['all'].isHidden()); self.assertTrue(page.pick_buttons['image'].isHidden())
        page.pick_buttons['all'].click(); self.assertTrue(all(t.isChecked() for t in page.tiles)); self.assertTrue(page.ig_save.isEnabled())
        page.pick_buttons['none'].click(); self.assertFalse(any(t.isChecked() for t in page.tiles))

    def test_preview_fits_inside_the_card(self):
        w = self.window(); w.resize(1300, 900); w.navigate('images'); page = w.images_page
        if getattr(page, 'chat', None) is None: self.skipTest('no conversation')
        page.layout_content()
        self.assertLessEqual(page.preview.width(), page.content_width() - 34)


class Player(Base):
    def test_a_note_when_the_sound_plays_without_a_picture(self):
        from app.inline_player import InlinePlayer
        player = InlinePlayer(os.path.join(self.temp.name, 'v.mp4'))
        player.player = MagicMock(); player.started = True; player.duration = 10000
        player.moved(2500)
        self.assertIn('Mostrar na pasta', player.poster.note); self.assertFalse(player.poster.isHidden())
        other = InlinePlayer(os.path.join(self.temp.name, 'w.mp4')); other.player = MagicMock(); other.started = True; other.got_frame = True
        other.moved(2500); self.assertEqual(other.poster.note, '')


if __name__ == '__main__':
    unittest.main()
