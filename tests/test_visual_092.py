import re,time,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
import test_companion_queue as base
from app.status_palette import COLORS,display_state
from app.i18n import set_locale,tr
from app.explorer import activate

class Visual092(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    setUp=base.CompanionQueue.setUp
    tearDown=base.CompanionQueue.tearDown

    def test_states_match_css_and_real_queue_badges(self):
        css=Path('companion/extension/popup.css').read_text(encoding='utf-8')
        q=self.w.download_queue
        identity=self.bridge.handle(base.request())['task_ids'][0];item=q.model.get(identity)
        for status,phase,state in [('pending',None,'waiting'),('running','analyzing','analyzing'),('running','downloading','downloading'),('running','processing','processing'),('running','finishing','finishing'),('completed',None,'completed'),('failed',None,'failed'),('cancelled',None,'cancelled')]:
            q.active_id=identity if status=='running' else None;q.phase=phase
            q.model.update(identity,status=status,percent=37);q.refresh()
            item=q.model.get(identity)
            self.assertEqual(display_state(item,q.active_id,q.phase),state)
            self.assertIn(f'--task-color:{COLORS[state]}',css)
            badge=q.table.cellWidget(0,1).findChild(type(self.w.transcription_page.status),'queueStatus')
            self.assertEqual(badge.property('taskState'),state)
            if q.active_bar:
                self.assertEqual(q.active_bar.property('taskState'),state)
                self.assertEqual(q.active_bar.maximum(),100 if state in ('downloading','processing','finishing') else 0)  # r6 (03/11): still bars

    def test_copy_success_languages_failure_and_restart_fade(self):
        page=self.w.transcription_page;self.w.show();self.w.navigate('transcribe')
        page.preview.setPlainText('Local transcript\nSecond line');page.preview.show();page.copy_button.show();self.app.processEvents()
        clipboard=QApplication.clipboard();original=clipboard.mimeData()
        from PySide6.QtCore import QMimeData
        saved=QMimeData()
        if original:
            for fmt in original.formats():saved.setData(fmt,original.data(fmt))
        try:
            for language,expected in [('pt_BR','Copiado!'),('en','Copied!'),('es','¡Copiado!'),('de','Kopiert!')]:
                set_locale(language);self.assertTrue(page.copy_text());self.assertEqual(page.copy_feedback.text(),expected)
                self.assertEqual(clipboard.text(),page.preview.toPlainText())
            notice=page.copy_feedback
            self.assertEqual(notice.alignment(),Qt.AlignmentFlag.AlignCenter)
            self.assertEqual(notice.effect.opacity(),1.0);self.assertFalse(notice.isHidden())
            QTest.qWait(1100);self.assertGreater(notice.effect.opacity(),0);self.assertLess(notice.effect.opacity(),1)   # c037: the fade is 250 ms (motion.FAST)
            page.copy_text();self.assertEqual(notice.effect.opacity(),1.0)
            QTest.qWait(800);self.assertEqual(notice.effect.opacity(),1.0)
            QTest.qWait(1050);self.assertTrue(notice.isHidden())
            with patch('app.transcription_view.QApplication.clipboard',side_effect=RuntimeError('owned failure')):
                self.assertFalse(page.copy_text());self.assertNotEqual(notice.text(),tr('Copiado!'))
        finally:clipboard.setMimeData(saved);set_locale('pt_BR')

    def test_restore_and_focus_denial_flash_exact_window_once(self):
        user=Mock();user.GetForegroundWindow.return_value=999;user.IsIconic.return_value=True
        self.assertEqual(activate(123,user),dict(focused=False,attention=True))
        user.ShowWindow.assert_called_once_with(123,9);user.SetForegroundWindow.assert_called_once_with(123);user.FlashWindowEx.assert_called_once()
        user.reset_mock();user.GetForegroundWindow.return_value=123
        self.assertTrue(activate(123,user)['focused']);user.FlashWindowEx.assert_not_called()
        user.reset_mock();self.assertFalse(activate(None,user)['focused']);user.SetForegroundWindow.assert_not_called()
