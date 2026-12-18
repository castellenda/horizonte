"""v1.0.6.1 c039 - canvas "Transcrever: largura do Baixar até a primeira transcrição" (approved 01/12).

Transcrever starts at the same width as Baixar and Imagens; the conversation widens only when the first transcription
is ready (together with the card turning into the result and growing into the box) and then stays wide - a new link in
the same conversation does not narrow it again. A new conversation starts at Baixar's width again."""
import os
from pathlib import Path
from unittest.mock import patch

import tests.test_v1061_c036 as c036


class Width(c036.Base):
    def page(self):
        w = self.window(); w.navigate('transcribe'); return w, w.transcription_page

    def test_starts_at_baixar_width(self):
        from app.chat_shell import COLUMN
        from app.chat_download import COLUMN as BAIXAR
        w, p = self.page(); self.assertEqual(p.chat.cap, COLUMN); self.assertEqual(COLUMN, BAIXAR)
        self.assertEqual(w.chat_download.cap, p.chat.cap) if hasattr(w.chat_download, 'cap') else None

    # c045 (02/12): the box opens as its own layer, so the conversation no longer widens - it keeps Baixar's width
    def test_keeps_baixar_width_after_the_first_transcription(self):
        from app import transcription_chat as tc
        from app.chat_shell import COLUMN
        w, p = self.page()
        with patch.object(p, 'start', lambda *a, **k: None): tc.begin(p, 'url', 'https://www.youtube.com/watch?v=abc')
        self.assertEqual(p.chat.cap, COLUMN)
        path = Path(self.temp.name) / 'p.json'; self.project(path); p.load_project(str(path))
        self.assertEqual(p.chat.cap, COLUMN)
        self.assertEqual(tc.layer_rect(p).width(), max(320, min(p.chat.width() - 48, tc.BOX_W)))   # the box keeps its room

    def test_show_review_does_not_widen(self):
        source = (Path(__file__).resolve().parent.parent / 'app' / 'transcription_chat.py').read_text(encoding='utf-8')
        review = source[source.index('def show_review('):source.index('def shelve_review(')]
        self.assertNotIn('set_wide(True)', review)
