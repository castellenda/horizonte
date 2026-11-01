import copy,unittest
from PySide6.QtCore import QPoint
from PySide6.QtTest import QTest
from app import review_selection as ranges,transcription_project as data
from test_review_096 import aligned,SelectionUI


class PartialAlignment(unittest.TestCase):
    def select(self,p):
        _,spans,*_=data.render_review(p)
        return ranges.selection(p,spans,spans[0]['start'],spans[0]['end'])
    def test_interior_low_score_uses_reliable_edges(self):
        p=aligned();p['document']['segments'][0]['words'][1]['alignment_score']=0
        v=self.select(p);self.assertTrue(v['precise']);self.assertTrue(v['partial'])
        self.assertEqual((v['start'],v['end']),(300,301))
    def test_missing_interior_timestamps_and_word_preserve_bounds(self):
        for missing in ('time','word'):
            p=aligned();words=p['document']['segments'][0]['words']
            if missing=='time':words[1]['start']=words[1]['end']=None
            else:words.pop(1)
            self.assertTrue(self.select(p)['precise'])
    def test_unreliable_edges_cannot_be_replaced_with_nearby_word(self):
        for edge in (0,-1):
            p=aligned();p['document']['segments'][0]['words'][edge]['start']=None
            v=self.select(p);self.assertFalse(v['precise'])
            original=copy.deepcopy(p['document']);ranges.replace(p,v,'correção')
            self.assertEqual(p['document'],original)
    def test_backwards_or_overlapping_reliable_words_are_rejected(self):
        p=aligned();p['document']['segments'][0]['words'][2]['start']=300.1
        self.assertFalse(self.select(p)['precise'])
    def test_missing_unrelated_word_mapping_is_conservative(self):
        p=aligned();p['document']['segments'][0]['words'][1]['text']='not in transcript'
        self.assertFalse(self.select(p)['precise'])


class Cards098(SelectionUI):
    def test_independent_cards_fold_fields_and_expected_job_value(self):
        self.w.show();self.w.navigate('transcribe');p=self.load()
        for width in (1672,1100,850,1100,1672):
            self.w.resize(width,800)
            for expanded in (False,True,False):
                p.advanced_fold.setChecked(expanded);QTest.qWait(40);p.update_layout_size();QTest.qWait(40)
                if p.tabbed:p.compact_tabs.setCurrentWidget(p.input_scroller);QTest.qWait(40)
                for c in (p.language,p.device,p.output,p.destination):self.assertEqual(c.height(),28)  # r3+ compact fields
                for card in (p.source_card,p.settings_card,p.action_card):self.assertIs(card.parentWidget(),p.input_panel)
                gap=p.action_card.y()-(p.settings_card.y()+p.settings_card.height())
                self.assertLessEqual(gap,12);self.assertGreaterEqual(gap,0)
        self.assertFalse(p.expected_speakers.isEditable());p.identify_speakers.setChecked(True)
        self.assertGreaterEqual(p.expected_speakers.width(),110)
        for count in (0,1,2,3,4):
            p.expected_speakers.setValue(count);self.assertEqual(p.advanced_settings()['speakers_expected'],count)
    def test_equal_actions_and_context_buttons_keep_semantics(self):
        self.w.show();self.w.navigate('transcribe');p=self.load();self.w.resize(1672,1000);QTest.qWait(80)
        buttons=(p.open_result_button,p.save_result_button,p.export_result_button)
        self.assertEqual(len({b.height() for b in buttons}),1)
        self.assertLessEqual(max(b.width() for b in buttons)-min(b.width() for b in buttons),1)
        self.assertFalse(hasattr(p.review_player,'frame_button'));self.assertFalse(hasattr(p.review_player,'image'))
        control=p.review_player.context_options
        for index,seconds in ((1,2),(0,0)):
            control.buttons[index].click();self.assertEqual(control.currentData(),seconds)
            self.assertTrue(control.buttons[index].isChecked());self.assertFalse(control.buttons[1-index].isChecked())
