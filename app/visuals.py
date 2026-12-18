"""Original vector marks and small UI illustrations, drawn by Qt."""
from .theme import C, qss, hue, T
import math
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (QFrame, QLabel, QPushButton, QSizePolicy, QStyle,
                              QStyleOptionButton, QStylePainter, QWidget)

MINT = C('#62e9ad')
# r6: icons made from a theme template are recorded (by QIcon cache key) so they can be
# redrawn when the light/dark mode changes while the app is open.
ICONS = {}


class NavigationButton(QPushButton):
    """Keep a fixed icon column, independent of the menu label's length."""
    def content_rects(self):
        icon_x,text_x,right=(10,34,8)
        return (QRectF(icon_x,(self.height()-16)/2,16,16),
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
        painter.setPen(QColor(C('#f2f7f9')))
        if not self.isEnabled():
            painter.setOpacity(.5)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         self.text())


def polygon(painter, points, color):
    painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor(color))
    painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))


_LOGO = {}


def _logo_renderer():
    """v1.0.3: the approved mark (gradients, rounded corners, aligned X) drawn from assets/horizonte-logo.svg."""
    if 'svg' not in _LOGO:
        renderer = None
        try:
            import sys
            from pathlib import Path
            from PySide6.QtCore import QByteArray
            from PySide6.QtSvg import QSvgRenderer
            from .paths import root
            path = Path(getattr(sys, '_MEIPASS', root())) / 'assets' / 'horizonte-logo.svg'
            renderer = QSvgRenderer(QByteArray(path.read_bytes()))
            if not renderer.isValid(): renderer = None
        except Exception:
            renderer = None
        _LOGO['svg'] = renderer
    return _LOGO['svg']


def paint_logo(painter, rectangle):
    renderer = _logo_renderer()
    if renderer is not None:
        painter.save(); painter.setRenderHint(QPainter.RenderHint.Antialiasing); painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        renderer.render(painter, rectangle); painter.restore(); return
    # fallback (the SVG could not be read): flat shapes in the mark's colours
    painter.save(); painter.translate(rectangle.x(), rectangle.y())
    painter.scale(rectangle.width()/52, rectangle.height()/52)
    polygon(painter, [(3,45),(16,21),(24,33),(17,46),(4,46)], '#3fcf95')
    polygon(painter, [(18,17),(24,6),(28,6),(34,17),(26,30)], '#8ef0c4')
    polygon(painter, [(28,33),(36,21),(49,44),(48,46),(35,46)], '#62dcaa')
    polygon(painter, [(26,35),(32,46),(20,46)], '#2a7a60')
    painter.restore()


class BrandMark(QWidget):
    """The Horizonte mark. r6: optionally clickable (light/dark switch) and able to turn.
    v1.0.4: `on_hold` runs after the mark is held down for HOLD_MS (the hidden pink mode), with no
    visible countdown; letting go earlier is an ordinary click."""
    HOLD_MS = 3000

    def __init__(self, size=52, on_click=None, on_hold=None):
        super().__init__(); self.setFixedSize(size, size); self.angle=0.0; self.on_click=on_click; self.on_hold=on_hold
        self.hold_progress=0.0; self._held=False; self._hold_timer=None; self._hold_anim=None
        if on_click:
            self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            from .i18n import tr
            self.setToolTip(tr('Alternar tema claro/escuro')); self.setAccessibleName(tr('Alternar tema claro/escuro'))

    def mousePressEvent(self, event):
        if self.on_hold and event.button()==Qt.MouseButton.LeftButton:
            from PySide6.QtCore import QTimer, QVariantAnimation
            self._held=False
            self._hold_timer=QTimer(self); self._hold_timer.setSingleShot(True); self._hold_timer.timeout.connect(self._hold_fired)
            self._hold_timer.start(self.HOLD_MS)
            event.accept(); return   # v1.0.4: no visible countdown - it is a secret
        super().mousePressEvent(event)

    def _stop_hold(self):
        for item in (self._hold_timer,self._hold_anim):
            if item is not None:item.stop()
        self._hold_timer=None; self._hold_anim=None
        if self.hold_progress:self.hold_progress=0.0; self.update()

    def _hold_fired(self):
        self._held=True; self._stop_hold()
        if self.on_hold:self.on_hold()

    def mouseReleaseEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton and (self._held or self._hold_timer is not None):
            held=self._held; self._held=False; self._stop_hold()
            if held: return   # the hold already did its thing; no click on release
        if self.on_click and event.button()==Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.on_click(); return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if self.on_click and event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.on_click(); return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        painter=QPainter(self); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect())
        if self.angle:
            c=rect.center(); painter.translate(c); painter.rotate(self.angle); painter.translate(-c)
        paint_logo(painter, rect)


