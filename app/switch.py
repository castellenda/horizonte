"""Compact accessible checkable button; no native checkbox indicator."""
from .theme import C, T, qss
from PySide6.QtCore import Qt,QRect,QRectF,QSize
from PySide6.QtGui import QPainter,QColor,QPen
from PySide6.QtWidgets import QAbstractButton,QSizePolicy


class Switch(QAbstractButton):
    def __init__(self,text,parent=None):
        super().__init__(parent);self.setCheckable(True);self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setText(text);self.setMinimumWidth(0)
        policy=QSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred);policy.setHeightForWidth(True);self.setSizePolicy(policy)
        self.setStyleSheet(qss('font-size:13px;'));self.toggled.connect(self.update)
    def setText(self,text):super().setText(text);self.updateGeometry();self.update()
    def heightForWidth(self,width):
        rect=self.fontMetrics().boundingRect(QRect(0,0,max(20,width-52),2000),Qt.TextFlag.TextWordWrap,self.text())
        return max(34,rect.height()+8)
    def sizeHint(self):return QSize(220,self.heightForWidth(max(100,self.width())))
    def minimumSizeHint(self):return QSize(80,34)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor(T('text') if self.isEnabled() else T('text_disabled')))
        p.drawText(QRect(0,2,max(0,self.width()-52),self.height()-4),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter|Qt.TextFlag.TextWordWrap,self.text())
        track=QRectF(self.width()-40,(self.height()-22)/2,38,22)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor((T('accent') if self.isChecked() else T('border_strong')) if self.isEnabled() else T('raised')));p.drawRoundedRect(track,11,11)  # v1.0.4: theme tokens (light mode had a black knob on an invisible track)
        p.setBrush(QColor('#FFFFFF' if self.isEnabled() else T('text_disabled')));p.drawEllipse(QRectF(track.x()+(18 if self.isChecked() else 2),track.y()+2,18,18))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor(C('#62C5E8')),1,Qt.PenStyle.DotLine));p.drawRoundedRect(track.adjusted(-1,-1,1,1),12,12)
