"""Minimal timestamp inputs; existing formats, resolutions and queue are reused."""
import json
from urllib.parse import urlparse
from PySide6.QtWidgets import QWidget,QHBoxLayout,QVBoxLayout,QLabel,QComboBox,QLineEdit
from .partial_download import create,seconds,timestamp

class PartialControls(QWidget):
    def __init__(self,window):
        super().__init__();self.window=window
        outer=QVBoxLayout(self);outer.setContentsMargins(0,4,0,4);outer.setSpacing(4)
        row=QHBoxLayout();outer.addLayout(row)
        row.addWidget(QLabel('Tipo de download'))
        self.mode=QComboBox();self.mode.addItems(['Vídeo completo','Selecionar trecho']);row.addWidget(self.mode)
        self.fields=QWidget();fields=QHBoxLayout(self.fields);fields.setContentsMargins(0,0,0,0)
        self.start=QLineEdit('00:00');self.end=QLineEdit('00:10');self.duration=QLabel()
        for title,control in [('Início',self.start),('Fim',self.end)]:
            fields.addWidget(QLabel(title));control.setMaximumWidth(105);fields.addWidget(control)
            control.setPlaceholderText('HH:MM:SS');control.textChanged.connect(self.update_duration)
        fields.addWidget(self.duration);fields.addStretch();outer.addWidget(self.fields);row.addStretch()
        self.mode.currentIndexChanged.connect(lambda:self.fields.setVisible(self.mode.currentIndex()==1))
        self.fields.hide();self.update_duration()
        self.setToolTip('Trecho de um vídeo do YouTube previamente analisado. H.264/AAC com recodificação para precisão; sem download integral de reserva.')

    def update_duration(self):
        try:
            value=seconds(self.end.text())-seconds(self.start.text())
            self.duration.setText('Duração: '+timestamp(value) if value>0 else 'Intervalo inválido')
        except ValueError:self.duration.setText('Use MM:SS ou HH:MM:SS')

    def selection(self):
        if self.mode.currentIndex()==0:return None
        w=self.window;c=w.catalog or {};url=w.url.text().strip()
        if not c or w.catalog_url!=url or w.playlist:raise ValueError('Analise um vídeo individual antes de selecionar o trecho.')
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
