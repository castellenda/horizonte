"""v1.0.6: Imagens as a conversation (canvas "Janela única", aba Imagens).

The page keeps its own engine (analysis in the background, the YouTube sizes, the Instagram grid,
save/copy, the Companion entry); this only changes where things are: the link box starts in the
centre with "Qual imagem você quer hoje?", the link becomes a message, and the result of the
analysis (the thumbnail with its size, or the photos of the post) is Horizonte's reply."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .chat_shell import ChatShell
from .chat_widgets import Block
from . import motion as M   # c037: the motion rule
from .i18n import tr


def attach(page):
    shell = ChatShell(page, tr('Qual imagem você quer hoje?'), tr('Cole o link de um vídeo do YouTube ou de um post do Instagram'),
                      tr('Thumbnails do YouTube e fotos ou vídeos de posts do Instagram.'))
    page.chat = shell
    page.header.hide(); page.scroll.hide()
    page.layout().addWidget(shell)

    page.stack.setParent(None); page.stack_gap.hide()
    holder = QWidget(); box = QVBoxLayout(holder); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(10); box.addWidget(page.stack)
    tools = QHBoxLayout(); tools.setSpacing(10)
    folder = QPushButton(tr('Salva em Imagens › Horizonte Downloader')); folder.setObjectName('linkMuted'); folder.setCursor(Qt.CursorShape.PointingHandCursor)
    folder.clicked.connect(lambda: page.open_folder(None)); shell.folder_link = folder; tools.addWidget(folder); tools.addStretch(1)
    page.options_button.setObjectName('linkMuted'); page.options_button.setText(tr('Opções')); page.options_button.setFixedHeight(28)
    page.options_button.setMinimumWidth(0); page.options_button.setMaximumWidth(16777215); tools.addWidget(page.options_button)
    box.addLayout(tools)
    shell.result = Block(holder); shell.shelf_box.addWidget(shell.result)
    page.stack.show()
    shell.snapshot = lambda: snapshot(page)
    shell.blocks = ()

    # the look of the conversation
    for index in (1, 2):
        panel = page.stack.widget(index); panel.setObjectName('chatCard')
    for button in (page.yt_save, page.ig_save):
        button.setObjectName('pillSmallPrimary'); button.setFixedHeight(34)
    page.size_button.setObjectName('selectButton'); page.size_button.setFixedHeight(34)
    page.yt_copy.setObjectName('pillSmall'); page.yt_copy.setFixedHeight(34)
    # Instagram: only the photos and, under them, "Baixar N imagens" (Todos/Nenhum/Copiar are not used here;
    # c028: the photos come unmarked - a click marks one; "Selecionar tudo" / "Desmarcar tudo" beside the button)
    page.ig_copy.hide()
    if getattr(page, 'ig_note', None) is not None: page.ig_note.hide()   # c029: no permission text under the photos
    for button in page.pick_buttons.values(): button.hide()
    panel = page.stack.widget(2); box = panel.layout()
    page.ig_save.setFixedHeight(42); page.ig_save.setObjectName('pillPrimary')
    row = QHBoxLayout(); row.setContentsMargins(0, 4, 0, 0); row.setSpacing(8); row.addWidget(page.ig_save)
    for key, text in (('all', tr('Selecionar tudo')), ('none', tr('Desmarcar tudo'))):
        button = page.pick_buttons[key]; button.setText(text); button.setObjectName('pillSmall'); button.setFixedHeight(34)
        button.setMinimumWidth(0); button.setMaximumWidth(16777215); button.setProperty('compact', False); button.setCursor(Qt.CursorShape.PointingHandCursor)
        row.addWidget(button)
    row.addStretch(1)
    box.insertLayout(box.indexOf(page.grid_host) + 1, row)
    for widget in (page.yt_save, page.ig_save, page.size_button, page.yt_copy, page.options_button):
        widget.setProperty('compact', False)   # the r3 compact look would square the pills
    for widget in (page.yt_save, page.ig_save, page.size_button, page.yt_copy, page.options_button, page.stack.widget(1), page.stack.widget(2),
                   page.pick_buttons['all'], page.pick_buttons['none']):
        widget.style().unpolish(widget); widget.style().polish(widget)

    shell.sent.connect(lambda text: send(page, text))
    from .tutorials import attach_peek, mark_used   # c052
    attach_peek(shell, page.window, 'im', 'images'); shell.sent.connect(lambda text: mark_used(page.window, 'images'))
    return shell


def send(page, text):
    from . import images
    if not images.detect(text):
        message = tr('Cole um link de vídeo do YouTube ou de um post do Instagram.')
        if page.chat.state == 'hero': page.chat.warn(message)
        else: failed(page, message, link=text)
        return
    if page.busy(): return
    page.chat.freeze(page.chat.turn)   # the earlier link keeps a picture of its result before the page changes
    page.url.setText(text); page.analyze()


def started(page, url):
    from . import images
    kind = images.detect(url)
    page.chat.begin({'youtube': 'YouTube', 'instagram': 'Instagram'}.get(kind, ''), url)


def answered(page, analysis):
    shell = page.chat
    if shell.turn is None: started(page, page.url.text().strip() or analysis.get('url', ''))   # result without a message (e.g. tests, Companion)
    shell.answered(); shell.error.vanish()
    if analysis['source'] == 'youtube':
        shell.intro_label.setText(tr('Achei a thumbnail. Escolha o tamanho e baixe.'))
    else:
        count = len(analysis.get('images') or [])
        shell.intro_label.setText(tr('Achei 1 item neste post.') if count == 1 else tr('Achei {n} itens neste post. Marque quais salvar.').format(n=count))
    shell.show_result()
    page.layout_content()


def failed(page, text, link=None):
    shell = page.chat
    if link is not None and shell.state == 'hero':
        shell.warn(text); return
    if link is not None: shell.begin('', link)
    shell.answered(); shell.intro.vanish()
    if shell.result is not None: shell.result.vanish()
    shell.error_label.setText(tr('Não consegui analisar este link.') + '\n' + text); shell.error.appear(0); shell.to_bottom()


def snapshot(page):
    """What an earlier link showed (the thumbnail, or the photos of the post), as a still picture that stays in
    the conversation when a new link takes the live result."""
    from PySide6.QtWidgets import QLabel
    source = page.preview if page.stack.currentIndex() == 1 else page.grid_host if page.stack.currentIndex() == 2 else None
    if source is None or not source.isVisible(): return None
    picture = source.grab()
    if picture.isNull(): return None
    label = QLabel(); label.setPixmap(picture); label.setObjectName('turnPicture')
    label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop); label.setFixedSize(picture.deviceIndependentSize().toSize())
    return label


# ---------------------------------------------------------------------- c029: "N imagens salvas em Imagens"
def saved_reply(page):
    """The answer under the photos: one message per conversation turn, rewritten at every save (canvas
    "Imagens-conversa" / "Digitando"). Its own mark + balloon, like a new message from Horizon."""
    shell = page.chat; turn = getattr(shell, 'turn', None) if shell is not None else None
    if turn is None: return None
    if getattr(turn, 'saved_block', None) is None:
        from PySide6.QtWidgets import QHBoxLayout, QWidget
        from .chat_widgets import Block, BotAvatar, ReplyText
        row = QWidget(); line = QHBoxLayout(row); line.setContentsMargins(0, 0, 0, 0); line.setSpacing(10)
        mark = BotAvatar(); line.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)
        label = ReplyText(); line.addWidget(label, 1)
        turn.saved_block = Block(row); turn.saved_label = label; turn.saved_photos = 0; turn.saved_videos = 0
        turn.layout().addWidget(turn.saved_block)
    return turn


def saving(page):
    turn = saved_reply(page)
    if turn is None: return
    turn.saved_label.start_typing()
    if not turn.saved_block.shown: turn.saved_block.appear(M.MICRO)
    page.chat.to_bottom()


def saved(page, photos, videos, failed, folder, videos_folder):
    from pathlib import Path
    turn = saved_reply(page)
    if turn is None: return
    turn.saved_photos += photos; turn.saved_videos += videos
    p, v = turn.saved_photos, turn.saved_videos
    after = '.'
    if p:
        pre = (tr('1 imagem salva em') if p == 1 else tr('{n} imagens salvas em').format(n=p)) + ' '
        link = Path(folder).name if folder else tr('Imagens'); target = folder
        if v: after = '. ' + (tr('1 vídeo na pasta de downloads.') if v == 1 else tr('{n} vídeos na pasta de downloads.').format(n=v))
    else:
        pre = (tr('1 vídeo salvo em') if v == 1 else tr('{n} vídeos salvos em').format(n=v)) + ' '
        link = Path(videos_folder).name if videos_folder else tr('Downloads'); target = videos_folder
    if failed: after += ' ' + tr('{n} não puderam ser salvas.').format(n=failed)
    turn.saved_label.say(pre, link, after, on_link=lambda: page.open_folder(target))
    if not turn.saved_block.shown: turn.saved_block.appear(0)
    page.chat.to_bottom()


def save_failed(page, text):
    turn = saved_reply(page)
    if turn is None: page.set_status(text, True); return
    turn.saved_label.say(text)
    if not turn.saved_block.shown: turn.saved_block.appear(0)


def new_conversation(page):
    page.analysis = None; page.url.blockSignals(True); page.url.clear(); page.url.blockSignals(False)
    page.stack.setCurrentIndex(0); page.set_status('')
    page.chat.reset()
