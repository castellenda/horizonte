"""Local Qt checks: logical desktop coordinates, real copy callback, timing and focus."""
from app.theme import C as _C  # r6: compare with the themed palette, not the pre-r3 literals
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from PySide6.QtCore import QPoint,QRect,QSize,Qt,QMimeData
from PySide6.QtWidgets import QApplication,QWidget,QPushButton,QLabel
from PySide6.QtTest import QTest
from app.copy_feedback import CopyFeedback,position_above

class CopyFeedbackCursor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.parent=QWidget();self.parent.setStyleSheet('font-size:15px')
        self.parent.resize(500,300);self.button=QPushButton('Copy',self.parent);self.button.move(40,150)
        self.notice=CopyFeedback(self.parent);self.parent.show();self.button.setFocus();self.app.processEvents()
    def tearDown(self):self.parent.close();self.parent.deleteLater();self.app.processEvents()

    def test_global_cursor_center_and_repeated_reposition_preserve_focus(self):
        screen=SimpleNamespace(availableGeometry=lambda:QRect(-1920,-1080,1920,1080))
        with patch('app.copy_feedback.QGuiApplication.screenAt',return_value=screen) as screen_at,patch('app.copy_feedback.QCursor.pos',return_value=QPoint(-900,-400)):
            focus=QApplication.focusWidget();self.notice.present(self.button,'Copiado!')
            self.assertEqual(self.notice.pos(),QPoint(-900-self.notice.width()//2,-406-self.notice.height()))
            screen_at.assert_called_once_with(QPoint(-900,-400))
            self.assertIs(QApplication.focusWidget(),focus)
            QTest.qWait(850);self.assertEqual(self.notice.effect.opacity(),1)
            QTest.qWait(270);self.assertGreater(self.notice.effect.opacity(),0);self.assertLess(self.notice.effect.opacity(),1)
            self.notice.present(self.button,'Copiado!',global_pos=QPoint(-500,-200))
            self.assertEqual(self.notice.pos(),QPoint(-500-self.notice.width()//2,-206-self.notice.height()))
            self.assertEqual(self.notice.effect.opacity(),1)
            QTest.qWait(800);self.assertEqual(self.notice.effect.opacity(),1)
            QTest.qWait(1050);self.assertTrue(self.notice.isHidden())
            self.assertEqual(len(self.parent.findChildren(CopyFeedback)),1)

    def test_work_area_edges_negative_monitors_and_logical_dpi(self):
        # Qt reports logical coordinates for every DPI; never multiply by DPR.
        for area in [QRect(0,0,1920,1040),QRect(-1920,0,1920,1040),QRect(0,-1440,2560,1400),QRect(1920,0,1280,680)]:
            for point in [area.topLeft(),area.topRight(),area.bottomLeft(),area.bottomRight(),area.center()]:
                for size in [QSize(80,27),QSize(120,38)]:
                    result=position_above(point,size,area)
                    self.assertTrue(area.contains(QRect(result,size)),(point,size,area,result))
        self.assertEqual(position_above(QPoint(400,300),QSize(80,27),QRect(0,0,800,600)),QPoint(360,267))
        self.assertGreater(position_above(QPoint(400,0),QSize(80,27),QRect(0,0,800,600)).y(),0)

    def test_compact_appearance_input_transparency_and_exact_durations(self):
        old=QLabel('Copiado!',self.parent)
        old.setStyleSheet('QLabel {background:#55E2AB;color:#0D2021;border:none;border-radius:5px;font-size:15px;padding:6px 12px;}');old.ensurePolished();old.adjustSize()
        self.notice.present(self.button,'Copiado!')
        self.assertLess(self.notice.width(),old.width());self.assertLess(self.notice.height(),old.height())
        self.assertTrue(.80<self.notice.width()/old.width()<.98)
        self.assertTrue(.80<self.notice.height()/old.height()<.98)
        self.assertEqual(self.notice.timer.interval(),1000);self.assertEqual(self.notice.fade.duration(),250)   # c037: motion.FAST
        self.assertEqual(self.notice.effect.opacity(),1)
        self.assertEqual(self.notice.focusPolicy(),Qt.FocusPolicy.NoFocus)
        self.assertTrue(self.notice.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating))
        self.assertTrue(self.notice.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents))
        self.assertTrue(self.notice.windowFlags() & Qt.WindowType.WindowTransparentForInput)
        self.assertTrue(self.notice.windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus)
        self.assertIn(_C('#55E2AB'),self.notice.styleSheet());self.assertIn(_C('#0D2021'),self.notice.styleSheet())
        self.assertEqual(self.notice.alignment(),Qt.AlignmentFlag.AlignCenter)
        self.app.processEvents()
        pixel=self.notice.grab().toImage().pixelColor(2,self.notice.height()//2)
        self.assertEqual(pixel.name().upper(),_C('#55E2AB'));self.assertEqual(pixel.alpha(),255)

    def test_real_copy_click_uses_captured_global_cursor_and_rejects_failed_copy(self):
        from app.transcription_view import TranscriptionPage
        page=SimpleNamespace(preview=SimpleNamespace(toPlainText=lambda:'Owned local transcription'),
                             copy_button=self.button,copy_feedback=self.notice)
        self.button.clicked.connect(lambda:TranscriptionPage.copy_text(page))
        clipboard=QApplication.clipboard();original=clipboard.mimeData();saved=QMimeData()
        if original:
            for fmt in original.formats():saved.setData(fmt,original.data(fmt))
        try:
            for point in [QPoint(200,200),QPoint(500,400)]:
                with patch('app.transcription_view.QCursor.pos',return_value=point) as cursor:
                    QTest.mouseClick(self.button,Qt.MouseButton.LeftButton)
                cursor.assert_called_once()
                self.assertEqual(clipboard.text(),'Owned local transcription')
                self.assertEqual(self.notice.text(),'Copiado!')
                screen=QApplication.screenAt(point) or self.button.screen()
                self.assertEqual(self.notice.pos(),position_above(point,self.notice.size(),screen.availableGeometry()))
                self.assertEqual(self.notice.effect.opacity(),1)
            failed=SimpleNamespace(setText=lambda text:None,text=lambda:'not copied')
            with patch('app.transcription_view.QApplication.clipboard',return_value=failed):
                self.assertFalse(TranscriptionPage.copy_text(page))
            self.assertNotEqual(self.notice.text(),'Copiado!');self.assertIn(_C('#ED707A'),self.notice.styleSheet())
        finally:clipboard.setMimeData(saved)
