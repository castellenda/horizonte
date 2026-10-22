"""Original vector marks and small UI illustrations, drawn by Qt."""
import math
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (QFrame, QLabel, QPushButton, QSizePolicy, QStyle,
                              QStyleOptionButton, QStylePainter, QWidget)

MINT = '#62e9ad'


class NavigationButton(QPushButton):
    """Keep a fixed icon column, independent of the menu label's length."""
    def content_rects(self):
        compact=self.width()<190
        icon_x,text_x,right=(14,46,10) if compact else (22,58,12)
        return (QRectF(icon_x,(self.height()-24)/2,24,24),
                QRectF(text_x,0,max(0,self.width()-text_x-right),self.height()))

    def paintEvent(self, event):
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.text = ''
        option.icon = QIcon()
        painter = QStylePainter(self)
        painter.drawControl(QStyle.ControlElement.CE_PushButton, option)
        icon_rect, text_rect = self.content_rects()
        mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
        self.icon().paint(painter, icon_rect.toRect(), Qt.AlignmentFlag.AlignCenter, mode)
        painter.setFont(self.font())
        painter.setPen(QColor('#f2f7f9' if self.isChecked() else '#abc0d7'))
        if not self.isEnabled():
            painter.setOpacity(.5)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         self.text())


def polygon(painter, points, color):
    painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor(color))
    painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))


def paint_logo(painter, rectangle):
    painter.save(); painter.translate(rectangle.x(), rectangle.y())
    painter.scale(rectangle.width()/52, rectangle.height()/52)
    polygon(painter, [(2,45),(16,21),(24,33),(17,46),(4,46)], '#42dd9d')
    polygon(painter, [(17,18),(24,6),(28,5),(35,17),(26,30)], '#73f1b7')
    polygon(painter, [(28,33),(37,20),(50,43),(49,46),(35,46)], '#67eeb1')
    polygon(painter, [(26,38),(31,46),(21,46)], '#227461')
    painter.restore()


class BrandMark(QWidget):
    def __init__(self, size=52):
        super().__init__(); self.setFixedSize(size, size)

    def paintEvent(self, event):
        painter=QPainter(self); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        paint_logo(painter, QRectF(self.rect()))


