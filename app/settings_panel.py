"""v1.0.6: Configurações v2 (canvas "Configurações (janela única)").

A sheet over the window: the categories on the left (Geral, Baixar, Imagens, Transcrever, Sons,
Navegador e Companion, Armazenamento, Sobre) and, on the right, the title, one line saying what the
category is for and its options as rows (title + explanation on the left, the control on the right).
The rows that already existed are the same widgets as before (moved here, same behaviour and the
same saved values); the new rows save to the same Store."""
import json
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
                               QStackedWidget, QVBoxLayout, QWidget)

from .chat_widgets import EASE, Segments, animate, calm
from . import motion as M   # c037: the motion rule
from .i18n import tr
from .visuals import icon

CATEGORIES = (
    ('geral', 'Geral', 'settings', 'Como o Horizonte abre, aparece e fala com você.'),
    ('baixar', 'Baixar', 'download', 'Os padrões que aparecem marcados quando você cola um link na aba Baixar.'),
    ('imagens', 'Imagens', 'image', 'Para thumbnails do YouTube e fotos do Instagram.'),
    ('transcrever', 'Transcrever', 'waveform', 'A transcrição roda neste computador. Nada sai dele.'),
    ('sons', 'Sons', 'audio', 'Avisos curtos quando algo termina ou dá errado.'),
    ('companion', 'Navegador e Companion', 'link', 'O Companion leva o Horizonte para a página do vídeo no navegador.'),
    ('armazenamento', 'Armazenamento', 'folder', 'Onde ficam os registros e os dados temporários.'),
    ('sobre', 'Sobre', 'info', 'Versão, motores e licenças.'),
)

QUALITIES = ((None, 'Melhor disponível'), (2160, '2160p (4K)'), (1440, '1440p'), (1080, '1080p'), (720, '720p'), (480, '480p'))
VIDEO_FORMATS = (('mp4', 'MP4'), ('mkv', 'MKV'))
AUDIO_FORMATS = (('mp3', 'MP3'), ('m4a', 'M4A'), ('original', 'Original'))
THUMB_SIZES = (('maxresdefault', 'Máxima'), ('sddefault', 'Alta'), ('hqdefault', 'Média'))


def defaults(store):
    """The Baixar defaults chosen here: quality (None = best), video and audio format, direct start."""
    try: quality = int(store.get('default_quality', '') or 0) or None
    except ValueError: quality = None
    return {'quality': quality, 'video': store.get('default_video_format', 'mp4') or 'mp4',
            'audio': store.get('default_audio_format', 'mp3') or 'mp3', 'direct': store.get('download_direct', '0') == '1'}


class Row(QWidget):
    """Title and explanation on the left, the control(s) on the right."""
    def __init__(self, title, description, *controls):
        super().__init__(); self.setObjectName('settingRow')
        row = QHBoxLayout(self); row.setContentsMargins(16, 12, 16, 12); row.setSpacing(16)
        text = QVBoxLayout(); text.setSpacing(3)
        self.heading = QLabel(title); self.heading.setObjectName('settingTitle'); self.heading.setWordWrap(True); text.addWidget(self.heading)
        if description:
            note = QLabel(description); note.setObjectName('muted'); note.setWordWrap(True); text.addWidget(note)
        row.addLayout(text, 1)
        for control in controls: row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)


def combo(store, key, values, default, on_change=None):
    box = QComboBox(); box.setProperty('compact', True); box.setFixedHeight(32); box.setMinimumWidth(190)
    for value, title in values: box.addItem(tr(title), value)
    current = store.get(key, '' if default is None else str(default))
    index = next((i for i, (value, _) in enumerate(values) if str(value if value is not None else '') == current), 0)
    box.setCurrentIndex(index)
    def changed(i):
        value = box.itemData(i); store.set(key, '' if value is None else str(value))
        if on_change: on_change(value)
    box.currentIndexChanged.connect(changed)
    return box


def segments(store, key, values, default, on_change=None):
    control = Segments([tr(title) for _, title in values]); control.setMinimumWidth(70 * len(values))
    current = store.get(key, default)
    control.set_index(next((i for i, (value, _) in enumerate(values) if value == current), 0))
    def changed(i):
        store.set(key, values[i][0])
        if on_change: on_change(values[i][0])
    control.changed.connect(changed)
    return control


