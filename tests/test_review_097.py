import copy,tempfile,unittest,wave
from pathlib import Path
from PySide6.QtCore import Qt,QPoint
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from app import transcription_project as data
from test_review_096 import aligned
import test_companion_queue as base


class UX097(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    def setUp(self):
        import os; from unittest.mock import patch; classic=patch.dict(os.environ,HORIZON_TRANSCRIBE_CLASSIC='1'); classic.start(); self.addCleanup(classic.stop)   # classic Transcrever screen
        base.CompanionQueue.setUp(self)
        from app.ui import STYLE
        self.w.setStyleSheet(STYLE)
    tearDown=base.CompanionQueue.tearDown
    def load(self):
        p=self.w.transcription_page;value=aligned();path=Path(self.temp.name)/'result.json'
        audio=Path(self.temp.name)/'sample.wav'
        with wave.open(str(audio),'wb') as stream:stream.setparams((1,2,16000,0,'NONE',''));stream.writeframes(b'\0\0'*16000)
        value['source']=dict(file=str(audio));data.save(value,path);p.load_project(path);return p

    def test_plain_click_after_free_selection_always_uses_displayed_block(self):
        p=self.load();second=p.review_spans[1];cursor=p.preview.textCursor()
        cursor.setPosition(second['start']);cursor.setPosition(second['start']+5,QTextCursor.MoveMode.KeepAnchor);p.preview.setTextCursor(cursor)
        self.assertIsNotNone(p.active_range)
        cursor.clearSelection();cursor.setPosition(second['start']+8);p.preview.setTextCursor(cursor)
        self.assertIsNone(p.active_range);self.assertEqual(p.review_ids,['1','2'])
        self.assertEqual((p.review_player.context['start'],p.review_player.context['end']),(300,303))

    def test_uncertain_selection_cannot_silently_play_another_interval(self):
        p=self.load();p.project['document']['segments'][0]['words']=[];p.render_project();span=p.review_spans[0]
        cursor=p.preview.textCursor();cursor.setPosition(span['start']);cursor.setPosition(span['start']+2,QTextCursor.MoveMode.KeepAnchor);p.preview.setTextCursor(cursor)
        # r6 (03/11): without word timings the selection plays the touched phrase's real limits
        # and says it is approximate (it used to be blocked) - never an invented interval.
        self.assertFalse(p.active_range['precise']);self.assertTrue(p.active_range['approximate'])
        self.assertTrue(p.review_player.selection_playable);self.assertIn('Aproximado',p.selection_info.text())
        row=p.project['document']['segments'][0]
        self.assertEqual((p.review_player.context['start'],p.review_player.context['end']),(row['start'],row['end']))
        cursor=p.preview.textCursor();cursor.clearSelection();cursor.setPosition(p.review_headers[0]['start']+1);p.preview.setTextCursor(cursor);self.assertTrue(p.review_player.selection_playable);self.assertTrue(p.listen_button.isEnabled())
        self.assertIsNone(p.active_range)

    def test_old_clip_cannot_be_played_after_a_new_selection(self):
        p=self.load();player=p.review_player;player.clip=Path(p.project['source']['file']);player.loaded_key=('old',)
        player.play_loaded();self.assertFalse(player.device.opened)
        self.assertFalse(player.playing)

    def test_layout_has_compact_breakpoints_and_no_horizontal_clipping(self):
        self.w.show();self.w.navigate('transcribe');p=self.load();p.advanced_fold.setChecked(True)
        for width,height,mode in ((1672,1040,'two'),(1448,900,'two'),(1100,760,'two'),(850,600,'two')):  # r3+: settings | text; v1.0.6: no sidebar, 850 px now fits both
            self.w.resize(width,height);QTest.qWait(40);p.update_layout_size();QTest.qWait(40)
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.input_scroller);QTest.qWait(40);p.update_layout_size();QTest.qWait(40)
            self.assertEqual(p.layout_mode,mode);self.assertEqual(p.horizontalScrollBar().maximum(),0)
            self.assertLessEqual(p.input_scroller.widget().width(),p.input_scroller.viewport().width())  # r3+: inspector content fits its scroller
            self.assertGreater(p.preview.height(),100)  # r3+: progress and text share the right panel; the text keeps room
            self.assertTrue(p.review_mode.isHidden());self.assertFalse(hasattr(p.review_player,'image'))
            self.assertLessEqual(p.preview.width(),p.text_card.width())
            for control in (p.source,p.start_button,p.speaker_select,p.merge_button):
                if not control.isVisibleTo(p.input_panel):continue
                x=control.mapTo(p.input_panel,QPoint()).x();self.assertGreaterEqual(x,0);self.assertLessEqual(x+control.width(),p.input_panel.width(),(width,control.objectName(),control.text() if hasattr(control,'text') else type(control).__name__))

    def test_long_names_remain_complete_in_medium_and_small_windows(self):
        self.w.show();self.w.navigate('transcribe');p=self.load();p.advanced_fold.setChecked(True)
        text='Participante com nome completo longo para não truncar a identificação e permitir leitura integral'
        data.rename(p.project,'speaker_01',text);p.render_project()
        for width in (1672,1100,850):
            self.w.resize(width,800);QTest.qWait(40);p.update_layout_size();QTest.qWait(40)
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.input_scroller);QTest.qWait(40);p.update_layout_size();QTest.qWait(40)
            field=p.participant_fields['speaker_01']
            self.assertEqual(field.text(),text);self.assertFalse(field.isHidden())
            self.assertEqual(field.toolTip(),text);self.assertGreaterEqual(field.width(),70)

    def test_actions_follow_options_without_stretch_gap(self):
        p=self.load();p.advanced_fold.setChecked(True);self.w.resize(1672,1040);self.w.show();self.app.processEvents();p.update_layout_size();self.app.processEvents()
        # The previous expanding spacer separated these controls by hundreds of pixels.
        last=p.undo_button if p.undo_button.isVisibleTo(p.input_panel) else p.speaker_box
        self.assertLess(p.start_button.mapTo(p.input_panel,QPoint()).y()-(last.mapTo(p.input_panel,QPoint()).y()+last.height()),45)
