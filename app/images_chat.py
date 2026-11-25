"""v1.0.6: Imagens as a conversation (canvas "Janela única", aba Imagens).

The page keeps its own engine (analysis in the background, the YouTube sizes, the Instagram grid,
save/copy, the Companion entry); this only changes where things are: the link box starts in the
centre with "Qual imagem você quer hoje?", the link becomes a message, and the result of the
analysis (the thumbnail with its size, or the photos of the post) is Horizonte's reply."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .chat_shell import ChatShell
from .chat_widgets import Block
from .i18n import tr


def attach(page):
    shell = ChatShell(page, tr('Qual imagem você quer hoje?'), tr('Cole o link de um vídeo do YouTube ou de um post do Instagram'),
                      tr('Thumbnails do YouTube e fotos ou vídeos de posts do Instagram.'))
    page.chat = shell
    page.header.hide(); page.scroll.hide()
    page.layout().addWidget(shell)

    intro = QLabel(); intro.setObjectName('replyText'); intro.setWordWrap(True); shell.intro_label = intro
    shell.intro = Block(intro); shell.reply.addWidget(shell.intro)
    page.stack.setParent(None); page.stack_gap.hide()
    holder = QWidget(); box = QVBoxLayout(holder); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(10); box.addWidget(page.stack)
    tools = QHBoxLayout(); tools.setSpacing(10)
    folder = QPushButton(tr('Salva em Imagens › Horizonte Downloader')); folder.setObjectName('linkMuted'); folder.setCursor(Qt.CursorShape.PointingHandCursor)
    folder.clicked.connect(lambda: page.open_folder(None)); shell.folder_link = folder; tools.addWidget(folder); tools.addStretch(1)
    page.options_button.setObjectName('linkMuted'); page.options_button.setText(tr('Opções')); page.options_button.setFixedHeight(28)
    page.options_button.setMinimumWidth(0); page.options_button.setMaximumWidth(16777215); tools.addWidget(page.options_button)
    box.addLayout(tools)
    shell.result = Block(holder); shell.reply.addWidget(shell.result)
    page.stack.show()

    error = QWidget(); el = QVBoxLayout(error); el.setContentsMargins(0, 0, 0, 0); el.setSpacing(10)
    shell.error_label = QLabel(); shell.error_label.setObjectName('replyText'); shell.error_label.setWordWrap(True); el.addWidget(shell.error_label)
    again = QPushButton(tr('Tentar de novo')); again.setObjectName('pillSmall'); again.setFixedHeight(34); again.setCursor(Qt.CursorShape.PointingHandCursor)
    again.clicked.connect(lambda: page.analyze()); row = QHBoxLayout(); row.addWidget(again); row.addStretch(1); el.addLayout(row)
    shell.error = Block(error); shell.reply.addWidget(shell.error)
    shell.blocks = (shell.intro, shell.result, shell.error)

    # the look of the conversation
    for index in (1, 2):
        panel = page.stack.widget(index); panel.setObjectName('chatCard')
    for button in (page.yt_save, page.ig_save):
        button.setObjectName('pillSmallPrimary'); button.setFixedHeight(34)
    page.size_button.setObjectName('selectButton'); page.size_button.setFixedHeight(34)
    for button in (page.yt_copy, page.ig_copy):
        button.setObjectName('pillSmall'); button.setFixedHeight(34)

    shell.sent.connect(lambda text: send(page, text))
    return shell


def send(page, text):
    from . import images
    if not images.detect(text):
        message = tr('Cole um link de vídeo do YouTube ou de um post do Instagram.')
        if page.chat.state == 'hero': page.chat.warn(message)
        else: failed(page, message, link=text)
        return
    if page.busy(): return
    page.url.setText(text); page.analyze()


def started(page, url):
    from . import images
    kind = images.detect(url)
    page.chat.begin({'youtube': 'YouTube', 'instagram': 'Instagram'}.get(kind, ''), url, page.chat.blocks)


def answered(page, analysis):
    shell = page.chat; shell.answered(); shell.error.vanish()
    if analysis['source'] == 'youtube':
        shell.intro_label.setText(tr('Achei a thumbnail. Escolha o tamanho e baixe.'))
    else:
        count = len(analysis.get('images') or [])
        shell.intro_label.setText(tr('Achei 1 item neste post.') if count == 1 else tr('Achei {n} itens neste post. Marque quais salvar.').format(n=count))
    shell.intro.appear(0); shell.result.appear(90)
    page.layout_content()


def failed(page, text, link=None):
    shell = page.chat
    if link is not None and shell.state == 'hero':
        shell.warn(text); return
    if link is not None: shell.begin('', link, shell.blocks)
    shell.answered(); shell.intro.vanish(); shell.result.vanish()
    shell.error_label.setText(tr('Não consegui analisar este link.') + '\n' + text); shell.error.appear(0)


def new_conversation(page):
    page.analysis = None; page.url.blockSignals(True); page.url.clear(); page.url.blockSignals(False)
    page.stack.setCurrentIndex(0); page.set_status('')
    page.chat.reset(page.chat.blocks)
