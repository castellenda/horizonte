"""UI contracts for 0.9.4; no extractor/network/model is invoked."""
from app.theme import C as _C  # r6: compare with the themed palette, not the pre-r3 literals
import unittest
from unittest.mock import patch
from PySide6.QtCore import QPoint,Qt
from PySide6.QtWidgets import QBoxLayout,QPushButton
from PySide6.QtTest import QTest
import test_companion_queue as base

class Visual094(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    def setUp(self):
        base.CompanionQueue.setUp(self)
        from app.ui import STYLE
        self.w.setStyleSheet(STYLE)
    tearDown=base.CompanionQueue.tearDown

    def test_responsive_composition_and_ring_vertical_center(self):
        self.w.show();self.w.navigate('transcribe');p=self.w.transcription_page
        for width,height,wide in ((1448,1000,True),(1100,800,True),(850,600,True)):
            self.w.resize(width,height);QTest.qWait(30);p.update_layout_size();QTest.qWait(30)
            self.assertEqual(not p.tabbed,wide)
            self.assertEqual(p.columns.orientation(),Qt.Orientation.Horizontal)
            self.assertIs(p.ring.parentWidget(),p.progress_row.parentWidget() if hasattr(p.progress_row,'parentWidget') else p.ring.parentWidget())  # r3+: compact ring in the progress row
            self.assertEqual(p.horizontalScrollBar().maximum(),0)
            self.assertGreaterEqual(p.language.width(),100)
            self.assertFalse(p.preview.isHidden())

    def test_real_percent_unknown_complete_failure_and_clockwise_pixels(self):
        p=self.w.transcription_page;self.w.resize(1448,1000);self.w.show();self.w.navigate('transcribe');self.app.processEvents()
        for number in (0,25,68,100):
            p.handle_event(dict(event='transcription_progress',percent=number))
            self.assertEqual(p.ring.value,number);self.assertEqual(p.transcription.value(),number)
            self.assertEqual(p.audio.property('taskState'),'completed')
            self.assertEqual(p.ring.state,'processing')
        p.ring.setFixedSize(100,100);p.ring.present(25,'processing');image=p.ring.grab().toImage()
        self.assertEqual(image.pixelColor(79,21).name().upper(),_C('#55E2AB'))   # v1.0.3: the working ring is the activity green
        self.assertEqual(image.pixelColor(21,79).name().upper(),_C('#283C49'))
        p.handle_event(dict(event='transcription_progress',percent=None));self.assertIsNone(p.ring.value)
        self.assertEqual(p.transcription_percent.text(),'—')
        p.handle_event(dict(event='error',message='Owned failure'));self.assertEqual(p.ring.state,'failed')
        self.assertTrue(p.details_button.isChecked())
        p.handle_event(dict(event='complete',paths=[],preview='Owned transcript'))
        self.assertEqual((p.ring.value,p.ring.state),(100,'completed'))
        self.assertTrue(p.copy_button.isEnabled());self.assertTrue(p.copy_text())
        self.assertEqual(self.app.clipboard().text(),'Owned transcript')

    def test_only_one_folder_and_details_toggle_does_not_hide_text(self):
        p=self.w.transcription_page
        self.assertEqual(sum(button is p.folder_button for button in p.input_panel.findChildren(QPushButton)),1)
        self.assertNotIn(p.folder_button,p.result_panel.findChildren(QPushButton))
        p.details_button.setChecked(True);self.assertFalse(p.operation_details.isHidden())
        self.assertFalse(p.preview.isHidden())
        p.details_button.setChecked(False);self.assertTrue(p.operation_details.isHidden())
        self.assertEqual(p.cancel_button.objectName(),'danger')  # r3+: danger color comes from the theme stylesheet

    def test_source_analyze_cancel_resume_callbacks_preserved(self):
        p=self.w.transcription_page
        with patch.object(p,'start') as start:
            p.analyze_button.click();start.assert_called_once_with('analyze')
            start.reset_mock();p.start_button.click();start.assert_called_once_with('transcribe')
        p.source.setCurrentIndex(p.source.findData('local'))
        self.assertFalse(p.local_file.isHidden());self.assertTrue(p.url.isHidden())
        p.source.setCurrentIndex(p.source.findData('url'))
        p.handle_event(dict(event='metadata',title='Old',platform='Generic',duration=5))
        p.url.setText('https://example.invalid/new');self.assertIsNone(p.metadata_event)
        self.assertFalse(p.resume_button.isEnabled())

    def test_history_clear_is_on_caption_row_and_queue_actions_remain(self):
        self.w.show();self.w.navigate('history');self.app.processEvents()
        h=self.w.history_page
        # v1.0.6 (gallery): "Limpar histórico" sits on the title row, with the count and the search.
        self.assertTrue(h.clear_button.isVisible())
        middle=lambda widget:widget.mapTo(h,widget.rect().center()).y()
        self.assertLessEqual(abs(middle(h.clear_button)-middle(h.caption)),12); self.assertLessEqual(abs(middle(h.search)-middle(h.caption)),12)
        q=self.w.download_queue;self.assertFalse(hasattr(q,'history_button'))
        for name in ('toggle_button','remove_button','clear_button','sort_combo'):self.assertTrue(hasattr(q,name))

if __name__=='__main__':unittest.main()
