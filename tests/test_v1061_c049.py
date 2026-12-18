"""v1.0.6.1 c049 (05/12) - the transcribed video's card jumped when going back to the conversation after the box had
opened while another tab was on: the conversation's picture behind the box was taken before the page was laid out.
Now it is taken again, laid out, when the page comes back and when the box closes."""
import os
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QLabel

import tests.test_v1061_c038 as c038


def wait(ms):
    from PySide6.QtTest import QTest
    QTest.qWait(ms)


class Back(c038.Transcription):
    def test_box_opened_on_another_tab_pictures_the_conversation_again(self):
        from app import transcription_chat as tc
        w, p = self.page(); w.resize(1100, 800); w.show(); self.app.processEvents()
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path)); tc.close_layer(p, animate=False)
        w.navigate('download'); self.app.processEvents()
        tc.open_layer(p, animate=False)                     # the box opens while Baixar is on screen
        p.chat.thread.widget().layout().addWidget(QLabel('chegou enquanto a página estava escondida'))
        old = p.chat_back.pixmap.cacheKey()
        w.navigate('transcribe'); wait(50)
        self.assertNotEqual(p.chat_back.pixmap.cacheKey(), old)                  # pictured again on the way back
        self.assertEqual(p.chat_back.size(), p.chat.thread.size())

    def test_closing_pictures_the_conversation_as_it_is(self):
        from app import transcription_chat as tc
        w, p = self.page(); w.resize(1100, 800); w.show(); self.app.processEvents()
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path)); tc.close_layer(p, animate=False)
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            tc.open_layer(p); wait(800)
            with patch.object(tc, 'refresh_back', wraps=tc.refresh_back) as again:
                tc.close_layer(p); wait(30)
            again.assert_called()
            wait(800)
        self.assertTrue(p.chat.thread.isVisible())
