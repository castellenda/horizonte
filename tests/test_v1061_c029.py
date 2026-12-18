"""v1.0.6.1 c029 - Horizon "types" its replies (three dots only while it really waits, then the balloon opens to the
sentence and the text is revealed), the folder's name is a link, Imagens answers in the conversation with one message
that is rewritten at every save, no permission text, the send key always green, no dark tray behind the cards."""
import os, tempfile, unittest
from unittest.mock import patch

from PySide6.QtCore import QPointF, Qt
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


class Balloon(Base):
    def test_dots_then_the_sentence(self):
        from app.chat_widgets import ReplyText
        label = ReplyText(); label.resize(600, 40); label.start_typing()
        self.assertTrue(label.typing); self.assertEqual(label.balloon_width(), ReplyText.DOTS_W); label.grab()
        label.say('Achei o vídeo. Como você quer baixar?')
        self.assertFalse(label.typing); self.assertEqual(label.text(), 'Achei o vídeo. Como você quer baixar?')
        self.assertGreater(label.balloon_width(), ReplyText.DOTS_W); self.assertLessEqual(label.balloon_width(), 600); label.grab()
        label.setText('')   # an empty reply paints nothing
        self.assertEqual(label.natural_width(), 0); label.grab()

    def test_the_folder_name_is_a_link(self):
        from app.chat_widgets import ReplyText
        clicked = []
        label = ReplyText(); label.resize(500, 40); label.say('Pronto. Salvo em ', 'Downloads', '.', on_link=lambda: clicked.append(1))
        self.assertEqual(label.text(), 'Pronto. Salvo em Downloads.')
        doc = label.document(); area = label.contentsRect()
        x = None
        for px in range(0, area.width()):
            if doc.documentLayout().anchorAt(QPointF(px, 8)): x = px; break
        self.assertIsNotNone(x)
        self.assertTrue(label.link_at(QPointF(area.left() + x + 2, area.top() + 8)))
        self.assertFalse(label.link_at(QPointF(area.left() + 2, area.top() + 8)))
        from PySide6.QtTest import QTest
        from PySide6.QtCore import QPoint
        QTest.mouseClick(label, Qt.MouseButton.LeftButton, pos=QPoint(area.left() + x + 2, area.top() + 8))
        self.assertEqual(clicked, [1])


class Flows(Base):
    def test_the_reply_types_while_the_link_is_analysed(self):
        w = self.window(); w.navigate('transcribe'); shell = w.transcription_page.chat
        shell.begin('YouTube', 'https://www.youtube.com/watch?v=x')
        self.assertTrue(shell.turn.intro_label.typing)   # three dots in the reply's balloon
        self.assertTrue(shell.turn.intro.shown)
        shell.answered(); shell.intro_label.setText('Achei o áudio. Como você quer transcrever?')
        self.assertFalse(shell.turn.intro_label.typing)

    def test_images_answer_in_the_conversation_once(self):
        from app import images_chat
        w = self.window(); page = w.images_page
        if getattr(page, 'chat', None) is None: self.skipTest('no conversation')
        self.assertTrue(page.ig_note.isHidden())   # no permission text
        page.chat.begin('Instagram', 'https://www.instagram.com/p/x/')
        images_chat.saving(page); turn = page.chat.turn
        self.assertTrue(turn.saved_label.typing)
        folder = os.path.join(self.temp.name, 'Imagens')
        images_chat.saved(page, 1, 0, 0, folder, self.temp.name)
        self.assertEqual(turn.saved_label.text(), '1 imagem salva em Imagens.'); self.assertEqual(turn.saved_label.parts[1], 'Imagens')
        images_chat.saving(page); images_chat.saved(page, 2, 0, 0, folder, self.temp.name)
        self.assertEqual(turn.saved_label.text(), '3 imagens salvas em Imagens.')   # the same message, rewritten with the total
        self.assertEqual(sum(1 for c in turn.findChildren(type(turn.saved_label)) if c is turn.saved_label), 1)
        self.assertTrue(page.status_host.isHidden())   # nothing written on top of the card


class Looks(Base):
    def test_send_key_always_green_and_no_tray(self):
        from app import transcription_toolbox
        from app.chat_widgets import Composer
        self.assertFalse(transcription_toolbox.TRAY)
        box = Composer('x', ''); box.field.setText(''); box.refresh_send()
        from app import theme
        self.assertIn('QPushButton#composerSend, QPushButton#composerSend[ready="true"]', theme.build_style()); self.assertEqual(type(box.send_button).__name__, 'SendKey')


if __name__ == '__main__':
    unittest.main()
