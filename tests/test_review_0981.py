import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QPoint,Qt
from PySide6.QtTest import QTest
from PySide6.QtGui import QDesktopServices,QTextCursor
from PySide6.QtWidgets import QPushButton,QFileDialog
from app import transcription_project as data
from app.ui import STYLE
import test_review_096 as base


class Corrections0981(base.SelectionUI):
    def setUp(self):
        super().setUp();self.w.setStyleSheet(STYLE)

    def test_full_timecode_edit_preserves_other_rows_originals_and_exports(self):
        p=self.load();before=copy.deepcopy(p.project['document']);p.focus_identifiers(['1','2'])
        self.assertFalse(p.revision_text.isReadOnly());self.assertFalse(p.apply_text_button.isEnabled())
        text=p.revision_text.toPlainText();p.revision_text.setPlainText('   ');self.assertFalse(p.apply_text_button.isEnabled())
        p.revision_text.setPlainText(text);self.assertFalse(p.apply_text_button.isEnabled())
        p.revision_text.setFocus();QTest.keyClick(p.revision_text,Qt.Key.Key_End,Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(p.revision_text,' corrigido');self.assertTrue(p.apply_text_button.isEnabled())
        with patch.object(p,'start',side_effect=AssertionError('No ML during editing')):p.apply_text_button.click()
        self.assertEqual(p.project['document'],before)
        self.assertEqual(data.text_for(p.project,p.project['document']['segments'][0]),text+' corrigido')
        self.assertEqual(data.text_for(p.project,p.project['document']['segments'][1]),'')
        self.assertEqual(data.text_for(p.project,p.project['document']['segments'][2]),before['segments'][2]['text'])
        self.assertFalse(p.apply_text_button.isEnabled());p.save_project();p.load_project(p.project_path)
        self.assertIn(text+' corrigido',p.preview.toPlainText())
        for kind in ('txt','srt','vtt','json'):
            target=Path(self.temp.name)/('out.'+kind);data.export(p.project,target,kind)
            self.assertIn('corrigido',target.read_text(encoding='utf-8'))
        p.undo_review();self.assertEqual(p.project['document'],before)

    def test_pending_full_draft_survives_navigation_and_save(self):
        p=self.load();p.focus_identifiers(['1','2']);p.revision_text.setPlainText('Um parágrafo corrigido.')
        p.focus_identifiers(['3']);p.focus_identifiers(['1','2'])
        self.assertEqual(p.revision_text.toPlainText(),'Um parágrafo corrigido.')
        p.save_project();p.load_project(p.project_path);self.assertIn('Um parágrafo corrigido.',p.preview.toPlainText())

    def test_repeated_paragraph_text_is_targeted_by_ids(self):
        p=self.load();rows=p.project['document']['segments'];rows[2]['text']=rows[0]['text'];p.render_project()
        p.focus_identifiers(['3']);p.revision_text.setPlainText('Somente a última fala.');p.apply_text_button.click()
        self.assertEqual(data.text_for(p.project,rows[0]),rows[0]['text'])
        self.assertEqual(data.text_for(p.project,rows[2]),'Somente a última fala.')

    def test_manual_limit_does_not_truncate_automatic_results(self):
        p=self.load();p.identify_speakers.setChecked(True)
        self.assertEqual([p.expected_speakers.itemData(i) for i in range(p.expected_speakers.count())],[0,1,2,3,4])
        for value in range(5):p.expected_speakers.setValue(value);self.assertEqual(p.advanced_settings()['speakers_expected'],value)
        for count in range(3,8):p.project['document']['speakers'][f'speaker_{count:02}']=dict(id=f'speaker_{count:02}')
        p.render_project();self.assertEqual(p.speaker_select.count(),7)

    def test_folder_commands_share_operation_and_project_reopen_is_reachable(self):
        p=self.load();self.w.show();self.w.navigate('transcribe');QTest.qWait(30)
        with patch.object(QDesktopServices,'openUrl',return_value=True) as opened:
            p.folder_button.click();first=opened.call_args.args[0].toLocalFile()
            p.open_result_button.click();self.assertEqual(opened.call_args.args[0].toLocalFile(),first)
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(p.project_path),'')),patch.object(p,'start',side_effect=AssertionError('No inference')):
            p.reopen_button.click();self.assertIsNotNone(p.project)
        self.assertEqual(len(p.review_toolbar.findChildren(QPushButton)),3)

    def test_responsive_alignment_controls_and_ring_ink(self):
        p=self.load();self.w.show();self.w.navigate('transcribe')
        for width in (1672,1100,850,1672):
            self.w.resize(width,1000);QTest.qWait(50);p.update_layout_size();QTest.qWait(50)
            # r3+: settings on the left, progress/text on the right - no shared top edge any more.
            self.assertGreaterEqual(p.ring.width(),40)  # r3+ compact ring
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.review_scroller);QTest.qWait(40);p.update_layout_size();QTest.qWait(40)
            self.assertFalse(hasattr(p,'full_range_button'))
            self.assertEqual(p.review_player.context_options.layout().spacing(),p.review_player.layout().spacing()+1)
            self.assertFalse(hasattr(p.review_player,'stop_button'));self.assertEqual(p.review_player.speed_button.text(),'1×')
        p.ring.present(100,'completed');img=p.ring.grab().toImage();points=[]
        for y in range(img.height()):
            for x in range(img.width()):
                c=img.pixelColor(x,y)
                if c.alpha()>200 and min(c.red(),c.green(),c.blue())>=225 and ((x-img.width()/2)**2+(y-img.height()/2)**2)**.5<img.width()/2-4:points.append((x,y))  # r3+: neutral ink inside the 40 px ring
        self.assertTrue(points)
        self.assertLessEqual(abs((min(x for x,y in points)+max(x for x,y in points))/2-img.width()/2),1)
        self.assertLessEqual(abs((min(y for x,y in points)+max(y for x,y in points))/2-img.height()/2),1)
        self.assertLess(max(((x-img.width()/2)**2+(y-img.height()/2)**2)**.5 for x,y in points),22)
