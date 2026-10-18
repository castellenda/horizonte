"""One reusable child overlay anchored to the copy control without layout changes."""
from PySide6.QtCore import Qt,QTimer,QPropertyAnimation,QPoint
from PySide6.QtWidgets import QLabel,QGraphicsOpacityEffect

class CopyFeedback(QLabel):
    def __init__(self,parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setProperty('i18n_verbatim',True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.effect=QGraphicsOpacityEffect(self);self.setGraphicsEffect(self.effect)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(2000)
        self.fade=QPropertyAnimation(self.effect,b'opacity',self);self.fade.setDuration(1000)
        self.fade.setStartValue(1.0);self.fade.setEndValue(0.0)
        self.timer.timeout.connect(self.fade.start);self.fade.finished.connect(self.hide)
        self.hide()

    def present(self,anchor,text,success=True):
        self.timer.stop();self.fade.stop();self.effect.setOpacity(1.0)
        self.setText(text)
        self.setStyleSheet('QLabel {background:'+('#55E2AB' if success else '#ED707A')+';color:#0D2021;border:none;border-radius:5px;padding:6px 12px;}')
        self.adjustSize()
        point=anchor.mapTo(self.parentWidget(),QPoint(0,0))
        x=max(0,min(point.x(),self.parentWidget().width()-self.width()))
        y=max(0,point.y()-self.height()-6)
        self.move(x,y);self.show();self.raise_();self.timer.start()
