"""v1.0.5: start screen of Transcrever (AI-assistant style, same motion as Baixar and Imagens).

The bar here only forwards to the page's own source controls (Origem card): the link goes to
`page.url` and Analisar runs `page.start('analyze')`; "Arquivo" runs `page.choose_file()`.
Nothing of the transcription itself changes."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLineEdit, QPushButton

from .i18n import tr
from .interface import compact
from .visuals import icon


def attach(page):
    p = page
    from .hero_flow import HeroFlow
    from .segmented import SourceSwitch
    bar = QFrame(); bar.setObjectName('panel'); row = QHBoxLayout(bar); row.setContentsMargins(10, 9, 9, 9); row.setSpacing(8)
    p.hero_source = SourceSwitch(); row.addWidget(p.hero_source)
    p.hero_url = QLineEdit(); p.hero_url.setFixedHeight(34); p.hero_url.setPlaceholderText(tr('Cole o link do vídeo'))
    p.hero_url.returnPressed.connect(lambda: hero_go(p)); row.addWidget(p.hero_url, 1)
    p.hero_go = compact(QPushButton(tr('Analisar')), 34); p.hero_go.setObjectName('primary')
    p.hero_go.setIcon(icon('search', template='#10291e')); p.hero_go.clicked.connect(lambda: hero_go(p)); row.addWidget(p.hero_go)
    def source_changed(index):
        local = p.hero_source.currentData() == 'local'
        p.hero_url.setVisible(not local)
        p.hero_go.setText(tr('Escolher arquivo') if local else tr('Analisar'))
        p.hero_go.setIcon(icon('file' if local else 'search', template='#10291e'))
    p.hero_source.currentIndexChanged.connect(source_changed)
    # the start bar sits between the header and the work area
    p.page_box.insertWidget(p.page_box.indexOf(p.work_area), bar)
    p.page_box.setAlignment(bar, Qt.AlignmentFlag.AlignTop)
    p.hero_bar = bar
    p.new_button = compact(QPushButton(tr('Nova transcrição')), 28); p.new_button.setObjectName('ghost')
    p.new_button.setIcon(icon('plus')); p.new_button.clicked.connect(lambda: new_transcription(p)); p.new_button.hide()
    p.heading.extra.addStretch(1); p.heading.extra.addWidget(p.new_button)
    p.hero = HeroFlow(p.viewport(), p.page_box, bar,
                      tr('O que você quer transcrever?'),
                      tr('Vídeos do YouTube e de outros sites, ou um arquivo de áudio ou vídeo do computador.'),
                      [p.work_area], width=680, keep_bar=False)
    p.hero.top.setContentsMargins(24, 0, 24, 0)
    p.page_box.addStretch(0)  # takes the free height only while the work area is hidden (the bar never drifts)
    if not getattr(p, 'pending', None) and not getattr(p, 'project', None):
        p.hero.enter(animate=False)
    else:
        bar.hide()
    sync_header(p)


def sync_header(p):
    p.new_button.setVisible(not p.hero.hero)
    # v1.0.6: the section name is on the tab at the top; the header row only shows the project
    # details (and "Nova transcrição") once there is work on the page
    p.page_title.hide(); p.heading.setVisible(not p.hero.hero)


def hero_go(p):
    if p.busy(): return
    if p.hero_source.currentData() == 'local':
        p.source.setCurrentIndex(p.source.findData('local'))
        p.choose_file()  # starts the analysis when a file is chosen (and leaves the start screen)
        return
    text = p.hero_url.text().strip()
    if not text: p.hero_url.setFocus(); return
    p.source.setCurrentIndex(p.source.findData('url')); p.url.setText(text)
    p.start('analyze')


def leave(p, animate=True):
    hero = getattr(p, 'hero', None)
    if hero is not None and hero.hero:
        hero.leave(animate=animate and p.isVisible()); sync_header(p)


def new_transcription(p):
    if p.busy(): return
    p.hero_url.clear(); p.hero_source.setCurrentIndex(0)
    p.hero.enter(); sync_header(p); p.hero_url.setFocus()
