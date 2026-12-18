"""v1.0.6.1: Transcrever as a conversation (mockup "Transcrever na conversa") and its new mechanics."""
import os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name, HORIZON_REDUCE_MOTION='1'); self.env.start()
    def tearDown(self): self.env.stop(); self.temp.cleanup()
    def page(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        w.navigate('transcribe'); p = w.transcription_page
        def close(): w.process = None; p.process = None; w._closing = True; w.close(); self.app.processEvents()
        self.addCleanup(close)
        calls = []
        def start(action='transcribe', job=None, external=False):
            calls.append(action); p.process = MagicMock(); p.current_action = action
        p.start = start; p.calls = calls
        return w, p

    def analyse(self, p, duration=120):
        p.chat.sent.emit('https://www.youtube.com/watch?v=TEkSiKW0kO4')
        p.metadata_event = {'title': 'Episódio', 'duration': duration, 'platform': 'YouTube'}
        p.handle_event({'event': 'metadata', 'title': 'Episódio', 'duration': duration, 'platform': 'YouTube'})
        p.handle_event({'event': 'analyzed'}); p.process = None


class Engine(unittest.TestCase):
    def test_terms_become_the_whisper_prompt(self):
        from app.transcription import terms_prompt
        self.assertIsNone(terms_prompt([])); self.assertIsNone(terms_prompt(None))
        self.assertEqual(terms_prompt(['NVIDIA', ' Hacker   News ', 'nvidia', '']), 'NVIDIA, Hacker News.')
        self.assertEqual(terms_prompt('honeypot; Matuê'), 'honeypot, Matuê.')
        self.assertLessEqual(len(terms_prompt(['palavra%d' % i for i in range(200)])), 401)

    def test_replace_in_one_or_in_every_utterance(self):
        from app import transcription_project as data
        document = dict(metadata={}, speakers={}, segments=[dict(id='0', start=0, end=1, text='a Envídia caiu'), dict(id='1', start=1, end=2, text='e a envídia subiu, Envídia!')],
                        diarization=dict(turns=[], exclusive_turns=[]))
        project = data.create(document, {}, dict(speakers=False, timecodes=False), 'a' * 32)
        self.assertEqual(data.replace_text(project, 'Envídia', 'NVIDIA', ['0']), 1)
        self.assertEqual(data.text_for(project, document['segments'][0]), 'a NVIDIA caiu')
        self.assertEqual(data.replace_text(project, 'envídia', 'NVIDIA'), 2)
        self.assertEqual(data.text_for(project, document['segments'][1]), 'e a NVIDIA subiu, NVIDIA!')
        self.assertEqual(document['segments'][1]['text'], 'e a envídia subiu, Envídia!')   # the original stays
        self.assertTrue(data.undo(project)); self.assertEqual(data.text_for(project, document['segments'][1]), 'e a envídia subiu, Envídia!')


class Conversation(Base):
    def test_link_becomes_a_message_and_the_options_come_in_the_reply(self):
        w, p = self.page()
        self.assertTrue(p.work_area.isHidden()); self.assertTrue(p.hero_bar.isHidden())
        self.analyse(p)
        self.assertEqual(p.calls, ['analyze']); self.assertEqual(len(p.chat.turns), 1)
        self.assertTrue(p.chat_options.shown); self.assertEqual(p.chat_title.text(), 'Episódio')
        p.chat_speakers.pick(1); self.assertFalse(p.identify_speakers.isChecked())
        p.chat_speakers.pick(0); self.assertTrue(p.identify_speakers.isChecked())
        p.chat_part.pick(1); self.assertTrue(p.range_enabled.isChecked()); self.assertFalse(p.chat_range.isHidden())
        p.chat_to.setText('1:30'); p.chat_to.editingFinished.emit(); self.assertEqual(p.range_end.text(), '00:01:30')
        p.chat_to.setText('1:00'); p.chat_to.textEdited.emit('1:00'); self.assertEqual(p.chat_range_note.text(), '1 min 00 s de áudio')
        p.chat_part.pick(0); self.assertFalse(p.range_enabled.isChecked())

    def test_names_and_terms_go_to_the_job_and_are_remembered(self):
        w, p = self.page(); self.analyse(p)
        p.chat_terms.field.setText('NVIDIA, Hacker News'); p.chat_terms.take(); p.chat_terms.field.setText('honeypot')
        p.chat_start.click()
        self.assertEqual(p.calls, ['analyze', 'transcribe']); self.assertEqual(p.terms, ['NVIDIA', 'Hacker News', 'honeypot'])
        self.assertTrue(p.chat_stages.shown)
        w2, p2 = self.page(); self.assertEqual(p2.chat_terms.terms, ['NVIDIA', 'Hacker News', 'honeypot'])

    def test_stages_follow_the_engine_and_a_speaker_failure_keeps_the_text(self):
        w, p = self.page(); self.analyse(p); p.chat_speakers.pick(0); p.chat_start.click()
        self.assertFalse(getattr(p.chat_stage_voices, 'skip', False))   # c036: the rows are hidden; the dots read them
        p.handle_event({'event': 'advanced_progress', 'stage': 'transcription', 'percent': 50})
        self.assertEqual(p.chat_stage_audio.mark.state, 'done'); self.assertEqual(p.chat_stage_text.mark.state, 'run')
        p.handle_event({'event': 'advanced_progress', 'stage': 'diarization', 'percent': None})
        self.assertEqual(p.chat_stage_voices.mark.state, 'run')
        p.handle_event({'event': 'speakers_failed', 'message': 'x'})
        self.assertEqual(p.chat_stage_voices.mark.state, 'fail')

    def test_the_review_opens_in_the_reply_wider(self):
        w, p = self.page(); self.analyse(p); p.chat_speakers.pick(1); p.chat_start.click()
        from app import transcription_project as data
        document = dict(metadata=dict(duration=10), speakers={}, segments=[dict(id='0', start=0, end=2, text='olá mundo', speaker_id=None, words=[])], diarization=dict(turns=[], exclusive_turns=[]))
        project = data.create(document, dict(kind='url', url='https://www.youtube.com/watch?v=TEkSiKW0kO4', title='Episódio'), dict(speakers=False, timecodes=False), 'a' * 32)
        p.project = project; p.terminal = 'completed'; p.current_action = 'transcribe'
        from app.transcription_chat import on_finished
        on_finished(p)
        # c036 (canvas "Transcrição v2"): the conversation keeps a "Transcrição de …" card; the box is a layer in front
        self.assertTrue(p.chat_review.shown); self.assertGreaterEqual(p.chat_review_box.indexOf(p.chat_done), 0)
        self.assertTrue(p.chat_layer.isAncestorOf(p.toolbox)); self.assertEqual(p.chat.cap, 760)   # c045: the conversation keeps Baixar's width
        from app.transcription_chat import open_layer, close_layer
        open_layer(p, animate=False); self.assertTrue(p.chat_layer.isVisible() or p.chat_layer_open)
        from app.transcription_chat import layer_rect
        self.assertEqual(p.toolbox.width(), layer_rect(p).width()); self.assertTrue(p.chat.thread.isHidden())   # c045: the box has its own width
        close_layer(p, animate=False); self.assertFalse(p.chat_layer_open); self.assertFalse(p.chat.thread.isHidden())
        self.assertTrue(p.chat_wide.isHidden())   # one width only (c021)

    def test_toolbox_keeps_its_arrangement_for_the_next_transcription(self):
        w, p = self.page(); box = p.toolbox
        self.assertEqual(box.layout_['cols'], [['locutores', 'fala', 'trecho'], ['player', 'search', 'text']])   # c036
        self.assertTrue(box.restore.isHidden())
        self.assertIs(box.cards['text'].content.parent() is not None, True)
        self.assertTrue(box.cards['player'].content.isAncestorOf(p.review_player))
        self.assertTrue(box.cards['text'].content.isAncestorOf(p.preview))
        self.assertTrue(box.cards['search'].content.isAncestorOf(p.search_text))
        self.assertTrue(box.cards['trecho'].content.isAncestorOf(p.clip_box))
        box.set_tool('locutores', False); box.set_tool('locutores', True); box.move('search', 1, 0); box.remove('player')
        box.layout_['widths']['fala'] = 400; box.save()
        self.assertEqual(box.layout_['cols'], [['fala', 'trecho', 'locutores'], ['search', 'text']])
        w2, p2 = self.page(); box2 = p2.toolbox
        self.assertEqual(box2.layout_['cols'], [['fala', 'trecho', 'locutores'], ['search', 'text']])
        self.assertEqual(box2.layout_['widths']['fala'], 400); self.assertFalse(box2.restore.isHidden())
        box2.remove('text'); self.assertIn('text', box2.active())   # the text always stays
        box2.reset(); self.assertEqual(box2.layout_['cols'], [['locutores', 'fala', 'trecho'], ['player', 'search', 'text']])
        w3, p3 = self.page(); self.assertTrue(p3.toolbox.is_default())

    def test_dividers_keep_the_mouse_for_the_whole_drag(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import QPoint, Qt
        w, p = self.page(); box = p.toolbox; box.setFixedSize(1040, 760); box.board.resize(1040, 700); box.relayout()
        d = box.pool[('h', 'trecho')]; before = box.cards['trecho'].height()
        QTest.mousePress(d, Qt.MouseButton.LeftButton, pos=QPoint(20, 5))
        QTest.mouseMove(d, QPoint(20, 35)); first = box.pool[('h', 'trecho')]
        QTest.mouseMove(d, QPoint(20, 65)); QTest.mouseRelease(d, Qt.MouseButton.LeftButton, pos=QPoint(20, 65))
        self.assertIs(first, d)   # the same handle all along (it was recreated - and lost the mouse - before)
        self.assertGreater(box.layout_['heights']['trecho'], before + 40)
        v = box.pool[('v', 0)]; width = box.cards['fala'].width()
        QTest.mousePress(v, Qt.MouseButton.LeftButton, pos=QPoint(5, 100)); QTest.mouseMove(v, QPoint(45, 100)); QTest.mouseMove(v, QPoint(65, 100))
        QTest.mouseRelease(v, Qt.MouseButton.LeftButton, pos=QPoint(65, 100))
        self.assertGreater(box.cards['fala'].width(), width + 40)
        w2, p2 = self.page(); self.assertEqual(p2.toolbox.layout_['heights']['trecho'], box.layout_['heights']['trecho'])

    def test_a_third_column_and_a_broken_saved_layout(self):
        from app.transcription_toolbox import clean
        self.assertEqual(clean({'cols': [['x', 'fala', 'fala'], []]})['cols'], [['fala'], ['text']])
        self.assertEqual(clean('nada')['cols'], [['locutores', 'fala', 'trecho'], ['player', 'search', 'text']])
        w, p = self.page(); box = p.toolbox
        box.move('trecho', 2, 0); self.assertEqual(len(box.layout_['cols']), 3)
        box.resize(1040, 700); box.board.resize(1040, 650); box.relayout()
        xs = [box.cards[i].geometry().x() for i in ('fala', 'player', 'trecho')]; self.assertEqual(xs, sorted(xs))

    def test_two_looks_and_tools_never_cut(self):
        w, p = self.page(); box = p.toolbox; box.setFixedSize(1040, 760); box.board.resize(1040, 700); box.relayout()
        self.assertEqual(box.look, 'cards'); box.look_buttons['panels'].click(); self.assertEqual(box.look, 'panels')
        self.assertEqual(box.cards['fala'].outer.contentsMargins().left(), 0)
        w2, p2 = self.page(); self.assertEqual(p2.toolbox.look, 'panels')   # the look is kept too
        box.move('player', 2, 0); box.relayout()
        for ident in box.active():
            card = box.cards[ident]; self.assertGreaterEqual(card.width(), card.min_width() - 1, ident)
        box.board.resize(700, 700); box.relayout()   # normal width: no room for three columns
        self.assertEqual(len(box.plan), 2); self.assertEqual(len(box.layout_['cols']), 3)   # shown folded, kept saved
        for ident in box.active():
            card = box.cards[ident]; self.assertGreaterEqual(card.width(), min(card.min_width(), 330) - 1, ident)

    def test_moving_the_player_never_cuts_the_text(self):
        w, p = self.page(); box = p.toolbox; box.setFixedSize(1040, 640); box.board.resize(1040, 580); box.relayout()
        for col, index in ((1, 0), (0, 0), (1, 1), (1, 0)):
            box.move('player', col, index); box.relayout()
            text = box.cards['text']; self.assertGreaterEqual(text.height(), text.min_height() - 1)

    def test_details_are_off_and_the_menu_lists_only_switchable_tools(self):
        from app.transcription_toolbox import clean
        self.assertEqual(clean({'cols': [['fala', 'detalhes'], ['text']]})['cols'], [['fala'], ['text']])   # an old saved layout
        w, p = self.page(); box = p.toolbox
        self.assertNotIn('detalhes', box.active()); self.assertIn('detalhes', box.cards)   # the card (the function) stays
        self.assertEqual(set(box.menu.checks), {'player', 'search', 'fala', 'trecho', 'locutores'})
        box.set_tool('detalhes', True); self.assertNotIn('detalhes', box.active())

    def test_carrying_a_card_and_dropping_it(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import QPoint, Qt
        w, p = self.page(); w.resize(1400, 900); w.show(); box = p.toolbox; box.setFixedSize(1040, 760); box.board.resize(1040, 700); box.settle()
        head = box.cards['fala'].handle; target = box.cards['search']
        QTest.mousePress(head, Qt.MouseButton.LeftButton, pos=QPoint(12, 11))
        end = head.mapFromGlobal(target.mapToGlobal(QPoint(100, target.height() - 8)))
        for i in range(1, 7): QTest.mouseMove(head, QPoint(12 + (end.x() - 12) * i // 6, 11 + (end.y() - 11) * i // 6))
        QTest.mouseRelease(head, Qt.MouseButton.LeftButton, pos=end)
        self.assertIn('fala', box.layout_['cols'][1])
        before = {i: c.geometry() for i, c in box.cards.items() if c.isVisible()}; box.relayout()
        self.assertEqual(before, {i: c.geometry() for i, c in box.cards.items() if c.isVisible()})   # nothing moves after the landing
        w.hide()

    def test_the_chat_box_rests_as_a_pill_and_wakes_up(self):
        from app import chat_widgets
        old = chat_widgets.LINE_REST; chat_widgets.LINE_REST = False; self.addCleanup(setattr, chat_widgets, 'LINE_REST', old)   # c034: the pill stays available
        w, p = self.page(); shell = p.chat; shell.resize(1200, 800); shell.set_dock(False, False)
        rester = shell.rester; shell.composer.hero = True; self.assertEqual(rester.wanted(), 0.0)   # start screen: the big box
        shell.set_dock(True, False); rester.go(1.0)
        self.assertEqual((shell.composer.width(), shell.composer.height()), (196, 34)); self.assertTrue(shell.composer.field.isHidden())
        thread = shell.thread.geometry(); rester.go(0.0)
        self.assertEqual(shell.composer.height(), 58); self.assertEqual(shell.thread.geometry(), thread)   # nothing above moves
        rester.go(1.0); rester.wake(); self.assertEqual(rester.rest, 0.0); self.assertFalse(shell.composer.field.isHidden())
        from unittest import mock
        from PySide6.QtCore import QPoint
        r = rester.open_rect
        w.resize(1300, 900); w.show(); shell.composer.hero = False; shell.resize(1200, 800); shell.place(); r = rester.open_rect
        with mock.patch('PySide6.QtGui.QCursor.pos', return_value=shell.mapToGlobal(QPoint(r.center().x(), r.top() - 120))):
            shell.composer.field.clearFocus(); rester.hold_until = 0
            self.assertEqual(rester.wanted(), 1.0)   # over the player/the text: the box stays a pill
        with mock.patch('PySide6.QtGui.QCursor.pos', return_value=shell.mapToGlobal(QPoint(r.center().x(), r.center().y()))):
            self.assertEqual(rester.wanted(), 0.0)   # at the box's own height: it opens
        w.hide()

    def test_names_and_terms_live_inside_the_options_card(self):
        # c036 (canvas "Transcrição v2"): no folded line - the field is part of the options card
        w, p = self.page(); self.analyse(p)
        self.assertTrue(p.chat_terms_inside.isAncestorOf(p.chat_terms)); self.assertTrue(p.chat_engine.isHidden())
        self.assertTrue(p.chat_terms_card.isHidden())
        p.chat_terms.add('NVIDIA'); self.assertEqual(p.chat_terms.terms[-1], 'NVIDIA')

    def test_box_border_does_not_flow_while_working(self):
        from app import chat_widgets
        self.assertFalse(chat_widgets.FLOW_BORDER)
        w, p = self.page(); p.chat.composer.set_busy(True); self.assertFalse(p.chat.composer.timer.isActive())


if __name__ == '__main__':
    unittest.main()