def switch(store, key, default, on_change=None):
    from .switch import Switch
    control = Switch(''); control.setFixedSize(46, 30); control.setChecked(store.get(key, default) == '1')
    def changed(checked):
        store.set(key, '1' if checked else '0')
        if on_change: on_change(checked)
    control.toggled.connect(changed)
    return control


def ghost(text, callback, glyph=None):
    button = QPushButton(tr(text)); button.setObjectName('pillSmall'); button.setFixedHeight(34); button.setCursor(Qt.CursorShape.PointingHandCursor)
    if glyph: button.setIcon(icon(glyph))
    button.clicked.connect(callback); return button


class SettingsPanel(QWidget):
    def __init__(self, window):
        super().__init__(); self.window = window; self.setObjectName('settingsBackdrop'); self.current = None
        outer = QHBoxLayout(self); outer.setContentsMargins(28, 18, 28, 24); outer.addStretch(1)
        self.sheet = QFrame(); self.sheet.setObjectName('settingsSheet'); self.sheet.setMaximumWidth(1040)
        self.sheet.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding); outer.addWidget(self.sheet, 100); outer.addStretch(1)
        body = QHBoxLayout(self.sheet); body.setContentsMargins(0, 0, 0, 0); body.setSpacing(0)

        nav = QFrame(); nav.setObjectName('settingsNav'); nav.setFixedWidth(236); body.addWidget(nav)
        nav_box = QVBoxLayout(nav); nav_box.setContentsMargins(12, 18, 12, 18); nav_box.setSpacing(2)
        heading = QLabel(tr('Configurações')); heading.setObjectName('settingsNavTitle'); heading.setContentsMargins(12, 0, 0, 10); nav_box.addWidget(heading)
        self.group = QButtonGroup(self); self.nav_buttons = {}
        for key, title, glyph, _ in CATEGORIES:
            button = QPushButton(tr(title)); button.setObjectName('settingsCategory'); button.setCheckable(True); button.setFixedHeight(38)
            button.setIcon(icon(glyph)); button.setIconSize(QSize(16, 16)); button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, k=key: self.show_category(k)); self.group.addButton(button)
            self.nav_buttons[key] = button; nav_box.addWidget(button)
        nav_box.addStretch(1)

        right = QVBoxLayout(); right.setContentsMargins(28, 22, 20, 16); right.setSpacing(6); body.addLayout(right, 1)
        head = QHBoxLayout(); self.title = QLabel(); self.title.setObjectName('settingsTitle'); head.addWidget(self.title); head.addStretch(1)
        close = QPushButton(); close.setObjectName('roundIcon'); close.setIcon(icon('close')); close.setFixedSize(34, 34)
        close.setToolTip(tr('Fechar')); close.setAccessibleName(tr('Fechar configurações')); close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(self.close_panel); head.addWidget(close); right.addLayout(head)
        self.lead = QLabel(); self.lead.setObjectName('replyMuted'); self.lead.setWordWrap(True); right.addWidget(self.lead); right.addSpacing(10)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); right.addWidget(self.scroll, 1)
        self.stack = QStackedWidget(); holder = QWidget(); holder.setObjectName('settingsContent'); hb = QVBoxLayout(holder)
        hb.setContentsMargins(0, 0, 8, 8); hb.addWidget(self.stack); hb.addStretch(1); self.scroll.setWidget(holder)
        self.pages = {}
        for key, *_ in CATEGORIES:
            page = QWidget(); box = QVBoxLayout(page); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(14)
            card = QFrame(); card.setObjectName('settingsCard'); rows = QVBoxLayout(card); rows.setContentsMargins(0, 0, 0, 0); rows.setSpacing(0)
            page.extra = box; page.card = card; page.rows = rows; box.addWidget(card); box.addStretch(1)
            self.pages[key] = page; self.stack.addWidget(page)
        self.fill()
        self.show_category('geral', animate_it=False)

    # ------------------------------------------------------------------ content
    def add(self, key, widget):
        page = self.pages[key]
        if widget is None: return
        if page.rows.count():
            line = QFrame(); line.setObjectName('separator'); line.setFixedHeight(1); page.rows.addWidget(line)
        widget.setParent(None); page.rows.addWidget(widget); widget.show()

    def old(self, title):
        return self.window.settings_rows.get(tr(title))

    def fill(self):
        w = self.window; store = w.store
        # Geral
        self.add('geral', self.old('Idioma da interface'))
        self.add('geral', self.old('Tema'))
        from . import backdrop   # c032: the background texture
        self.backdrop_choice = combo(store, 'backdrop', backdrop.KINDS, backdrop.DEFAULT, lambda value: getattr(w, 'backdrop', None) is not None and w.backdrop.set_kind(value))
        self.add('geral', Row(tr('Fundo'), tr('Uma textura discreta atrás das telas.'), self.backdrop_choice))
        self.open_choice = segments(store, 'open_section', (('download', 'Baixar'), ('last', 'Última aba usada')), 'download')
        self.add('geral', Row(tr('Ao abrir, mostrar'), tr('A aba que aparece quando você abre o Horizonte.'), self.open_choice))
        self.reduce_switch = switch(store, 'reduce_motion', '0', self.apply_motion)
        self.add('geral', Row(tr('Reduzir animações'), tr('Troca os deslizes e brilhos por transições simples.'), self.reduce_switch))
        # Baixar
        self.add('baixar', self.old('Pasta de destino'))
        self.quality_choice = combo(store, 'default_quality', QUALITIES, None)
        self.add('baixar', Row(tr('Qualidade padrão'), tr('Se o vídeo não tiver essa qualidade, baixa a maior abaixo dela.'), self.quality_choice))
        self.video_choice = segments(store, 'default_video_format', VIDEO_FORMATS, 'mp4')
        self.add('baixar', Row(tr('Formato de vídeo'), tr('MP4 abre em qualquer lugar. MKV guarda mais faixas de áudio e legenda.'), self.video_choice))
        self.audio_choice = segments(store, 'default_audio_format', AUDIO_FORMATS, 'mp3')
        self.add('baixar', Row(tr('Formato de áudio'), tr('Usado quando você escolhe "Áudio". Original guarda o áudio como o site entrega, sem converter.'), self.audio_choice))
        self.direct_switch = switch(store, 'download_direct', '0')
        self.add('baixar', Row(tr('Baixar direto com os padrões'), tr('Pula a escolha de opções e começa assim que o link é analisado. Playlists e trechos continuam pedindo a escolha.'), self.direct_switch))
        self.add('baixar', self.old('Verificação completa de cada arquivo (mais lenta)'))
        # Imagens
        images = getattr(w, 'images_page', None)
        self.images_format = segments(store, 'images_format', (('original', 'Original'), ('jpg', 'JPG'), ('png', 'PNG')), 'original',
                                      lambda value: images is not None and images.set_output(value))
        self.add('imagens', Row(tr('Salvar como'), tr('Original mantém o arquivo como veio do site, sem perder qualidade.'), self.images_format))
        self.images_size = combo(store, 'images_default_size', THUMB_SIZES, 'maxresdefault')
        self.add('imagens', Row(tr('Tamanho da thumbnail'), tr('O tamanho que já vem marcado para thumbnails do YouTube (se o vídeo tiver).'), self.images_size))
        self.images_all = switch(store, 'images_select_all', '0')   # c028: photos come unmarked
        self.add('imagens', Row(tr('Marcar todas as fotos de um post'), tr('Em carrosséis do Instagram, todas vêm selecionadas.'), self.images_all))
        self.images_open = switch(store, 'images_open_folder', '0')
        self.add('imagens', Row(tr('Abrir a pasta ao terminar'), tr('Mostra as imagens na pasta assim que baixam.'), self.images_open))
        if images is not None:
            self.add('imagens', Row(tr('Pasta das imagens'), tr('Uma pasta "Imagens" dentro da pasta de destino dos downloads.'), ghost('Abrir pasta', lambda: images.open_folder(None), 'folder')))
        # Transcrever
        page = getattr(w, 'transcription_page', None)
        if page is not None:
            self.transcription_folder = QLabel(); self.transcription_folder.setObjectName('muted'); self.transcription_folder.setWordWrap(True)
            def sync_folder(*unused): self.transcription_folder.setText(page.destination.text())
            page.destination.textChanged.connect(sync_folder); sync_folder()
            row = Row(tr('Pasta das transcrições'), None, ghost('Escolher…', page.choose)); row.layout().itemAt(0).layout().addWidget(self.transcription_folder)
            self.add('transcrever', row)
            languages = [(page.language.itemData(i), page.language.itemText(i)) for i in range(page.language.count())]
            if languages:
                self.language_choice = QComboBox(); self.language_choice.setProperty('compact', True); self.language_choice.setFixedHeight(32); self.language_choice.setMinimumWidth(190)
                for value, title in languages: self.language_choice.addItem(title, value)
                saved = store.get('transcription_language', '')
                index = self.language_choice.findData(saved) if saved else page.language.currentIndex()
                self.language_choice.setCurrentIndex(max(0, index)); page.language.setCurrentIndex(max(0, index))
                def language(i):
                    store.set('transcription_language', str(self.language_choice.itemData(i) or ''))
                    if not page.busy(): page.language.setCurrentIndex(i)
                self.language_choice.currentIndexChanged.connect(language)
                self.add('transcrever', Row(tr('Idioma padrão'), tr('Automático reconhece o idioma pelo áudio.'), self.language_choice))
            note = QLabel(tr('As outras opções da transcrição ficam na própria aba Transcrever.')); note.setObjectName('muted'); note.setWordWrap(True)
            self.pages['transcrever'].extra.insertWidget(1, note)
        # Sons
        for title in ('Download concluído', 'Transcrição concluída', 'Algo deu errado', 'Na fila, tocar só quando tudo terminar'):
            self.add('sons', self.old(title))
        # Navegador e Companion
        self.add('companion', self.old('Companion'))
        self.add('companion', self.old('Manter Horizonte em segundo plano ao fechar'))
        # Armazenamento
        for title in ('Registrar o desempenho de downloads e transcrições', 'Pasta de diagnóstico', 'Dados temporários'):
            self.add('armazenamento', self.old(title))
        self.add('armazenamento', Row(tr('Limpar o Histórico'), tr('Tira os itens da lista. Os arquivos continuam nas pastas.'),
                                     ghost('Limpar…', lambda: w.history_page.clear_history())))
        # Sobre
        about = getattr(w, 'settings_about', None)
        if about is not None: self.add('sobre', about)

    # ------------------------------------------------------------------ behaviour
    def apply_motion(self, checked):
        from . import completion_glow
        completion_glow.set_user_reduce(bool(checked))

    def show_category(self, key, animate_it=True):
        entry = next(c for c in CATEGORIES if c[0] == key)
        self.current = key; self.nav_buttons[key].setChecked(True)
        self.title.setText(tr(entry[1])); self.lead.setText(tr(entry[3]))
        page = self.pages[key]; self.stack.setCurrentWidget(page); self.scroll.verticalScrollBar().setValue(0)
        for other in self.pages.values():
            other.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred if other is page else QSizePolicy.Policy.Ignored)
        self.stack.adjustSize()
        from .chat_widgets import fades
        if animate_it and not calm() and self.isVisible() and fades():
            from PySide6.QtWidgets import QGraphicsOpacityEffect
            effect = QGraphicsOpacityEffect(page); effect.setOpacity(0.0); page.setGraphicsEffect(effect)
            def step(t): effect.setOpacity(t); page.setContentsMargins(0, int(8 * (1 - t)), 0, 0)
            animate(page, M.SLOW, step, M.smooth(), done=lambda: (page.setGraphicsEffect(None), page.setContentsMargins(0, 0, 0, 0)))

    def close_panel(self):
        self.window.navigate(getattr(self.window, '_last_section', 'download') or 'download')

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape: self.close_panel(); return
        super().keyPressEvent(event)


def install(window):
    """Put the panel where the Configurações page was (index 2)."""
    panel = SettingsPanel(window)
    old = window.pages.widget(2); window.pages.removeWidget(old); old.hide()
    window.pages.insertWidget(2, panel); window.settings_panel = panel
    window.settings_scroll = panel.scroll
    return panel