def icon(name, color=None, size=24, template=None):
    """`color` is a final colour (used as is); without it, `template` (a legacy hex, default
    the muted icon grey) is mapped to the current mode and the icon can be re-themed."""
    if color is None:
        template = template or '#a4b6ca'; color = C(template)
    else:
        template = None
    result = _draw_icon(name, color, size)
    if template:
        ICONS[result.cacheKey()] = ('icon', name, template, size)
    return result


def _draw_icon(name, color, size):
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
    elif name=='help':   # c052: the tutorials' "?"
        p.drawEllipse(QRectF(3,3,18,18)); path=QPainterPath(); path.moveTo(9.2,9.6)
        path.cubicTo(9.2,7.4,10.6,6.6,12,6.6); path.cubicTo(13.6,6.6,14.9,7.7,14.9,9.3); path.cubicTo(14.9,11.6,12,11.6,12,13.8)
        p.drawPath(path); line(12,17,12,17.2)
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
    elif name=='continue':  # v1.0.4: continuar após o intervalo (arrow to a bar)
        line(4,12,16,12);line(12,7,17,12);line(17,12,12,17);line(20,6,20,18)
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
    elif name=='list':  # v1.0.6: "Fila · N"
        line(4,6,20,6); line(4,12,20,12); line(4,18,14,18)
    elif name=='edit':  # v1.0.6: new conversation (pencil)
        line(12,20,21,20); path=QPainterPath(); path.moveTo(16.5,3.5); path.lineTo(20.5,7.5); path.lineTo(7,21); path.lineTo(3,22)
        path.lineTo(4,18); path.closeSubpath(); p.drawPath(path)
    elif name=='send':  # v1.0.6: arrow up (send link)
        line(12,19,12,5); line(5,12,12,5); line(19,12,12,5)
    elif name=='grid':
        for x,y in ((3,3),(14,3),(3,14),(14,14)): p.drawRoundedRect(QRectF(x,y,7,7),1.5,1.5)
    elif name=='plus':  # v1.0.5: Novo download / Nova transcrição
        line(12,5,12,19); line(5,12,19,12)
    elif name=='copy':  # v1.0.5: Copiar imagem
        rect(8,8,13,13,2); path=QPainterPath(); path.moveTo(16,5); path.lineTo(16,4.5); path.cubicTo(16,3.5,15.5,3,14.5,3)
        path.lineTo(4.5,3); path.cubicTo(3.5,3,3,3.5,3,4.5); path.lineTo(3,14.5); path.cubicTo(3,15.5,3.5,16,4.5,16); path.lineTo(5,16); p.drawPath(path)
    elif name in ('thumbnail','image'):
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
    elif name=='more':
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(color))
        for x in (5,12,19): p.drawEllipse(QRectF(x-1.7,10.3,3.4,3.4))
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
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(color if successful else C('#21313d')))
        p.drawEllipse(QRectF(1,1,52,52))
        name='check' if successful else 'close' if failed else 'download'
        icon(name,C('#10251d') if successful else color,28).paint(p,13,13,28,28)


