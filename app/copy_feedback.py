"""One owned, non-interactive tooltip near the copy click in Qt logical coordinates."""
from .theme import C, qss
from PySide6.QtCore import Qt,QTimer,QPropertyAnimation,QPoint
from PySide6.QtGui import QCursor,QGuiApplication,QPainter,QColor
from PySide6.QtWidgets import QLabel,QGraphicsOpacityEffect

def position_above(point,size,area,gap=6):
    """Center above the click; flip below at the top edge, then clamp to work area."""
    x=point.x()-size.width()//2
    y=point.y()-size.height()-gap
    if y<area.top():y=point.y()+gap
    return QPoint(max(area.left(),min(x,area.right()-size.width()+1)),
                  max(area.top(),min(y,area.bottom()-size.height()+1)))

class _WindowFade:
    """The old effect's small API (opacity / setOpacity) on top of the window opacity."""
    def __init__(self,window):self.window=window
    def opacity(self):return round(self.window.windowOpacity(),3)
    def setOpacity(self,value):self.window.setWindowOpacity(value)


class CopyFeedback(QLabel):
    def __init__(self,parent):
        super().__init__(parent,Qt.WindowType.ToolTip|Qt.WindowType.FramelessWindowHint|
                         Qt.WindowType.WindowTransparentForInput|Qt.WindowType.WindowDoesNotAcceptFocus|
                         Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setProperty('i18n_verbatim',True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.background=C('#55E2AB')
        self.effect=_WindowFade(self)   # c037: the window's own opacity - no QGraphicsOpacityEffect (crashed Qt on macOS)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(1000)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        from .motion import FAST,smooth
        self.fade=QPropertyAnimation(self,b'windowOpacity',self);self.fade.setDuration(FAST);self.fade.setEasingCurve(smooth())
        self.fade.setStartValue(1.0);self.fade.setEndValue(0.0)
        self.timer.timeout.connect(self.fade.start);self.fade.finished.connect(self.hide)
        self.hide()

    def paintEvent(self,event):
        # Translucent top-level tooltips need an explicit rounded background.
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QColor(self.background))
        painter.drawRoundedRect(self.rect(),4,4);painter.end()
        super().paintEvent(event)

    def present(self,anchor,text,success=True,global_pos=None):
        self.timer.stop();self.fade.stop();self.effect.setOpacity(1.0)
        self.setText(text)
        self.background=C('#55E2AB') if success else C('#ED707A')
        parent=self.parentWidget();font=parent.font()
        pixels=font.pixelSize() if font.pixelSize()>0 else font.pointSizeF()*parent.logicalDpiY()/72
        self.font_pixels=max(1,round(pixels*.9))
        self.setStyleSheet(qss('QLabel {background:'+self.background+
                          f';color:#0D2021;border:none;border-radius:4px;font-size:{self.font_pixels}px;padding:5px 11px;}}'))
        self.adjustSize()
        point=QPoint(global_pos) if global_pos is not None else QCursor.pos()
        screen=QGuiApplication.screenAt(point) or anchor.screen() or QGuiApplication.primaryScreen()
        # QCursor, QScreen and QWidget.move all use logical coordinates: no DPR
        # multiplication, including monitors left of/above the primary screen.
        if screen:self.move(position_above(point,self.size(),screen.availableGeometry()))
        self.show();self.raise_();self.timer.start()
