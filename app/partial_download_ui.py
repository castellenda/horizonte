"""Minimal timestamp inputs; existing formats, resolutions and queue are reused."""
import json
from urllib.parse import urlparse
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QColor,QPainter
from PySide6.QtWidgets import QWidget,QHBoxLayout,QVBoxLayout,QLabel,QComboBox,QLineEdit
from .partial_download import create,seconds,timestamp

def track_color():
    """Unselected part of the interval bars: a light grey like YouTube's unplayed bar."""
    from .theme import T,mode
    return '#5C5C63' if mode()=='dark' else T('border_strong')


class IntervalBar(QWidget):
    """r6 revisão: the green interval bar with draggable handles (left = Início, right = Fim).
    The fields stay the source of truth: dragging writes them, typing moves the handles.
    Subclasses give total(), values() -> (start, end) in seconds and write(start, end)."""
    GRAB=10           # px around a handle that grabs it (larger than its 4 px drawing)
    MIN_SECONDS=1
    def __init__(self):
        super().__init__();self.setFixedHeight(22);self.setMinimumWidth(80);self.dragging=None
        self.setMouseTracking(True)
    def total(self):return 0
    def values(self):return None
    def write(self,start,end):pass
    def span(self):
        total=self.total();values=self.values()
        if not values or total<=0:return None
        start,end=values
        if end<=start:return None
        return max(0,min(1,start/total)),max(0,min(1,end/total))
    def paintEvent(self,event):
        from .theme import T
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(Qt.PenStyle.NoPen)
        w=self.width();top=(self.height()-14)/2
        p.setBrush(QColor(track_color()));p.drawRoundedRect(QRectF(0,top+5,w,4),2,2)  # r6: lighter track, close to YouTube's
        span=self.span()
        if span:
            a,b=span;x1=a*w;x2=max(x1+3,b*w);p.setBrush(QColor(T('accent')))
            p.drawRect(QRectF(x1,top+5,x2-x1,4))
            for x,which in ((x1,'start'),(x2,'end')):
                grow=1 if self.dragging==which else 0
                p.drawRoundedRect(QRectF(x-2-grow,top-grow,4+2*grow,14+2*grow),2,2)
    def handle_at(self,x):
        span=self.span()
        if not span:return None
        w=self.width();a,b=span[0]*w,span[1]*w
        near={'start':abs(x-a),'end':abs(x-b)}
        which=min(near,key=near.get)
        if near[which]<=self.GRAB:return which
        return 'start' if x<a else 'end' if x>b else which   # a click on the track moves the nearest edge
    def mousePressEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton or not self.span():return
        self.dragging=self.handle_at(event.position().x());self.drag_to(event.position().x())
    def mouseMoveEvent(self,event):
        if self.dragging:self.drag_to(event.position().x());return
        self.setCursor(Qt.CursorShape.SizeHorCursor if self.span() and self.handle_at(event.position().x()) and min(
            abs(event.position().x()-self.span()[0]*self.width()),abs(event.position().x()-self.span()[1]*self.width()))<=self.GRAB else Qt.CursorShape.ArrowCursor)
    def mouseReleaseEvent(self,event):
        if self.dragging:self.drag_to(event.position().x());self.dragging=None;self.update()
    def drag_to(self,x):
        total=self.total();values=self.values()
        if not values or total<=0 or not self.dragging:return
        start,end=values;moment=round(max(0,min(1,x/max(1,self.width())))*total)
        if self.dragging=='start':start=max(0,min(moment,end-self.MIN_SECONDS))
        else:end=min(int(total) if total>=1 else total,max(moment,start+self.MIN_SECONDS))
        if (start,end)!=tuple(values):self.write(start,end)
        self.update()


class RangeBar(IntervalBar):
    """r3: where the clip falls inside the analyzed video; r6: handles can be dragged."""
    def __init__(self,controls):
        super().__init__();self.controls=controls
    def total(self):
        try:return float((self.controls.window.catalog or {}).get('duration') or 0)
        except (TypeError,ValueError):return 0
    def values(self):
        try:return seconds(self.controls.start.text()),seconds(self.controls.end.text())
        except (ValueError,TypeError):return None
    def write(self,start,end):
        self.controls.start.setText(timestamp(start));self.controls.end.setText(timestamp(end))