class MountainArt(QWidget):
    def __init__(self):
        super().__init__(); self.setFixedHeight(240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height(); scale=w/258; p.translate(0,h-240*scale); p.scale(scale,scale)
        gradient=QLinearGradient(0,0,0,240); gradient.setColorAt(0,QColor(C('#0d151f'))); gradient.setColorAt(1,QColor(C('#12212b')))
        p.fillRect(QRectF(0,0,258,240),gradient)
        p.setPen(Qt.PenStyle.NoPen)
        for r,alpha in ((64,8),(48,10),(32,14),(20,255)):
            p.setBrush(QColor(226,203,143,alpha)); p.drawEllipse(QRectF(211-r,117-r,2*r,2*r))
        polygon(p,[(0,145),(20,149),(42,160),(70,148),(94,155),(132,139),(159,121),(189,145),(222,133),(258,159),(258,240),(0,240)],C('#263b46'))
        polygon(p,[(0,152),(23,161),(52,154),(78,169),(109,143),(139,163),(183,181),(222,160),(258,153),(258,240),(0,240)],C('#182c3b'))
        polygon(p,[(0,189),(26,178),(47,193),(91,181),(115,194),(144,188),(180,201),(221,181),(258,203),(258,240),(0,240)],C('#0f1c2a'))
        for x,y,sz in ((9,214,18),(28,220,13),(47,210,17),(67,225,15),(176,218,17),(191,212,26),(210,199,30),(231,205,21),(250,194,28)):
            for offset in (0,sz*.25,sz*.5):
                half=sz*.3*(1+offset/sz)
                polygon(p,[(x,y-sz+offset),(x-half,y+offset*.2),(x+half,y+offset*.2)],C('#09131e'))
        fade=QLinearGradient(0,180,0,240); fade.setColorAt(0,QColor(11,18,27,0)); fade.setColorAt(1,QColor(C('#0b121b')))
        p.fillRect(QRectF(0,180,258,60),fade)


def tile_icon(name):
    result = _draw_tile(name); ICONS[result.cacheKey()] = ('tile', name, None, None); return result


def retheme_icon(qicon):
    """The same icon drawn for the current mode, or None when it was not made from a template."""
    meta = ICONS.get(qicon.cacheKey()) if qicon is not None and not qicon.isNull() else None
    if not meta: return None
    kind, name, template, size = meta
    return tile_icon(name) if kind == 'tile' else icon(name, size=size, template=template)


def _draw_tile(name):
    image=QPixmap(104,104); image.fill(Qt.GlobalColor.transparent)
    painter=QPainter(image); painter.setRenderHint(QPainter.RenderHint.Antialiasing); painter.scale(2,2)
    painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor(C('#2a3748')))
    painter.drawRoundedRect(QRectF(1,1,50,50),10,10)
    icon(name,C('#e5eef7'),28).paint(painter,12,12,28,28)
    painter.end(); image.setDevicePixelRatio(2); return QIcon(image)


class ThumbnailBox(QWidget):
    def __init__(self, width=260, height=158):
        super().__init__(); self.image=QPixmap(); self.duration=''; self.setFixedSize(width,height)

    def set_image(self, pixmap): self.image=pixmap or QPixmap(); self.update()
    def set_duration(self, text): self.duration=text; self.update()

    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        radius=8 if self.width()>=160 else 5
        path=QPainterPath(); path.addRoundedRect(QRectF(self.rect()),radius,radius); p.setClipPath(path)
        p.fillRect(self.rect(),QColor(T('thumb')))
        if not self.image.isNull():
            image=self.image.scaled(self.size(),Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap((self.width()-image.width())//2,(self.height()-image.height())//2,image)
            if self.width()>=160:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0,0,0,120))
                p.drawEllipse(QRectF(self.width()/2-18,self.height()/2-18,36,36))
                icon('play','#FFFFFF',16).paint(p,int(self.width()/2-7),int(self.height()/2-8),16,16)
        else:
            side=max(16,min(28,self.height()//3))
            icon('video',T('text_ter'),side).paint(p,(self.width()-side)//2,(self.height()-side)//2,side,side)
        if self.duration and self.width()>=120:
            font=self.font(); font.setPixelSize(11); font.setWeight(font.Weight.Medium); p.setFont(font)
            width=p.fontMetrics().horizontalAdvance(self.duration)+12
            rect=QRectF(self.width()-width-6,self.height()-24,width,18)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0,0,0,185)); p.drawRoundedRect(rect,4,4)
            p.setPen(QColor('#FFFFFF')); p.drawText(rect,Qt.AlignmentFlag.AlignCenter,self.duration)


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
        self.art_layer.hide()  # r3: no decorative illustration in the sidebar.

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'art_layer'):QTimer.singleShot(0,self.position_decoration)

    def showEvent(self,event):
        super().showEvent(event);QTimer.singleShot(0,self.position_decoration)