def icon(name, color='#a4b6ca', size=24):
    image=QPixmap(size*2, size*2); image.fill(Qt.GlobalColor.transparent)
    p=QPainter(image); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.scale(size/12, size/12)
    p.setPen(QPen(QColor(color), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    def line(a,b,c,d): p.drawLine(QPointF(a,b),QPointF(c,d))
    def rect(x,y,w,h,r=1): p.drawRoundedRect(QRectF(x,y,w,h),r,r)
    if name=='download':
        line(12,3,12,15); line(7,10,12,15); line(12,15,17,10)
        line(3,15,3,21); line(3,21,21,21); line(21,21,21,15)
    elif name=='history':
        p.drawEllipse(QRectF(3,3,18,18)); line(12,6,12,12); line(12,12,16,14)
    elif name=='info':
        p.drawEllipse(QRectF(3,3,18,18)); line(12,11,12,17); line(12,7,12,7.2)
    elif name=='settings':
        path=QPainterPath()
        for i in range(32):
            angle=i*math.pi/16; radius=10 if i%4 in (1,2) else 7.5
            point=QPointF(12+math.cos(angle)*radius,12+math.sin(angle)*radius)
            path.moveTo(point) if i==0 else path.lineTo(point)
        path.closeSubpath(); p.drawPath(path); p.drawEllipse(QRectF(8.5,8.5,7,7))
    elif name=='search':
        p.drawEllipse(QRectF(3,3,12,12)); line(14,14,21,21)
    elif name=='folder':
        path=QPainterPath(); path.moveTo(3,7); path.lineTo(9,7); path.lineTo(11,9)
        path.lineTo(21,9); path.lineTo(21,20); path.lineTo(3,20); path.closeSubpath(); p.drawPath(path)
        line(3,7,3,5); line(3,5,9,5); line(9,5,11,7); line(11,7,20,7)
    elif name=='play':
        polygon(p,[(7,4),(21,12),(7,20)],color)
    elif name=='pause':
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(color));p.drawRoundedRect(QRectF(6,4,4,16),1,1);p.drawRoundedRect(QRectF(14,4,4,16),1,1)
    elif name=='undo':
        path=QPainterPath();path.moveTo(4.5,16)
        path.cubicTo(7,24,22,21,20.5,11)
        path.cubicTo(19.5,3,10,2,5,6.5);p.drawPath(path)
        line(6.2,2.5,5,6.5);line(5,6.5,9.5,7.7)
    elif name in ('previous','next'):
        if name=='previous':line(12,19,12,5);line(7,10,12,5);line(12,5,17,10)
        else:line(12,5,12,19);line(7,14,12,19);line(12,19,17,14)
    elif name=='repeat':
        p.drawArc(QRectF(4,4,16,16),-45*16,285*16); line(3,4,3,10); line(3,10,9,10)
    elif name=='redownload':
        p.drawArc(QRectF(4,4,16,16),25*16,300*16)
        line(19.2,8.6,19.2,3.8);line(19.2,8.6,14.4,8.6)
    elif name=='trash':
        line(4,6,20,6); line(9,3,15,3); line(7,6,8,21); line(8,21,16,21); line(16,21,17,6)
        line(10,10,10.5,17); line(14,10,13.5,17)
    elif name=='waveform':
        for x, half_height in ((4,2),(8,5),(12,9),(16,5),(20,2)):
            line(x,12-half_height,x,12+half_height)
    elif name=='audio':
        line(10,17,10,5); line(10,5,20,3); line(20,3,20,15); line(10,8,20,6)
        p.drawEllipse(QRectF(4,16,6,4)); p.drawEllipse(QRectF(14,14,6,4))
    elif name=='subtitles':
        rect(2,4,20,15,2); line(6,9,9,9); line(13,9,18,9)
        line(6,14,13,14); line(16,14,18,14); line(8,19,8,22)
    elif name=='thumbnail':
        rect(3,3,18,18,2); p.drawEllipse(QRectF(6,6,3,3))
        line(4,17,9,12); line(9,12,13,16); line(13,16,17,11); line(17,11,21,16)
    elif name=='video':
        rect(2,5,14,14,2); line(16,9,22,6); line(22,6,22,18); line(22,18,16,15)
    elif name=='monitor':
        rect(2,3,20,14,2); line(12,17,12,21); line(7,21,17,21)
    elif name=='file':
        path=QPainterPath(); path.moveTo(5,2); path.lineTo(14,2); path.lineTo(20,8)
        path.lineTo(20,22); path.lineTo(5,22); path.closeSubpath(); p.drawPath(path)
        line(14,2,14,8); line(14,8,20,8); line(8,13,16,13); line(8,17,16,17)
    elif name=='link':
        p.save(); p.translate(12,12); p.rotate(-42)
        rect(-8,-4,10,8,3); rect(-2,-4,10,8,3); p.restore(); line(8,12,16,12)
    elif name=='check':
        line(5,12,10,17); line(10,17,20,7)
    elif name=='close':
        line(6,6,18,18); line(6,18,18,6)
    else:
        p.drawEllipse(QRectF(4,4,16,16))
    p.end(); image.setDevicePixelRatio(2)
    return QIcon(image)


class ElideLabel(QLabel):
    def __init__(self, text=''):
        super().__init__(text); self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def paintEvent(self, event):
        painter=QPainter(self); painter.setFont(self.font()); painter.setPen(self.palette().windowText().color())
        painter.drawText(self.contentsRect(), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         self.fontMetrics().elidedText(self.text(),Qt.TextElideMode.ElideRight,self.contentsRect().width()))


class StateBadge(QWidget):
    def __init__(self):
        super().__init__(); self.state='idle'; self.setFixedSize(54,54)

    def set_state(self, state): self.state=state; self.update()

    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        successful=self.state=='success'; failed=self.state=='error'
        from .status_palette import COLORS
        key={'success':'completed','error':'failed'}.get(self.state,self.state)
        color=COLORS[key] if key in ('analyzing','downloading','processing','completed','failed') else MINT
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(color if successful else '#21313d'))
        p.drawEllipse(QRectF(1,1,52,52))
        name='check' if successful else 'close' if failed else 'download'
        icon(name,'#10251d' if successful else color,28).paint(p,13,13,28,28)