class TimecodeEdit(QLineEdit):
    """r6: the one timecode field (HH:MM:SS) shared by Baixar > Selecionar trecho and the
    transcription's Trecho do vídeo. Its width follows the font, so no digit is ever cut."""
    SAMPLE='00:00:00'
    def __init__(self,text='',parent=None):
        super().__init__(text,parent)
        self.setProperty('compact',True);self.setFixedHeight(28);self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setPlaceholderText('HH:MM:SS');self.fit()
    def fit(self):
        self.setFixedWidth(max(76,self.fontMetrics().horizontalAdvance(self.SAMPLE)+26))
    def changeEvent(self,event):
        super().changeEvent(event)
        from PySide6.QtCore import QEvent
        if event.type() in (QEvent.Type.FontChange,QEvent.Type.StyleChange):self.fit()
    def focusInEvent(self,event):
        super().focusInEvent(event)
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0,self.selectAll)


class PartialControls(QWidget):
    def __init__(self,window):
        super().__init__();self.window=window
        outer=QVBoxLayout(self);outer.setContentsMargins(0,4,0,4);outer.setSpacing(4)
        row=QHBoxLayout();outer.addLayout(row)
        row.addWidget(QLabel('Tipo de download'))
        from .selectors import ComboBox
        self.mode=ComboBox();self.mode.addItems(['Completo','Trecho'])  # v1.0.4 (card v2)
        self.mode.setItemData(0,'Vídeo completo',Qt.ItemDataRole.ToolTipRole);self.mode.setItemData(1,'Selecionar trecho do vídeo',Qt.ItemDataRole.ToolTipRole);row.addWidget(self.mode)
        self.fields=QWidget();fields=QHBoxLayout(self.fields);fields.setContentsMargins(0,0,0,0);fields.setSpacing(8)
        self.start=TimecodeEdit('00:00');self.end=TimecodeEdit('00:10');self.duration=QLabel();self.duration.setObjectName('muted')
        for title,control in [('Início',self.start),('Fim',self.end)]:
            caption=QLabel(title);caption.setObjectName('muted');fields.addWidget(caption)
            fields.addWidget(control);control.textChanged.connect(self.update_duration)
        fields.addWidget(self.duration);fields.addSpacing(8)
        self.range_bar=RangeBar(self);fields.addWidget(self.range_bar,1)
        outer.addWidget(self.fields);row.addStretch()
        self.mode.currentIndexChanged.connect(lambda:self.fields.setVisible(self.mode.currentIndex()==1))
        self.fields.hide();self.update_duration()
        self.setToolTip('Trecho de um vídeo previamente analisado (YouTube, X, TikTok, Instagram e outros). H.264/AAC com recodificação para precisão; sem download integral de reserva.')

    def update_duration(self):
        try:
            value=seconds(self.end.text())-seconds(self.start.text())
            self.duration.setText('Duração: '+timestamp(value) if value>0 else 'Intervalo inválido')
        except ValueError:self.duration.setText('Use MM:SS ou HH:MM:SS')
        if hasattr(self,'range_bar'):self.range_bar.update()

    def selection(self):
        if self.mode.currentIndex()==0:return None
        w=self.window;c=w.catalog or {};url=w.catalog_url or ''
        if not c or not url or w.playlist:raise ValueError('Analise um vídeo individual antes de selecionar o trecho.')
        # c046 (02/12): trechos de qualquer site que o motor baixa (X/Twitter, TikTok, Reels...), não só do YouTube.
        # O guarda do trecho continua: duração conhecida, transporte parcial pelo FFmpeg, sem download integral.
        if urlparse(url).scheme not in ('http','https') or not c.get('duration') or c.get('is_live'):
            raise ValueError('Este vídeo não informa a duração (ou é ao vivo); não dá para escolher um trecho.')
        return create(url,c.get('id'),c.get('duration'),self.start.text(),self.end.text())

    def restore(self,record):
        data=json.loads(record.get('partial_json') or 'null')
        self.mode.setCurrentIndex(1 if data else 0)
        if data:
            clip=data['clip'];self.start.setText(timestamp(clip['start']));self.end.setText(timestamp(clip['end']))
            w=self.window
            for widget,key in ((w.kind,'kind'),(w.container,'container'),(w.quality,'height')):
                index=widget.findData(data.get(key))
                if index>=0:widget.setCurrentIndex(index)
