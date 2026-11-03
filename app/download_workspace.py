"""Download preparation and item inspection around the existing queue/worker."""
import copy
import json
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QWidget, QFrame, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
    QLineEdit, QScrollArea, QSplitter, QFileDialog, QProgressBar, QBoxLayout, QSizePolicy, QLayout)
from .selectors import ComboBox
from .interface import label, button, compact
from .catalog import validate_url
from .i18n import tr
from .catalog import resolution_label


class LinkInput(QPlainTextEdit):
    """One input; Enter submits a single line, Ctrl+Enter confirms a batch."""
    def text(self): return self.toPlainText()
    def setText(self, value): self.setPlainText(value)
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            lines = [line for line in self.text().splitlines() if line.strip()]
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier or len(lines) <= 1 and '\n' not in self.text():
                self.window().download_queue.add_links(); event.accept(); return
        super().keyPressEvent(event)


def parse_links(text):
    valid, invalid = [], []
    for line in text.splitlines():
        value = line.strip()
        if not value: continue
        try:
            if len(value) > 8192: raise ValueError('URL')
            value = validate_url(value)
            if value not in valid: valid.append(value)
        except ValueError: invalid.append(value)
    return valid, invalid


class Options(QFrame):
    def __init__(self, title, destination, parent=None):
        super().__init__(parent); self.setObjectName('panel')
        box = QVBoxLayout(self); box.setContentsMargins(12, 12, 12, 12); box.setSpacing(7)
        if title: box.addWidget(label(title, 'queueHeading'))
        self.kind = ComboBox(); self.kind.addItem(tr('Vídeo'), 'video'); self.kind.addItem(tr('Somente áudio'), 'audio')
        self.height = ComboBox(); self.height.addItem(tr('Melhor disponível'), None)
        for height in (4320,2160,1440,1080,720,480,360,240,144): self.height.addItem(tr('Até ')+resolution_label(height), height)
        self.container = ComboBox()
        self.destination = QLineEdit(destination); self.destination.setMinimumWidth(0)
        for title, control in ((tr('Conteúdo'), self.kind),(tr('Resolução'), self.height),(tr('Formato'),self.container)):
            box.addWidget(label(title,'fieldLabel')); control.setMinimumWidth(0);control.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);control.setMinimumContentsLength(6);control.setFixedHeight(32);control.setProperty('compact',True);box.addWidget(control)
        box.addWidget(label(tr('Destino'),'fieldLabel')); row=QHBoxLayout();row.setSpacing(6)
        self.browse=compact(button('','folder',self.choose),32);self.browse.setFixedWidth(34);self.browse.setAccessibleName(tr('Escolher pasta'))
        self.destination.setFixedHeight(32);self.destination.setProperty('compact',True)
        row.addWidget(self.destination,1);row.addWidget(self.browse);box.addLayout(row)
        self.kind.currentIndexChanged.connect(self.kinds);self.kinds()

    def kinds(self):
        previous=self.container.currentData();self.container.clear()
        values=[('MP4','mp4'),('MKV','mkv')] if self.kind.currentData()=='video' else [(tr('Original (sem recodificar)'),'original'),('MP3','mp3'),('M4A','m4a'),('OPUS','opus'),('FLAC','flac')]
        for title,value in values:self.container.addItem(title,value)
        index=self.container.findData(previous)
        if index>=0:self.container.setCurrentIndex(index)
        self.height.setEnabled(self.kind.currentData()=='video')

    def choose(self):
        path=QFileDialog.getExistingDirectory(self,tr('Escolher pasta de destino'),self.destination.text())
        if path:self.destination.setText(path);self.destination.editingFinished.emit()

    def values(self):
        destination=self.destination.text().strip()
        if not destination:raise ValueError(tr('Escolha uma pasta de destino.'))
        return dict(kind=self.kind.currentData(),height=self.height.currentData() if self.kind.currentData()=='video' else None,
                    container=self.container.currentData(),destination=str(Path(destination).expanduser().resolve()))

    def load(self, values):
        for control in (self.kind,self.height,self.container,self.destination):control.blockSignals(True)
        self.kind.setCurrentIndex(max(0,self.kind.findData(values.get('kind','video'))));self.kinds()
        self.container.setCurrentIndex(max(0,self.container.findData(values.get('container','mp4'))))
        self.height.setCurrentIndex(max(0,self.height.findData(values.get('height'))));self.destination.setText(values['destination'])
        for control in (self.kind,self.height,self.container,self.destination):control.blockSignals(False)