class MountainArt(QWidget):
    def __init__(self):
        super().__init__(); self.setFixedHeight(240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height(); scale=w/258; p.translate(0,h-240*scale); p.scale(scale,scale)
        gradient=QLinearGradient(0,0,0,240); gradient.setColorAt(0,QColor('#0d151f')); gradient.setColorAt(1,QColor('#12212b'))
        p.fillRect(QRectF(0,0,258,240),gradient)
        p.setPen(Qt.PenStyle.NoPen)
        for r,alpha in ((64,8),(48,10),(32,14),(20,255)):
            p.setBrush(QColor(226,203,143,alpha)); p.drawEllipse(QRectF(211-r,117-r,2*r,2*r))
        polygon(p,[(0,145),(20,149),(42,160),(70,148),(94,155),(132,139),(159,121),(189,145),(222,133),(258,159),(258,240),(0,240)],'#263b46')
        polygon(p,[(0,152),(23,161),(52,154),(78,169),(109,143),(139,163),(183,181),(222,160),(258,153),(258,240),(0,240)],'#182c3b')
        polygon(p,[(0,189),(26,178),(47,193),(91,181),(115,194),(144,188),(180,201),(221,181),(258,203),(258,240),(0,240)],'#0f1c2a')
        for x,y,sz in ((9,214,18),(28,220,13),(47,210,17),(67,225,15),(176,218,17),(191,212,26),(210,199,30),(231,205,21),(250,194,28)):
            for offset in (0,sz*.25,sz*.5):
                half=sz*.3*(1+offset/sz)
                polygon(p,[(x,y-sz+offset),(x-half,y+offset*.2),(x+half,y+offset*.2)],'#09131e')
        fade=QLinearGradient(0,180,0,240); fade.setColorAt(0,QColor(11,18,27,0)); fade.setColorAt(1,QColor('#0b121b'))
        p.fillRect(QRectF(0,180,258,60),fade)


def tile_icon(name):
    image=QPixmap(104,104); image.fill(Qt.GlobalColor.transparent)
    painter=QPainter(image); painter.setRenderHint(QPainter.RenderHint.Antialiasing); painter.scale(2,2)
    painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor('#2a3748'))
    painter.drawRoundedRect(QRectF(1,1,50,50),10,10)
    icon(name,'#e5eef7',28).paint(painter,12,12,28,28)
    painter.end(); image.setDevicePixelRatio(2); return QIcon(image)


class ThumbnailBox(QWidget):
    def __init__(self, width=260, height=158):
        super().__init__(); self.image=QPixmap(); self.duration=''; self.setFixedSize(width,height)

    def set_image(self, pixmap): self.image=pixmap or QPixmap(); self.update()
    def set_duration(self, text): self.duration=text; self.update()

    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path=QPainterPath(); path.addRoundedRect(QRectF(self.rect()),8,8); p.setClipPath(path)
        p.fillRect(self.rect(),QColor('#101c29'))
        if not self.image.isNull():
            image=self.image.scaled(self.size(),Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap((self.width()-image.width())//2,(self.height()-image.height())//2,image)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(13,24,34,165))
            p.drawEllipse(QRectF(self.width()/2-25,self.height()/2-25,50,50))
            icon('play','#f4f7fa',25).paint(p,int(self.width()/2-12),int(self.height()/2-12),25,25)
        else:
            icon('video','#42586f',45).paint(p,(self.width()-45)//2,(self.height()-45)//2,45,45)
        if self.duration:
            p.setFont(self.font()); width=p.fontMetrics().horizontalAdvance(self.duration)+14
            rect=QRectF(self.width()-width-8,self.height()-31,width,24)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(7,13,19,210)); p.drawRoundedRect(rect,5,5)
            p.setPen(QColor('#f5f7fa')); p.drawText(rect,Qt.AlignmentFlag.AlignCenter,self.duration)


class SidebarFrame(QFrame):
    """Original decoration behind navigation, clipped inside the divider."""
    def __init__(self):
        super().__init__()
        self.art_layer=QWidget(self)
        self.art_layer.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.art=MountainArt();self.art.setParent(self.art_layer)
        self.art.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.art_layer.lower()

    def position_decoration(self):
        buttons=self.findChildren(NavigationButton)
        top=max((button.mapTo(self,QPointF(0,button.height()).toPoint()).y()+12 for button in buttons),default=0)
        height=max(0,min(240,self.height()-top))
        self.art_layer.setGeometry(0,self.height()-height,max(0,self.width()-1),height)
        self.art.setGeometry(0,height-240,max(0,self.width()-1),240)
        self.art_layer.setVisible(height>0);self.art_layer.lower()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'art_layer'):QTimer.singleShot(0,self.position_decoration)

    def showEvent(self,event):
        super().showEvent(event);QTimer.singleShot(0,self.position_decoration)
