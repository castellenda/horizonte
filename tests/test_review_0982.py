import copy
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from app.ui import STYLE
from app import transcription_project as data
from app.review_check_0982 import usability_checks
import test_review_096 as base


class Usability0982(base.SelectionUI):
    def setUp(self):
        import os; from unittest.mock import patch; classic=patch.dict(os.environ,HORIZON_TRANSCRIBE_CLASSIC='1'); classic.start(); self.addCleanup(classic.stop)   # classic Transcrever screen
        super().setUp();self.w.setStyleSheet(STYLE)

    def test_source_and_frozen_shared_contract(self):
        p=self.load();self.w.show();self.w.navigate('transcribe');report={}
        usability_checks(self.w,p,Path(self.temp.name),report,lambda:QTest.qWait(35))
        self.assertTrue(all(report.values()))

    def test_enter_shift_enter_and_inline_keyboard_confirmation(self):
        p=self.load();self.w.show();self.w.navigate('transcribe')
        p.search_text.setText('café');p.search_text.setFocus();self.assertEqual(len(p.search_hits),2)
        QTest.keyClick(p.search_text,Qt.Key.Key_Return);self.assertEqual(p.search_active,1)
        QTest.keyClick(p.search_text,Qt.Key.Key_Return,Qt.KeyboardModifier.ShiftModifier);self.assertEqual(p.search_active,0)
        p.advanced_fold.setChecked(True);QTest.qWait(40)
        key=next(iter(p.participant_fields));field=p.participant_fields[key]
        field.setFocus();field.selectAll();QTest.keyClicks(field,'Pedro');QTest.keyClick(field,Qt.Key.Key_Return)
        self.assertEqual(data.name(p.project,key),'Pedro')
        field.setFocus();field.selectAll();QTest.keyClicks(field,'Paulo');p.search_text.setFocus();QTest.qWait(20)
        self.assertEqual(data.name(p.project,key),'Paulo')

    def test_long_transcript_and_cross_segment_phrase(self):
        p=self.load();doc=p.project['document'];row=doc['segments'][0]
        doc['segments']=[dict(copy.deepcopy(row),id=str(n),start=n*60,end=n*60+1,text='café filme 🙂 fim.') for n in range(1500)]
        p.render_project();before=copy.deepcopy(p.project)
        p.search_text.setText('filme');self.assertEqual(len(p.search_hits),1500)
        p.find_in_text(-1);self.assertEqual(p.search_active,1499);p.find_in_text()
        self.assertEqual(p.search_active,0);self.assertEqual(p.project,before)
        p.search_text.clear();self.assertEqual(p.search_count.text(),'');self.assertFalse(p.search_next.isEnabled())

    def test_project_switch_does_not_keep_unconfirmed_name(self):
        p=self.load();field=next(iter(p.participant_fields.values()));field.setText('Não confirmado');field.setModified(True)
        other=copy.deepcopy(p.project);other['id']='c'*32;data.rename(other,next(iter(other['document']['speakers'])),'Outro nome')
        path=Path(self.temp.name)/'other.json';data.save(other,path);p.load_project(path)
        self.assertEqual(next(iter(p.participant_fields.values())).text(),'Outro nome')

    def test_phrase_across_body_segments_and_stale_inline_focus(self):
        p=self.load();p.search_text.setText('fim. Outra');self.assertEqual(len(p.search_hits),1)
        p.search_text.setText('Locutor');self.assertEqual(p.search_hits,[])
        key=next(iter(p.participant_fields));field=p.participant_fields[key]
        field.setText('Rascunho');field.setModified(True)
        data.rename(p.project,key,'Nome externo');field.editingFinished.emit()
        self.assertEqual(data.name(p.project,key),'Nome externo');self.assertEqual(field.text(),'Nome externo')
        count=len(p.project['history']);field.editingFinished.emit();self.assertEqual(len(p.project['history']),count)

    def test_more_than_four_detected_names_scroll_without_loss(self):
        p=self.load();self.w.show();self.w.navigate('transcribe');p.advanced_fold.setChecked(True)
        for n in range(4,14):p.project['document']['speakers'][f'speaker_{n:02}']={}
        p.render_project();p.rename_fold.setChecked(True)  # r3+: rename list is folded by default
        self.w.resize(1100,800);QTest.qWait(60);p.update_layout_size();QTest.qWait(60)
        self.assertEqual(len(p.participant_fields),13)
        self.assertGreater(p.participant_scroll.verticalScrollBar().maximum(),0)
        p.participant_scroll.ensureWidgetVisible(list(p.participant_fields.values())[-1])
        self.assertGreater(p.participant_scroll.verticalScrollBar().value(),0)
        p.participant_scroll.resize(230,p.participant_scroll.height());p.layout_participants()
        self.assertEqual(p.participant_columns,1)
