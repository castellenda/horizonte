"""Minimal timestamp inputs; existing formats, resolutions and queue are reused."""
import json
from urllib.parse import urlparse
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QColor,QPainter
from PySide6.QtWidgets import QWidget,QHBoxLayout,QVBoxLayout,QLabel,QComboBox,QLineEdit
from .partial_download import create,seconds,timestamp

class RangeBar(QWidget):
    """r3: where the clip falls inside the analyzed video (paint only)."""
    def __init__(self,controls):
        super().__init__();self.controls=controls;self.setFixedHeight(14);self.setMinimumWidth(80)
    def span(self):
        try:
            total=float((self.controls.window.catalog or {}).get('duration') or 0)
            start=seconds(self.controls.start.text());end=seconds(self.controls.end.text())
        except (ValueError,TypeError):return None
        if total<=0 or end<=start:return None
        return max(0,min(1,start/total)),max(0,min(1,end/total))
    def paintEvent(self,event):
        from .theme import T
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(Qt.PenStyle.NoPen)
        w=self.width();p.setBrush(QColor(T('raised')));p.drawRoundedRect(QRectF(0,5,w,4),2,2)
        span=self.span()
        if span:
            a,b=span;x1=a*w;x2=max(x1+3,b*w);p.setBrush(QColor(T('accent')))
            p.drawRect(QRectF(x1,5,x2-x1,4))
            for x in (x1,x2):p.drawRoundedRect(QRectF(x-2,0,4,14),2,2)


class PartialControls(QWidget):
    def __init__(self,window):
        super().__init__();self.window=window
        outer=QVBoxLayout(self);outer.setContentsMargins(0,4,0,4);outer.setSpacing(4)
        row=QHBoxLayout();outer.addLayout(row)
        row.addWidget(QLabel('Tipo de download'))
        from .selectors import ComboBox
        self.mode=ComboBox();self.mode.addItems(['Vídeo completo','Selecionar trecho']);row.addWidget(self.mode)
        self.fields=QWidget();fields=QHBoxLayout(self.fields);fields.setContentsMargins(0,0,0,0);fields.setSpacing(8)
        self.start=QLineEdit('00:00');self.end=QLineEdit('00:10');self.duration=QLabel();self.duration.setObjectName('muted')
        for title,control in [('Início',self.start),('Fim',self.end)]:
            caption=QLabel(title);caption.setObjectName('muted');fields.addWidget(caption)
            control.setFixedWidth(76);control.setFixedHeight(28);control.setProperty('compact',True)
            control.setAlignment(Qt.AlignmentFlag.AlignCenter);fields.addWidget(control)
            control.setPlaceholderText('HH:MM:SS');control.textChanged.connect(self.update_duration)
        fields.addWidget(self.duration);fields.addSpacing(8)
        self.range_bar=RangeBar(self);fields.addWidget(self.range_bar,1)
        outer.addWidget(self.fields);row.addStretch()
        self.mode.currentIndexChanged.connect(lambda:self.fields.setVisible(self.mode.currentIndex()==1))
        self.fields.hide();self.update_duration()
        self.setToolTip('Trecho de um vídeo do YouTube previamente analisado. H.264/AAC com recodificação para precisão; sem download integral de reserva.')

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
        if urlparse(url).hostname not in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be'):
            raise ValueError('Esta primeira candidata aceita trechos somente do YouTube.')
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
