from .theme import C, qss
from .i18n import tr, message
"""Reference composition around the existing Window controller and controls."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox, QComboBox,
    QFrame, QGraphicsOpacityEffect, QHeaderView, QHBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QStackedWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QGridLayout)
from .history_view import HistoryPage
from .paths import default_download_dir
from .selectors import ComboBox as QComboBox
from .visuals import BrandMark, ElideLabel, MountainArt, NavigationButton, SidebarFrame, StateBadge, ThumbnailBox, icon, tile_icon


def label(text, name):
    item=QLabel(message(text)); item.setObjectName(name); item.setMinimumWidth(0)
    if name not in ('brandName','brandSub','version','platform','headerTitle','sectionLabel'): item.setWordWrap(True)
    return item


def button(text, glyph, callback, primary=False):
    item=QPushButton(message(text)); item.setIcon(icon(glyph,template='#10291e' if primary else '#e8f1fa'))  # r6: themed, and re-themed on a live mode change
    item.setIconSize(QSize(15,15)); item.setMinimumHeight(28); item.clicked.connect(callback)
    item.setCursor(Qt.CursorShape.PointingHandCursor)
    if primary: item.setObjectName('primary')
    return item


# r3: one compact control height family (Mac-like 26/28/30/32/34 px).
COMPACT_HEIGHTS={44:34,40:32,36:28,34:28,32:28,30:26}


def compact(widget, height=36):
    """Content-sized compact actions on the r3 height scale."""
    height=COMPACT_HEIGHTS.get(height,height)
    widget.setProperty('compact', True)
    widget.setMinimumHeight(height); widget.setMaximumHeight(height)
    widget.setIconSize(QSize(14,14))
    from PySide6.QtWidgets import QSizePolicy
    widget.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    return widget


def page_header(title, *right):
    """r3 toolbar-style page header: 52 px, title left, actions right."""
    header=QFrame(); header.setObjectName('pageHeader'); header.setFixedHeight(52)
    row=QHBoxLayout(header); row.setContentsMargins(24,0,24,0); row.setSpacing(10)
    header.title=label(title,'headerTitle'); row.addWidget(header.title)
    header.extra=QHBoxLayout(); header.extra.setSpacing(8); row.addLayout(header.extra,1)
    for widget in right: row.addWidget(widget)
    return header


def framed_page(header, content):
    page=QWidget(); page.setObjectName('mainPage')
    box=QVBoxLayout(page); box.setContentsMargins(0,0,0,0); box.setSpacing(0)
    box.addWidget(header); box.addWidget(content,1); page.header=header
    return page


def elided_folder(widget, path, width=150):
    from pathlib import Path as _Path
    name=_Path(path).name or str(path)
    widget.setText(widget.fontMetrics().elidedText(name, Qt.TextElideMode.ElideMiddle, width))


def build_interface(self, Collapsible):
    shell=QWidget(); shell.setObjectName('shell'); self.setCentralWidget(shell)
    outer=QHBoxLayout(shell); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
    self.sidebar=SidebarFrame(); self.sidebar.setObjectName('sidebar'); self.sidebar.setFixedWidth(216)
    sidebar=QVBoxLayout(self.sidebar); sidebar.setContentsMargins(10,16,10,12); sidebar.setSpacing(0)
    self.brand_layout=brand=QHBoxLayout(); brand.setContentsMargins(10,0,10,0); brand.setSpacing(8)
    self.brand_mark=BrandMark(20,on_click=lambda:self.toggle_theme()); brand.addWidget(self.brand_mark,0,Qt.AlignmentFlag.AlignVCenter)
    names=QVBoxLayout(); names.setSpacing(0)
    names.addWidget(label('Horizonte','brandName')); brand_sub=label('Downloader','brandSub'); brand_sub.hide(); names.addWidget(brand_sub)
    brand.addLayout(names,1)
    sidebar.addLayout(brand); sidebar.addSpacing(18)
    navigation=QVBoxLayout(); navigation.setContentsMargins(0,0,0,0); navigation.setSpacing(2)
    self.nav_buttons={}; self.nav_group=QButtonGroup(self)
    def nav_item(key,title,glyph):
        item=NavigationButton(title); item.setObjectName('nav'); item.setCheckable(True)
        item.setIcon(icon(glyph)); item.setIconSize(QSize(16,16)); item.setFixedHeight(30)
        item.setCursor(Qt.CursorShape.PointingHandCursor)
        item.clicked.connect(lambda checked=False, name=key:self.navigate(name))
        # r3: accessibility (VoiceOver/AXPress) toggles without 'clicked'; follow the checked state too.
        item.toggled.connect(lambda checked, name=key: checked and getattr(self,'pages',None) is not None and hasattr(self,'transcription_page') and self.navigate(name))
        self.nav_group.addButton(item); self.nav_buttons[key]=item
        return item
    for key,title,glyph in (('download',tr('Baixar'),'download'),('transcribe',tr('Transcrever'),'waveform'),('history',tr('Histórico'),'history')):
        navigation.addWidget(nav_item(key,title,glyph))
    self.nav_buttons['download'].setChecked(True); sidebar.addLayout(navigation)
    sidebar.addStretch(1)
    divider=QFrame(); divider.setObjectName('separator'); divider.setFixedHeight(1); sidebar.addWidget(divider); sidebar.addSpacing(8)
    sidebar.addWidget(nav_item('settings',tr('Configurações'),'settings'))
    about_item=nav_item('about',tr('Sobre'),'info'); about_item.hide(); sidebar.addWidget(about_item)  # About lives in Settings.
    _version=__import__('app.version',fromlist=['VERSION','RELEASE'])   # v1.0.2: no "TESTE" badge on a released app
    self.version_label=label('v'+_version.VERSION+('' if _version.RELEASE else ' · '+tr('TESTE')),'version'); self.version_label.setContentsMargins(10,8,10,0); sidebar.addWidget(self.version_label)
    self.mountain_art=self.sidebar.art
    outer.addWidget(self.sidebar)

    self.pages=QStackedWidget(); outer.addWidget(self.pages,1)
    self.download_scroll=QScrollArea(); self.download_scroll.setWidgetResizable(True)
    self.download_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    body=QWidget(); body.setObjectName('mainPage'); self.download_scroll.setWidget(body)
    self.download_body=body; self.main_layout=layout=QVBoxLayout(body)
    layout.setContentsMargins(24,20,24,20); layout.setSpacing(16)
    self.batch_button=compact(button(tr('Colar vários links de uma vez'),'link',lambda:self.download_queue.show_batch()),30)
    self.batch_button.setObjectName('ghost')
    self.download_header=page_header(tr('Baixar'),self.batch_button)
    self.download_page=framed_page(self.download_header,self.download_scroll)

    self.entry_panel=QFrame();self.entry_panel.setObjectName('plain')
    self.entry_layout=QVBoxLayout(self.entry_panel);self.entry_layout.setContentsMargins(0,0,0,0);self.entry_layout.setSpacing(8)
    layout.addWidget(self.entry_panel)

    url_row=QHBoxLayout(); url_row.setSpacing(8)
    url_frame=QFrame(); url_frame.setObjectName('urlField'); url_frame.setFixedHeight(34)
    field=QHBoxLayout(url_frame); field.setContentsMargins(8,0,8,0); field.setSpacing(6)
    self.paste_button=QPushButton(); self.paste_button.setObjectName('ghost'); self.paste_button.setIcon(icon('link'))
    self.paste_button.setIconSize(QSize(15,15)); self.paste_button.setFixedSize(24,24)
    self.paste_button.setToolTip(tr('Colar URL da área de transferência')); self.paste_button.setAccessibleName(tr('Colar URL'))
    self.paste_button.clicked.connect(self.paste); field.addWidget(self.paste_button)
    self.url=QLineEdit(); self.url.setObjectName('urlInput'); self.url.setClearButtonEnabled(True)
    self.url.setPlaceholderText(tr('Cole o link de um vídeo ou de uma playlist'))
    self.url.returnPressed.connect(lambda:self.download_queue.add_current()); field.addWidget(self.url,1)
    self.analyze_button=compact(button(tr('Analisar'),'search',self.analyze),34); self.analyze_button.setFixedHeight(34)
    self.analyze_button.setToolTip(tr('Analisar antes de baixar — opcional'))
    self.add_url_button=compact(button(tr('Adicionar à fila'),'download',lambda:self.download_queue.add_current()),34)
    self.add_url_button.setFixedHeight(34)
    url_row.addWidget(url_frame,1); url_row.addWidget(self.analyze_button); url_row.addWidget(self.add_url_button)
    self.entry_layout.addLayout(url_row)
    self.entry_actions=QHBoxLayout()  # r3: actions moved to the URL row and header.
    self.quick_preferences=QFrame();self.quick_preferences.setObjectName('quickPreferences')
    preferences=QVBoxLayout(self.quick_preferences);preferences.setContentsMargins(0,0,0,0);preferences.setSpacing(10)
    self.quick_preferences.setToolTip(tr('Preferências para os próximos itens'))
    self.preview_card=QFrame(); self.preview_card.setObjectName('panel')
    preview=QVBoxLayout(self.preview_card); preview.setContentsMargins(16,16,16,14); preview.setSpacing(12)
    self.preview_layout=preview
    top=QHBoxLayout(); top.setSpacing(20)
    self.thumbnail_actions=QWidget();self.thumbnail_column=QVBoxLayout(self.thumbnail_actions);self.thumbnail_column.setContentsMargins(0,0,0,0);self.thumbnail_column.setSpacing(0)
    self.thumbnail=ThumbnailBox(240,135);self.thumbnail_column.addWidget(self.thumbnail);top.addWidget(self.thumbnail_actions,0,Qt.AlignmentFlag.AlignTop)
    info=QVBoxLayout(); info.setSpacing(12);self.preview_info_layout=info
    self.preview_metadata=QWidget();metadata=QVBoxLayout(self.preview_metadata);metadata.setContentsMargins(0,0,0,0);metadata.setSpacing(3)
    self.title=ElideLabel(tr('Seu próximo download começa com um link.')); self.title.setObjectName('title')
    self.title.setMinimumHeight(22); metadata.addWidget(self.title)
    self.author=label(tr('A prévia aparecerá depois da análise.'),'author');self.author.setWordWrap(False);metadata.addWidget(self.author)
    meta=QHBoxLayout(); meta.setSpacing(10)
    self.details=label('—','muted')
    self.file_size=label('—','muted')
    self.platform=label(tr('Vídeo'),'platform')
    meta.addWidget(self.details); meta.addWidget(self.file_size); meta.addWidget(self.platform); meta.addStretch(1)
    self.metadata_row=meta; metadata.addLayout(meta);info.addWidget(self.preview_metadata)
    info.addWidget(self.quick_preferences);info.addStretch(1);top.addLayout(info,1);preview.addLayout(top)
    self.thumbnail.hide();self.preview_metadata.hide();layout.addWidget(self.preview_card)
    self.analysis_options=Collapsible(tr('Prévia e seleção de formatos'))
    layout.addWidget(self.analysis_options);self.analysis_options.hide()

    self.controls_layout=controls=QGridLayout(); controls.setHorizontalSpacing(10); controls.setVerticalSpacing(10);self.preference_fields=[]
    self.kind=QComboBox(); self.kind.addItem(icon('video'), tr('Vídeo'),'video'); self.kind.addItem(icon('audio'),tr('Somente áudio'),'audio')
    self.container=QComboBox(); self.quality=QComboBox()
    for widget in (self.kind,): widget.setIconSize(QSize(14,14))
    for title,widget,stretch in ((tr('Conteúdo'),self.kind,113),(tr('Resolução'),self.quality,104),(tr('Formato'),self.container,82)):
        field=QWidget();column=QVBoxLayout(field);column.setContentsMargins(0,0,0,0);column.setSpacing(4);column.addWidget(label(title,'fieldLabel'))
        widget.setProperty('compact',True);widget.setMinimumHeight(28); widget.setMaximumHeight(28); widget.setMinimumWidth(0)
        widget.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        widget.setMinimumContentsLength(6); column.addWidget(widget)
        self.preference_fields.append(field);controls.addWidget(field,0,len(self.preference_fields)-1)
    preferences.addLayout(controls)
    from .partial_download_ui import PartialControls
    self.partial_controls=PartialControls(self);preferences.addWidget(self.partial_controls)
    self.partial_controls.mode.setProperty('compact',True);self.partial_controls.mode.setMinimumHeight(28);self.partial_controls.mode.setMaximumHeight(28)
    field=QWidget();column=QVBoxLayout(field);column.setContentsMargins(0,0,0,0);column.setSpacing(4)
    column.addWidget(label(tr('Tipo de download'),'fieldLabel'));column.addWidget(self.partial_controls.mode)
    self.partial_controls.layout().itemAt(0).layout().itemAt(0).widget().hide()
    self.preference_fields.append(field);controls.addWidget(field,0,3)
    self.destination=QLineEdit(self.store.get('destination',str(default_download_dir())),self.quick_preferences);self.destination.hide()
    self.destination_button=compact(button('','folder',self.choose_destination),28)
    self.destination_button.setMinimumWidth(0);self.destination_button.setMaximumWidth(190)
    self.destination_button.setAccessibleName(tr('Escolher pasta'));self.destination_button.setToolTip(self.destination.text())
    elided_folder(self.destination_button,self.destination.text())
    folder_field=QWidget();folder_column=QVBoxLayout(folder_field);folder_column.setContentsMargins(0,0,0,0);folder_column.setSpacing(4)
    folder_column.addWidget(label(tr('Destino'),'fieldLabel'));folder_column.addWidget(self.destination_button)
    self.preference_fields.append(folder_field);controls.addWidget(folder_field,0,4)
    self.destination.textChanged.connect(lambda text:self.destination_button.setToolTip(text))
    self.destination.textChanged.connect(lambda text:elided_folder(self.destination_button,text))
    self.enqueue_button=button(tr('Adicionar à fila'),'download',lambda:self.download_queue.add_analyzed(),True)
    compact(self.enqueue_button,30);self.enqueue_button.setEnabled(False)
    self.thumbnail_actions.hide()
    self.validation=label('','muted'); self.validation.setWordWrap(True); self.validation.hide(); preview.addWidget(self.validation)
    # r3: one primary action per card, bottom right, with a plain summary on the left.
    self.card_footer=QHBoxLayout(); self.card_footer.setSpacing(10)
    self.card_summary=label('','muted'); self.card_summary.setWordWrap(False); self.card_summary.setProperty('i18n_verbatim',True)
    import sys as _sys
    self.shortcut_hint=label('⌘↩' if _sys.platform=='darwin' else 'Ctrl+Enter','version')
    self.card_footer.addWidget(self.card_summary,1); self.card_footer.addWidget(self.shortcut_hint); self.card_footer.addWidget(self.enqueue_button)
    preview.addLayout(self.card_footer)
    from PySide6.QtGui import QShortcut, QKeySequence
    for sequence in ('Ctrl+Return','Ctrl+Enter'):
        QShortcut(QKeySequence(sequence),self,activated=lambda:self.enqueue_button.isVisible() and self.enqueue_button.isEnabled() and self.enqueue_button.click())
    self.notice=label('','muted'); self.notice.setWordWrap(True)
    self.selection_summary=label('','muted'); self.selection_summary.setWordWrap(True)

    self.playlist_panel = QFrame(); self.playlist_panel.setObjectName('panel')
    playlist_layout = QVBoxLayout(self.playlist_panel)
    select_row = QHBoxLayout()
    self.playlist_count = QLabel(''); select_row.addWidget(self.playlist_count, 1)
    self.select_all_button = QPushButton(tr('Selecionar todos'))
    self.select_none_button = QPushButton(tr('Desmarcar todos'))
    self.select_all_button.clicked.connect(lambda: self.select_playlist_items(True))
    self.select_none_button.clicked.connect(lambda: self.select_playlist_items(False))
    select_row.addWidget(self.select_all_button); select_row.addWidget(self.select_none_button)
    playlist_layout.addLayout(select_row)
    self.playlist_table = QTableWidget(0, 4)
    self.playlist_table.setHorizontalHeaderLabels([tr('Baixar'), 'Nº', tr('Vídeo'), tr('Status')])
    self.playlist_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
    self.playlist_table.setColumnWidth(0, 60); self.playlist_table.setColumnWidth(1, 55)
    self.playlist_table.setColumnWidth(3, 140)
    self.playlist_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    self.playlist_table.verticalHeader().hide()
    self.playlist_table.setMinimumHeight(180); self.playlist_table.setMaximumHeight(260)
    self.playlist_table.itemChanged.connect(self.update_download_state)
    playlist_layout.addWidget(self.playlist_table)
    self.analysis_options.body.addWidget(self.playlist_panel); self.playlist_panel.hide()
    self.advanced = Collapsible(tr('Opções avançadas'))
    self.manual = QCheckBox(tr('Escolher um formato manualmente'))
    self.manual.toggled.connect(self.update_download_state)
    self.advanced.body.addWidget(self.manual)
    explanation = QLabel(tr('Todos os formatos da origem. Ao escolher manualmente, o áudio separado continua sendo combinado quando necessário.'))
    explanation.setWordWrap(True); explanation.setObjectName('muted'); self.advanced.body.addWidget(explanation)
    self.table = QTableWidget(0, 9)
    self.table.setHorizontalHeaderLabels([tr('Tipo'), tr('Resolução'), tr('Vídeo'), 'FPS', tr('Áudio'), tr('Origem'), 'Bitrate', tr('Tamanho'), 'ID'])
    self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    self.table.setAlternatingRowColors(True); self.table.verticalHeader().hide()
    self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    self.table.setMinimumHeight(180); self.table.setMaximumHeight(260)
    self.table.itemSelectionChanged.connect(self.update_download_state)
    self.advanced.body.addWidget(self.table)
    self.technical_selection = QLabel(''); self.technical_selection.setWordWrap(True)
    self.technical_selection.setObjectName('muted'); self.advanced.body.addWidget(self.technical_selection)
    self.analysis_options.body.addWidget(self.advanced)
    self.advanced.body.insertWidget(0,self.notice); self.advanced.body.insertWidget(1,self.selection_summary)
    self.metadata_row.addWidget(self.advanced.toggle)
    self.advanced.toggle.toggled.connect(self.advanced.setVisible)
    self.advanced.toggle.toggled.connect(lambda checked:self.analysis_options.setVisible(checked or bool(self.playlist)))
    self.advanced.toggle.toggled.connect(lambda checked:self.analysis_options.set_open(True))
    self.advanced.hide()

    self.progress_card=QFrame(); self.progress_card.setObjectName('progressCard')
    progress=QVBoxLayout(self.progress_card); progress.setContentsMargins(14,12,14,12); progress.setSpacing(8)
    head=QHBoxLayout(); head.setSpacing(22); self.status_icon=StateBadge(); head.addWidget(self.status_icon)
    message=QVBoxLayout(); message.setSpacing(4)
    self.stage=label(tr('Pronto para baixar'),'operationTitle'); self.stage.setWordWrap(True)
    self.operation_caption=label(tr('Cole um link para começar.'),'operationCaption'); self.operation_caption.setWordWrap(True)
    message.addWidget(self.stage); message.addWidget(self.operation_caption); head.addLayout(message,1)
    self.operation_details=Collapsible(tr('Detalhes da operação')); head.addWidget(self.operation_details.toggle,0,Qt.AlignmentFlag.AlignTop)
    progress.addLayout(head)
    self.queue_label=label('','muted'); self.queue_label.hide(); progress.addWidget(self.queue_label)
    self.queue_progress=QProgressBar(); self.queue_progress.setRange(0,1000); self.queue_progress.setTextVisible(False)
    self.queue_progress.hide(); progress.addWidget(self.queue_progress)
    self.progress=QProgressBar(); self.progress.setRange(0,1000); self.progress.setTextVisible(False); progress.addWidget(self.progress)
    self.metrics=label(tr('Aguardando link'),'metrics'); progress.addWidget(self.metrics)
    self.actions_layout=actions=QHBoxLayout(); actions.setSpacing(14)
    self.folder_button=button(tr('Abrir pasta'),'folder',self.open_folder,True); self.folder_button.setEnabled(False)
    self.open_button=button(tr('Reproduzir arquivo'),'play',self.open_file); self.open_button.setEnabled(False)
    self.resume_button=button(tr('Retomar playlist'),'undo',self.resume_playlist)
    self.repeat_button=button(tr('Baixar novamente'),'redownload',self.redownload_current); self.repeat_button.setObjectName('repeat'); self.repeat_button.hide()
    self.remove_current_button=button('','trash',self.remove_current_history)
    self.remove_current_button.setToolTip(tr('Remover este registro do histórico — o arquivo será mantido'))
    self.remove_current_button.setAccessibleName(tr('Remover este registro do histórico'))
    self.remove_current_button.hide()
    self.cancel_button=button(tr('Cancelar'),'close',self.cancel); self.cancel_button.setEnabled(False); self.cancel_button.hide()
    self.download_button=button(tr('Adicionar à fila'),'download',lambda:self.download_queue.add_current(),True); self.download_button.setEnabled(False)
    actions.addWidget(self.folder_button); actions.addWidget(self.open_button); actions.addStretch(1)
    for item in (self.resume_button,self.repeat_button,self.cancel_button,self.download_button): actions.addWidget(item)
    actions.addWidget(self.remove_current_button)
    for item in (self.folder_button,self.open_button,self.repeat_button,self.remove_current_button,self.cancel_button,self.download_button,self.resume_button): compact(item)
    progress.addLayout(actions)
    self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setMinimumHeight(100); self.log.setMaximumHeight(180)
    self.log.setPlaceholderText(tr('Avisos, verificação e detalhes da operação'))
    self.operation_details.body.addWidget(self.log); progress.addWidget(self.operation_details)
    self.operation_details.toggle.toggled.connect(self.operation_details.setVisible); self.operation_details.hide()
    self.analysis_options.body.addWidget(self.progress_card)
    from .queue_view import DownloadQueueView
    self.download_queue=DownloadQueueView(self,Collapsible)
    layout.addWidget(self.download_queue)

    self.other_options=options=QFrame(); options.setObjectName('otherOptions')
    option_box=QVBoxLayout(options); option_box.setContentsMargins(22,14,22,16); option_box.setSpacing(12)
    option_box.addWidget(label(tr('⌄  Outras opções'),'fieldLabel'))
    self.other_cards_layout=cards=QHBoxLayout(); cards.setSpacing(16)
    self.audio_option=button(tr('Baixar apenas áudio\nMP3, M4A e outros'),'audio',self.audio_shortcut)
    self.audio_option.setObjectName('audioOption'); self.audio_option.setIcon(tile_icon('audio')); self.audio_option.setIconSize(QSize(52,52)); self.audio_option.setMinimumHeight(76)
    self.subtitle_option=button(tr('Baixar legendas\nEm breve'),'subtitles',lambda:None)
    self.thumbnail_option=button(tr('Extrair miniatura\nEm breve'),'thumbnail',lambda:None)
    cards.addWidget(self.audio_option,1)
    for item,glyph in ((self.subtitle_option,'subtitles'),(self.thumbnail_option,'thumbnail')):
        item.setObjectName('futureOption'); item.setEnabled(False); item.setMinimumHeight(76)
        item.setIcon(tile_icon(glyph)); item.setIconSize(QSize(52,52)); item.setToolTip(tr('Recurso futuro — indisponível nesta versão'))
        opacity=QGraphicsOpacityEffect(item); opacity.setOpacity(.75); item.setGraphicsEffect(opacity)
        cards.addWidget(item,1)
    option_box.addLayout(cards); options.hide()
    layout.addStretch(1); self.pages.addWidget(self.download_page)

    self.history_page=HistoryPage(self); self.pages.addWidget(self.history_page)
    self.settings_page=QWidget(); self.settings_page.setObjectName('mainPage')
    settings=QVBoxLayout(self.settings_page); settings.setContentsMargins(24,20,24,24); settings.setSpacing(8)
    def section(title):
        if settings.count(): settings.addSpacing(10)
        settings.addWidget(label(title,'sectionLabel'))
        card=QFrame(); card.setObjectName('panel'); card.setMaximumWidth(720)
        box=QVBoxLayout(card); box.setContentsMargins(16,14,16,14); box.setSpacing(8)
        settings.addWidget(card); return card,box
    self.settings_card,settings_fields=section(tr('Downloads'))
    settings_fields.addWidget(label(tr('Pasta de destino'),'fieldLabel'))
    self.settings_destination_row=setting_row=QHBoxLayout(); setting_row.setSpacing(8)
    self.settings_destination=QLineEdit(self.destination.text());self.settings_destination.setMinimumWidth(0)
    self.settings_destination.setProperty('compact',True); self.settings_destination.setFixedHeight(28)
    self.settings_destination.editingFinished.connect(self.save_settings_destination)
    self.settings_folder_button=compact(button(tr('Escolher pasta'),'folder',self.choose_destination),28)
    setting_row.addWidget(self.settings_destination,1); setting_row.addWidget(self.settings_folder_button)
    settings_fields.addLayout(setting_row)
    settings_fields.addWidget(label(tr('O destino escolhido é preservado entre execuções.'),'muted'))
    # r6: quick verification is the default; the old full decoding stays available.
    self.full_verification=QCheckBox(tr('Verificação completa de cada arquivo (mais lenta)'))
    self.full_verification.setChecked(self.store.get('full_verification','0')=='1')
    self.full_verification.toggled.connect(lambda checked:self.store.set('full_verification','1' if checked else '0'))
    settings_fields.addWidget(self.full_verification)
    settings_fields.addWidget(label(tr('Sem esta opção, o arquivo é lido por inteiro e decodificado no início, no meio e no fim: detecta arquivos incompletos ou corrompidos em segundos.'),'muted'))
    interface_card,interface_fields=section(tr('Interface'))
    grid=QGridLayout(); grid.setHorizontalSpacing(12); grid.setVerticalSpacing(8); grid.setColumnStretch(2,1)
    grid.addWidget(label(tr('Idioma da interface'),'muted'),0,0)
    self.interface_language=QComboBox(); self.interface_language.setProperty('compact',True); self.interface_language.setFixedHeight(28); self.interface_language.setFixedWidth(220)
    from .i18n import LANGUAGES,locale
    self.interface_language.setProperty('i18n_native_names',True)
    for code,title in LANGUAGES:self.interface_language.addItem(title,code)
    self.interface_language.setCurrentIndex(self.interface_language.findData(locale()))
    self.interface_language.currentIndexChanged.connect(self.change_interface_language)
    grid.addWidget(self.interface_language,0,1)
    grid.addWidget(label(tr('Aparência'),'muted'),1,0)
    from . import theme as _theme
    self.appearance=QComboBox(); self.appearance.setProperty('compact',True); self.appearance.setFixedHeight(28); self.appearance.setFixedWidth(220)
    for title,value in ((tr('Automática (sistema)'),'system'),(tr('Clara'),'light'),(tr('Escura'),'dark')): self.appearance.addItem(title,value)
    self.appearance.setCurrentIndex(max(0,self.appearance.findData(_theme.stored_appearance())))
    self.appearance_note=label(tr('Dica: clique no logo do Horizonte para alternar entre claro e escuro.'),'muted'); self.appearance_note.hide()
    def change_appearance(*unused):
        # r6: applied at once (the app may keep running in the background, so "on reopening" never came)
        choice=self.appearance.currentData()
        try:_theme.save_appearance(choice)
        except OSError:pass
        from .theme_toggle import toggle
        toggle(self,_theme.system_mode() if choice=='system' else choice)
        self.appearance_note.show()
    self.appearance.currentIndexChanged.connect(change_appearance)
    grid.addWidget(self.appearance,1,1)
    interface_fields.addLayout(grid)
    interface_fields.addWidget(label(tr('A alteração de idioma é aplicada imediatamente.'),'muted'))
    interface_fields.addWidget(self.appearance_note)
    companion_card,companion_fields=section(tr('Extensão para navegador'))
    self.companion_button=compact(button(tr('Instalar Companion'),'link',self.open_companion_assistant),28)
    companion_fields.addWidget(self.companion_button,0,Qt.AlignmentFlag.AlignLeft)
    self.companion_auto=QCheckBox(tr('Iniciar automaticamente downloads enviados pela extensão'))
    self.companion_auto.setChecked(self.store.get('companion_auto_start','1')=='1')
    self.companion_auto.toggled.connect(lambda checked:self.store.set('companion_auto_start','1' if checked else '0'))
    companion_fields.addWidget(self.companion_auto);self.companion_auto.hide()  # r6: downloads always start by themselves
    self.background_close=QCheckBox(tr('Manter Horizonte em segundo plano ao fechar'))
    self.background_close.setChecked(self.store.get('background_on_close','1')=='1')
    self.background_close.toggled.connect(lambda checked:self.store.set('background_on_close','1' if checked else '0'))
    companion_fields.addWidget(self.background_close)
    # r5: local performance log (app/perf_log.py) — on by default, can be turned off.
    diagnostics_card,diagnostics_fields=section(tr('Diagnóstico'))
    self.performance_log=QCheckBox(tr('Registrar o desempenho de downloads e transcrições'))
    self.performance_log.setChecked(self.store.get('performance_log','1')=='1')
    self.performance_log.toggled.connect(lambda checked:self.store.set('performance_log','1' if checked else '0'))
    diagnostics_fields.addWidget(self.performance_log)
    diagnostics_fields.addWidget(label(tr('Uma linha por tarefa concluída, só neste computador, sem links, títulos ou nomes de arquivo. Um resumo é gerado a cada 20 downloads ou 10 transcrições.'),'muted'))
    def open_diagnostics():
        from .perf_log import directory
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory())))
    self.diagnostics_button=compact(button(tr('Abrir pasta de diagnóstico'),'folder',open_diagnostics),28)
    diagnostics_fields.addWidget(self.diagnostics_button,0,Qt.AlignmentFlag.AlignLeft)
    # r6: temporary data (failed/cancelled download parts, finished playlist manifests, previews).
    diagnostics_fields.addWidget(label(tr('Dados temporários'),'fieldLabel'))
    storage_row=QHBoxLayout();storage_row.setSpacing(8)
    self.storage_label=label('—','muted');self.storage_label.setWordWrap(True)
    self.storage_button=compact(button(tr('Limpar agora'),'trash',self.clean_storage),28)
    storage_row.addWidget(self.storage_label,1);storage_row.addWidget(self.storage_button,0,Qt.AlignmentFlag.AlignTop)
    diagnostics_fields.addLayout(storage_row)
    diagnostics_fields.addWidget(label(tr('Itens com mais de 14 dias são limpos automaticamente. Arquivos baixados, histórico e transcrições salvas nunca são apagados.'),'muted'))
    about_card,about_fields=section(tr('Sobre'))
    about_row=QHBoxLayout(); about_row.setSpacing(12); about_row.addWidget(BrandMark(32),0,Qt.AlignmentFlag.AlignTop)
    about_text=QVBoxLayout(); about_text.setSpacing(4)
    about_text.addWidget(label(__import__('app.version',fromlist=['product_label']).product_label(),'operationTitle'))
    about_text.addWidget(label('Downloads de vídeo e áudio, playlists e histórico local.\n'
        'Motor yt-dlp · FFmpeg / FFprobe · Interface PySide6.\n'
        'MP4 prioriza compatibilidade; MKV aceita mais codecs. '
        'A conversão de áudio não aumenta a qualidade da fonte. '
        'Use conteúdos cujo download seja permitido.','muted'))
    about_row.addLayout(about_text,1); about_fields.addLayout(about_row)
    settings.addStretch(1)
    self.settings_scroll=QScrollArea();self.settings_scroll.setWidgetResizable(True);self.settings_scroll.setWidget(self.settings_page)
    self.pages.addWidget(framed_page(page_header(tr('Configurações')),self.settings_scroll))
    self.destination.textChanged.connect(self.settings_destination.setText)

    # Kept as a page for compatibility (navigate('about')); its content also lives in Settings.
    self.about_page=QWidget(); self.about_page.setObjectName('mainPage')
    about=QVBoxLayout(self.about_page); about.setContentsMargins(24,20,24,24); about.setSpacing(12)
    about.addWidget(BrandMark(48))
    about.addWidget(label(__import__('app.version',fromlist=['product_label']).product_label(),'operationTitle'))
    description=label('Downloads de vídeo e áudio, playlists e histórico local.\n'
        'Motor yt-dlp · FFmpeg / FFprobe · Interface PySide6.\n\n'
        'MP4 prioriza compatibilidade; MKV aceita mais codecs.\n'
        'A conversão de áudio não aumenta a qualidade da fonte.\n'
        'Use conteúdos cujo download seja permitido.','muted')
    description.setWordWrap(True); about.addWidget(description); about.addStretch(1)
    self.about_scroll=QScrollArea();self.about_scroll.setWidgetResizable(True);self.about_scroll.setWidget(self.about_page)
    self.pages.addWidget(framed_page(page_header(tr('Sobre')),self.about_scroll))
    self.statusBar().hide()