class DownloadWorkspace:
    def __init__(self, window):
        self.w=window;self.identity=None;self.mode='empty';self.details_requested=False;self.details_closed=False;self.loading=False;self.preview_values=None
        w=window;queue=w.download_queue
        # Reuse the original controls for optional catalog/manual format selection.
        w.entry_layout.insertWidget(0,label(tr('1. Adicionar links'),'queueHeading'))
        w.batch_button.hide();queue.batch.hide();queue.input=w.url
        self.count=label('','muted');w.entry_layout.addWidget(self.count)
        w.url.setMinimumWidth(0);w.url.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        w.url.setPlaceholderText(tr('Cole um ou vários links, um por linha.'));w.url.setToolTip(tr('Enter adiciona um link. Ctrl+Enter confirma vários links.'))
        w.url.textChanged.connect(self.count_links)
        self.defaults=Options(tr('2. Configurações padrão'),w.store.get('destination',w.destination.text()))
        try:values=json.loads(w.store.get('download_defaults','{}'))
        except (ValueError,TypeError):values={}
        values['destination']=w.store.get('destination',w.destination.text());self.defaults.load(values)
        for control in (self.defaults.kind,self.defaults.height,self.defaults.container):control.currentIndexChanged.connect(self.save_defaults)
        self.defaults.destination.editingFinished.connect(self.save_defaults)
        self.defaults.destination.textChanged.connect(w.settings_destination.setText)
        w.destination.textChanged.disconnect(w.settings_destination.setText)
        self.defaults_note=label(tr('Preferências para novos itens. A fila existente não será alterada.'),'muted');self.defaults.layout().addWidget(self.defaults_note)
        self.start=compact(button(tr('Iniciar fila'),'play',queue.toggle,True),38);self.defaults.layout().addWidget(self.start)
        self.left=QWidget();left=QVBoxLayout(self.left);left.setContentsMargins(0,0,0,0);left.setSpacing(10);left.addWidget(w.entry_panel);left.addWidget(self.defaults);left.addStretch()
        self.left_scroll=self.scroll(self.left);self.left_scroll.setMinimumWidth(230)
        self.details=QFrame();self.details.setObjectName('panel');self.details.setMinimumWidth(0);self.details.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);details=QVBoxLayout(self.details);details.setContentsMargins(10,10,10,10);details.setSpacing(8);details.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        head=QHBoxLayout();head.addWidget(label(tr('Detalhes do item'),'queueHeading'),1)
        hide=compact(button('','close',self.hide_details),28);hide.setFixedWidth(30);hide.setAccessibleName(tr('Recolher detalhes'));head.addWidget(hide);details.addLayout(head)
        self.empty=label(tr('Selecione um item da fila ou analise um link.'),'muted');details.addWidget(self.empty)
        w.preview_layout.itemAt(0).layout().setDirection(QBoxLayout.Direction.TopToBottom)
        w.thumbnail.setFixedSize(248,140)
        for field in w.preference_fields:w.controls_layout.removeWidget(field)
        for index,field in enumerate(w.preference_fields):w.controls_layout.addWidget(field,index,0)
        for index in range(4):w.controls_layout.setColumnStretch(index,1 if index==0 else 0)
        w.metadata_row.removeWidget(w.advanced.toggle)
        details.addWidget(w.preview_card);details.addWidget(w.advanced.toggle);details.addWidget(w.analysis_options)
        self.analyzed_add=compact(button(tr('Adicionar à fila'),'download',self.add_analyzed,True),36);details.addWidget(self.analyzed_add)
        self.task_options=Options('',self.defaults.destination.text());details.addWidget(self.task_options)
        self.apply=compact(button(tr('Aplicar ao item'),'check',self.apply_item),34);details.addWidget(self.apply)
        self.info=label('','muted');details.addWidget(self.info)
        self.status=label('','queueStatus');details.addWidget(self.status)
        self.progress=QProgressBar();self.progress.setTextVisible(True);details.addWidget(self.progress)
        self.actions=QWidget();actions=QVBoxLayout(self.actions);actions.setContentsMargins(0,0,0,0);actions.setSpacing(6);self.action_buttons={}
        for name,title,glyph in [('play','Reproduzir arquivo','play'),('folder','Abrir pasta','folder'),('source','Abrir na origem','link'),('cancel','Cancelar','close'),('retry','Tentar novamente','undo'),('remove','Remover da lista','trash')]:
            control=compact(button(tr(title),glyph,lambda checked=False,key=name:self.action(key)),32);control.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);actions.addWidget(control);self.action_buttons[name]=control
        details.addWidget(self.actions);details.addStretch()
        self.right_scroll=self.scroll(self.details);self.right_scroll.setMinimumWidth(270)
        self.splitter=QSplitter(Qt.Orientation.Horizontal);self.splitter.setChildrenCollapsible(False)
        self.splitter.addWidget(self.left_scroll);self.splitter.addWidget(queue);self.splitter.addWidget(self.right_scroll)
        self.splitter.setStretchFactor(0,0);self.splitter.setStretchFactor(1,1);self.splitter.setStretchFactor(2,0)
        self.splitter.setSizes([250,620,290])
        while w.main_layout.count()>1:
            item=w.main_layout.takeAt(1)
            if item.widget() and item.widget() not in (w.entry_panel,w.preview_card,w.analysis_options,queue):item.widget().hide()
        w.main_layout.addWidget(self.splitter,1);w.main_layout.setContentsMargins(12,16,12,12)
        w.download_scroll.setWidgetResizable(True)
        self.show_button=compact(button(tr('Detalhes do item'),'info',self.show_details),30);queue.layout().insertWidget(1,self.show_button)
        queue.setMinimumWidth(300);queue.table.setMinimumHeight(160);queue.table.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        queue.table.itemSelectionChanged.connect(self.selection_changed)
        self.count_links();self.set_mode('empty');self.adapt()

    @staticmethod
    def scroll(widget):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);scroll.setWidget(widget);scroll.setFrameShape(QFrame.Shape.NoFrame);return scroll

    def save_defaults(self,*args):
        try:values=self.defaults.values()
        except ValueError:return
        destination=values.pop('destination');self.w.store.set('destination',destination)
        self.w.store.set('download_defaults',json.dumps(values));self.defaults.destination.setToolTip(destination)

    def count_links(self):
        valid,invalid=parse_links(self.w.url.text());n=len(valid)
        self.count.setText(tr('{count} links identificados').format(count=n)+(tr(' · {count} inválidos').format(count=len(invalid)) if invalid else ''))
        self.w.add_url_button.setText(tr('Adicionar {count} à fila').format(count=n) if n>1 else tr('Adicionar à fila'))
        self.w.add_url_button.setEnabled(bool(n) and n<=100 and self.w.download_queue.model is not None)

    def prepare_analysis(self):
        valid,invalid=parse_links(self.w.url.text())
        if not valid and invalid:validate_url(invalid[0])
        if len(valid)!=1 or invalid:raise ValueError(tr('Para analisar, informe apenas um link válido.'))
        self.identity=None;self.set_mode('analysis');self.show_details()
        values=self.defaults.values();w=self.w
        w.kind.setCurrentIndex(w.kind.findData(values['kind']));w.container.setCurrentIndex(w.container.findData(values['container']))
        w.quality.setCurrentIndex(max(0,w.quality.findData(values['height'])));w.destination.setText(values['destination'])

    def set_mode(self, mode):
        self.mode=mode;w=self.w
        w.advanced.toggle.setVisible(mode=='analysis' and not bool(w.playlist))
        self.empty.setVisible(mode=='empty');w.preview_card.setVisible(mode!='empty');w.quick_preferences.setVisible(mode=='analysis')
        for control in (self.analyzed_add,):control.setVisible(mode=='analysis')
        self.analyzed_add.setEnabled(mode=='analysis' and not w.busy() and bool(w.catalog or w.playlist) and bool(w.download_button.isEnabled()))
        w.analysis_options.setVisible(mode=='analysis' and (bool(w.playlist) or w.advanced.toggle.isChecked()))
        for control in (self.task_options,self.apply,self.info,self.status,self.progress,self.actions):control.setVisible(mode=='task')

    def add_analyzed(self):
        if self.w.playlist:
            queue=self.w.download_queue;values=dict(action='playlist_download',**self.analysis_policy());playlist=copy.deepcopy(self.w.playlist)
            values.update(playlist=playlist,selected=self.w.selected_playlist_indices(),policy={key:values[key] for key in ('kind','container','height','audio_language') if key in values})
            if not values['selected']:return
            if queue.confirm(values):queue.add([playlist['url']],values,playlist['title'],metadata=playlist)
        else:self.w.download_queue.add_analyzed()

    def analysis_policy(self):
        w=self.w;destination=w.destination.text().strip()
        if not destination:raise ValueError(tr('Escolha uma pasta de destino.'))
        return dict(kind=w.kind.currentData(),container=w.container.currentData(),height=w.quality.currentData(),destination=str(Path(destination).expanduser().resolve()),**({'audio_language':w.store.get('audio_language')} if w.store.get('audio_language') else {}))

    def selection_changed(self):
        if not self.loading:
            identity=self.w.download_queue.selected_id()
            if identity:self.show_item(identity);self.show_details()

    def show_item(self,identity,force=False):
        queue=self.w.download_queue;item=queue.model.get(identity) if queue.model else None
        if not item:
            if self.mode=='task':self.identity=None;self.set_mode('empty')
            return
        changed=self.identity!=identity or self.mode!='task';self.identity=identity;self.set_mode('task')
        if changed or force:self.task_options.load(item['job'])
        preview_values=tuple(item.get(key) for key in ('id','title','author','thumbnail','duration'))
        if changed or force or self.preview_values!=preview_values:
            self.preview_values=preview_values;self.w.display_preview(item,item['url'])
        editable=item['status']=='pending' and not item.get('started') and not item.get('manifest')
        self.task_options.setEnabled(editable);self.apply.setVisible(editable)
        self.status.setText(queue.status_text(item));self.status.setToolTip(item.get('error',''))
        from .status_palette import colorize,display_state
        state=display_state(item,queue.active_id,queue.phase);colorize(self.status,'downloading' if state=='processing' else state)  # finishing a download: green
        requested=tr('Até ')+resolution_label(item['job']['height']) if item['job'].get('height') else tr('Melhor disponível')
        actual=resolution_label(item['resolution']) if item.get('resolution') else '—'
        self.info.setText(tr('Solicitado: {requested} · Efetivo: {actual}').format(requested=requested,actual=actual)+('\n'+item['error'] if item.get('error') else ''))
        percent=item.get('percent');self.progress.setRange(0,100 if percent is not None or item['status']!='running' else 0)
        if percent is not None:self.progress.setValue(min(100 if item['status']=='completed' else 99,int(percent)))
        self.progress.setVisible(item['status']=='running')
        for name,control in self.action_buttons.items():
            control.setVisible(name=='source' or name in ('play','folder') and item['status']=='completed' and bool(item.get('path')) or name=='cancel' and item['status']=='running' or name=='retry' and item['status'] in ('failed','cancelled') or name=='remove' and item['status']!='running')

    def apply_item(self):
        q=self.w.download_queue;item=q.model.get(self.identity)
        if not item or item['status']!='pending' or item.get('started') or item.get('manifest'):return
        try:
            job=copy.deepcopy(item['job']);job.update(self.task_options.values())
            if job['action']=='playlist_download':
                job['policy']={key:job[key] for key in ('kind','container','height','audio_language') if key in job}
            else:job['action']='queued_download'
            for key in ('plan','selected_has_video','selected_height'):job.pop(key,None)
            q.model.update(self.identity,job=job);q.refresh();self.show_item(self.identity,True)
        except (ValueError,OSError) as exc:q.error(str(exc))

    def action(self,name):
        q=self.w.download_queue;item=q.model.get(self.identity)
        if not item:return
        if name=='source':QDesktopServices.openUrl(QUrl(item['url']))
        elif name=='folder':q.open_row_folder(item['id'])
        elif name=='play':self.w.open_history_file(item)
        elif name=='cancel' and item['id']==q.active_id:self.w.cancel()
        elif name=='remove' and item['status']!='running':
            q.model.remove_records([item['id']]);self.identity=None;self.set_mode('empty');q.refresh()
        elif name=='retry' and item['status'] in ('failed','cancelled'):
            job=copy.deepcopy(item['job'])
            if job['action']=='download':
                job['action']='queued_download'
                for key in ('plan','selected_has_video','selected_height'):job.pop(key,None)
            q.model.update(item['id'],job=job,status='pending',percent=None,error='');q.refresh();q.schedule()

    def show_details(self):
        self.details_requested=True;self.details_closed=False;self.adapt()
    def hide_details(self):
        self.details_requested=False;self.details_closed=True;self.adapt()
    def adapt(self):
        w=self.w
        wide=w.width()>=1380;compact=w.width()<1080
        self.right_scroll.setVisible(wide and not self.details_closed or self.details_requested)
        self.show_button.setVisible(not wide or not self.right_scroll.isVisible())
        self.left_scroll.setVisible(not (compact and self.details_requested))
        w.download_queue.setVisible(not (not wide and self.details_requested))
        w.thumbnail.setFixedSize(248,140)
        w.main_layout.setContentsMargins(12,16,12,12)
        layout_width=w.download_scroll.viewport().width()
        if wide and getattr(self,'layout_width',None)!=layout_width:self.splitter.setSizes([250,max(400,layout_width-570),285])
        self.layout_width=layout_width
        self.start.setEnabled(w.download_queue.toggle_button.isEnabled());self.start.setText(w.download_queue.toggle_button.text())

