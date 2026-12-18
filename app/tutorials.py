"""c052 (canvas "Tutoriais", "Tutoriais — como entram sem incomodar", "Transcrição pronta — tour pela caixa" and
"Primeira vez — protótipo completo", approved 05/12).

How a new person learns the app without being stopped:
  - nothing opens when the app opens;
  - an empty tool shows a small looping scene ("Ver como funciona · 4 passos") until the tool is used once (Peek);
  - three invitations, once each, at the moment they matter (Invite): the first time Figurinha is chosen, the first
    transcription's box (the box tour), and the "?" beside the balloon of the first sticker (WhatsApp);
  - afterwards every tutorial is reached only from the "?" at the top (HelpMenu).

A tutorial is a card over the window, one scene at a time (TutorialOverlay): a drawn animation that loops, one short
sentence, the counter, the dots, "Caguei" (closes), "‹ Voltar" and "Próximo ›" (which nudges once the scene has
played). Scenes are drawn here (no video, no copy of another app's screens) on a 420 × 300 canvas.

The box tour (BoxTour) is not a picture: it lights the transcription box's real cards wherever they are, one group
at a time, so a rearranged box or a new card works without rewriting it; a card added by an update gets a single
"Novo" stop the next time the box opens.

Everything seen or used is kept in the settings store (keys under 'tips_')."""
import math
import time

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, Qt, QTimer, Signal, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QMenu, QPushButton, QVBoxLayout, QWidget

from . import motion as M
from .i18n import tr
from .theme import T

GREEN, BLUE, INK = '#3DDC97', '#62C5E8', '#05261A'
SCENE_S = 4.0   # every scene loops in 4 s
NUDGE_AFTER_MS = 3800

TITLES = {'bx': 'Como baixar', 'fg': 'Como fazer uma figurinha', 'wa': 'Sua figurinha no WhatsApp',
          'tr': 'Como transcrever', 'im': 'Como salvar imagens'}
CAPTIONS = {
    'wa': ('Mande o arquivo para o celular (AirDrop, e-mail…)', 'No WhatsApp, abra uma conversa, toque em + e escolha o vídeo',
           'Toque em “Criar figurinha” — pronto'),
    'tr': ('Cole o link (ou solte um arquivo)', 'Escolha as opções', 'Transcreva — pode trocar de tela', 'Arraste os cards para montar do seu jeito'),
    'bx': ('Cole o link', 'Escolha como baixar', 'Baixe agora ou jogue na fila', 'Pronto: abra ou veja na pasta'),
    'fg': ('Em “Baixar como”, escolha Figurinha', 'Arraste a fita: até 5 segundos', 'Arraste o quadrado; puxe um canto para aproximar',
           'Crie: sai pronta para o WhatsApp'),
    'im': ('Cole o link do post', 'Marque as que quer', 'Baixe as marcadas', 'Salvas na pasta Imagens'),
}


# ---------------------------------------------------------------- what was seen / used
class Tips:
    """The person's progress, in the settings store. Missing store (tests): everything is new."""
    def __init__(self, store):
        self.store = store

    def get(self, key):
        try: return self.store is not None and self.store.get('tips_' + key, '0') == '1'
        except Exception: return False

    def put(self, key):
        try:
            if self.store is not None: self.store.set('tips_' + key, '1')
        except Exception: pass

    def enabled(self):
        try: return self.store is None or self.store.get('tips_enabled', '1') != '0'
        except Exception: return True

    def used(self, tool): return self.get('used_' + tool)
    def use(self, tool): self.put('used_' + tool)
    def seen(self, key): return self.get('seen_' + key)
    def see(self, key): self.put('seen_' + key)

    def known_modules(self):
        try: raw = self.store.get('tips_known_modules', '') if self.store is not None else ''
        except Exception: raw = ''
        return set(x for x in (raw or '').split(',') if x)

    def know_modules(self, idents):
        try:
            if self.store is not None: self.store.set('tips_known_modules', ','.join(sorted(set(idents) | self.known_modules())))
        except Exception: pass


def tips_for(window):
    t = getattr(window, '_tips', None)
    if t is None:
        t = Tips(getattr(window, 'store', None)); window._tips = t
    return t


def calm():
    from .completion_glow import reduce_motion
    return reduce_motion()


# ---------------------------------------------------------------- drawing helpers (420 × 300 canvas)
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def phase(t, a, b): return ease((t - a) / max(1e-6, b - a))


def rrect(p, r, radius, fill=None, line=None, width=1.0):
    path = QPainterPath(); path.addRoundedRect(QRectF(r), radius, radius)
    if fill is not None: p.fillPath(path, QColor(fill) if not isinstance(fill, (QColor, QLinearGradient, QRadialGradient)) else fill)
    if line is not None: p.setPen(QPen(QColor(line), width)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)


def text(p, r, s, size=11, color='#ECEDEF', bold=False, align=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter):
    f = QFont(p.font()); f.setPixelSize(size); f.setBold(bold); p.setFont(f); p.setPen(QColor(color)); p.drawText(QRectF(r), int(align), s)


def thumb(p, r, tint=('#3a3f46', '#1d2024')):
    g = QLinearGradient(r.topLeft(), r.bottomRight()); g.setColorAt(0, QColor(tint[0])); g.setColorAt(1, QColor(tint[1]))
    rrect(p, r, 6, g)


def field(p, r, s, shown):
    rrect(p, r, 11, '#18191C', 'rgba(255,255,255,0.12)' if False else '#2c2e33')
    n = int(len(s) * shown); text(p, QRectF(r).adjusted(12, 0, -12, 0), s[:n], 12)
    f = QFont(p.font()); f.setPixelSize(12); p.setFont(f)
    cx = r.left() + 12 + p.fontMetrics().horizontalAdvance(s[:n]) + 2
    if int(time.monotonic() * 2.5) % 2 == 0: p.fillRect(QRectF(cx, r.center().y() - 8, 1.6, 16), QColor(GREEN))


def press(t, at):   # a button pressed around `at` seconds
    d = abs(t - at); return 1 - .12 * max(0.0, 1 - d / .18)


def button(p, r, s, green=True, scale=1.0, size=12):
    c = r.center(); w, h = r.width() * scale, r.height() * scale
    rr = QRectF(c.x() - w / 2, c.y() - h / 2, w, h)
    rrect(p, rr, 9, GREEN if green else '#26282D'); text(p, rr, s, size, INK if green else '#ECEDEF', True, Qt.AlignmentFlag.AlignCenter)


def vcard(p, r, title, sub):
    rrect(p, r, 10, '#18191C'); thumb(p, QRectF(r.left() + 8, r.top() + 8, 64, r.height() - 16))
    text(p, QRectF(r.left() + 82, r.top() + 8, r.width() - 90, 18), title, 11.5, '#ECEDEF', True)
    text(p, QRectF(r.left() + 82, r.top() + 26, r.width() - 90, 16), sub, 10.5, '#A9AAB1')


def options(p, top, labels, values, lit=-1, litk=0.0):
    w = (388 - 16) / 3
    for i, (a, b) in enumerate(zip(labels, values)):
        r = QRectF(16 + i * (w + 8), top, w, 44); rrect(p, r, 9, '#18191C')
        if i == lit and litk > 0: rrect(p, r, 9, None, QColor(61, 220, 151, int(255 * litk)), 1.5)
        text(p, QRectF(r.left() + 10, r.top() + 6, r.width() - 14, 12), a.upper(), 8.5, '#8E9098', True)
        text(p, QRectF(r.left() + 10, r.top() + 20, r.width() - 14, 18), b, 11.5, '#ECEDEF', True)


def hand(p, x, y, alpha=1.0):
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, int(64 * alpha))); p.drawEllipse(QPointF(x, y), 11, 11)
    p.setBrush(QColor(255, 255, 255, int(255 * alpha))); p.drawEllipse(QPointF(x, y), 6, 6)


def bar(p, r, k):
    rrect(p, r, r.height() / 2, '#2a2c31')
    if k > 0:
        g = QLinearGradient(r.topLeft(), r.topRight()); g.setColorAt(0, QColor(GREEN)); g.setColorAt(1, QColor(BLUE))
        rrect(p, QRectF(r.left(), r.top(), r.width() * k, r.height()), r.height() / 2, g)


# ---------------------------------------------------------------- the scenes
def s_paste(p, t, ask, link):
    text(p, QRectF(0, 64, 420, 24), ask, 15, '#ECEDEF', True, Qt.AlignmentFlag.AlignCenter)
    field(p, QRectF(16, 104, 388, 40), link, phase(t, .4, 2.2))
    s = press(t, 2.7); c = QPointF(386, 124); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(GREEN)); p.drawEllipse(c, 13 * s, 13 * s)
    text(p, QRectF(c.x() - 13, c.y() - 13, 26, 26), '↑', 13, INK, True, Qt.AlignmentFlag.AlignCenter)


def s_options(p, t, title, sub, labels, values, cta):
    vcard(p, QRectF(16, 24, 388, 58), title, sub)
    options(p, 96, labels, values, 1, phase(t, 1.0, 1.4))
    button(p, QRectF(16, 156, 130, 34), cta, True, press(t, 2.6))


def s_queue(p, t):
    vcard(p, QRectF(16, 24, 388, 58), 'REFLEXAO SOBRE O EVENTO', 'YouTube · 10 min · até 4K')
    button(p, QRectF(16, 96, 110, 34), '⤓ Baixar'); button(p, QRectF(134, 96, 130, 34), 'Adicionar à fila', False, press(t, 1.0))
    landed = t > 2.9; k = phase(t, 2.85, 3.3) if landed else 0
    pill = QRectF(316, 8, 92, 24); rrect(p, pill, 12, QColor(61, 220, 151, 46))
    if k: rrect(p, pill.adjusted(-6 * k, -6 * k, 6 * k, 6 * k), 15, None, QColor(61, 220, 151, int(120 * (1 - k))), 2)
    text(p, pill, 'Fila · ' + ('1' if landed else '0'), 11, GREEN, True, Qt.AlignmentFlag.AlignCenter)
    f = phase(t, 1.2, 2.9)
    if 1.2 < t < 2.95:
        x = 200 + (362 - 200) * (1 - (1 - f) ** 2); y = 113 + (20 - 113) * f ** 1.6 - 50 * math.sin(math.pi * f) * (1 - f)
        s = 1 - .5 * f; w, h = 90 * s, 22 * s
        rrect(p, QRectF(x - w / 2, y - h / 2, w, h), h / 2, GREEN); text(p, QRectF(x - w / 2, y - h / 2, w, h), '⤓ Vídeo · 4K', 10 * s + 1, INK, True, Qt.AlignmentFlag.AlignCenter)


def s_done(p, t):
    vcard(p, QRectF(16, 24, 388, 58), 'REFLEXAO SOBRE O EVENTO', 'YouTube · 10 min · até 4K')
    bar(p, QRectF(16, 98, 388, 6), phase(t, .2, 2.0))
    k = phase(t, 2.0, 2.4)
    if k:
        p.setOpacity(k); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(GREEN)); p.drawEllipse(QPointF(26, 128), 9, 9)
        text(p, QRectF(19, 119, 14, 18), '✓', 10, INK, True, Qt.AlignmentFlag.AlignCenter)
        text(p, QRectF(42, 118, 300, 20), 'Concluído · MP4 · 4K', 12, GREEN, True)
        button(p, QRectF(16, 152, 150, 34), '▶ Abrir no player'); button(p, QRectF(174, 152, 140, 34), 'Mostrar na pasta', False)
        p.setOpacity(1)


def s_box(p, t, appear=True):
    vcard(p, QRectF(16, 16, 388, 50), 'Transcrevendo…', 'Áudio · Texto · Palavras')
    bar(p, QRectF(16, 76, 388, 5), phase(t, .1, 2.0))
    k = phase(t, 2.1, 2.7)
    if k: p.setOpacity(k); box_picture(p, QRectF(16, 92 + 20 * (1 - k), 388, 190 - 20 * (1 - k))); p.setOpacity(1)


def box_picture(p, r, moving=None):
    rrect(p, r, 10, '#16171A', '#2a2c31')
    lx = r.left() + 8; cw = r.width() * .33; rx = lx + cw + 8; rw = r.right() - 8 - rx; top = r.top() + 20
    rrect(p, QRectF(lx, top, cw, 36), 7, '#202226'); rrect(p, QRectF(lx, top + 42, cw, 50), 7, '#202226')
    rrect(p, QRectF(rx, top, rw, r.bottom() - 8 - top), 7, '#202226')
    for i in range(5):
        y = top + 12 + i * 16; w = rw - 20 if i % 2 == 0 else (rw - 20) * .7
        if y < r.bottom() - 16: rrect(p, QRectF(rx + 10, y, w, 6), 3, '#33363b')
    if moving is not None:
        x, y, a = moving; rrect(p, QRectF(x, y, cw, 50), 7, '#202226', GREEN, 1.5)


def s_drag(p, t):
    r = QRectF(16, 16, 388, 268)
    rrect(p, r, 10, '#16171A', '#2a2c31')
    lx = r.left() + 8; cw = r.width() * .33; rx = lx + cw + 8; rw = r.right() - 8 - rx; top = r.top() + 20
    rrect(p, QRectF(lx, top, cw, 40), 7, '#202226')
    slot = QRectF(lx, top + 48, cw, 56); k = phase(t, .6, 1.0) * (1 - phase(t, 2.6, 3.0))
    if k: rrect(p, slot, 7, None, QColor(61, 220, 151, int(180 * k)), 1.5)
    rrect(p, QRectF(rx, top, rw, r.bottom() - 8 - top), 7, '#202226')
    for i in range(8):
        y = top + 12 + i * 22; w = rw - 20 if i % 2 == 0 else (rw - 20) * .7; rrect(p, QRectF(rx + 10, y, w, 6), 3, '#33363b')
    f = phase(t, .5, 2.5); sx, sy = rx + rw * .45, top + 30; ex, ey = slot.left(), slot.top()
    x = sx + (ex - sx) * f; y = sy + (ey - sy) * f
    rrect(p, QRectF(x, y, cw, 56), 7, '#202226', GREEN, 1.5); text(p, QRectF(x + 8, y + 6, cw, 14), '⋮⋮ TRECHO', 8.5, '#8E9098', True)
    if t < 3.0: hand(p, x + 18, y + 14, 1 - phase(t, 2.6, 3.0))


def s_kind(p, t):
    vcard(p, QRectF(16, 24, 388, 58), 'REFLEXAO SOBRE O EVENTO', 'YouTube · 10 min · até 4K')
    options(p, 96, ('Baixar como', 'Encaixe', 'Som'), ('Figurinha' if t > 1.8 else 'Vídeo', 'Recortar', 'Com som'), 0, phase(t, 1.2, 1.6))
    if t < 2.0: hand(p, 80, 124, 1 - phase(t, 1.7, 2.0))


def s_film(p, t):
    r = QRectF(16, 80, 388, 66); off = 90 * phase(t, .4, 2.4)
    p.save(); path = QPainterPath(); path.addRoundedRect(r, 8, 8); p.setClipPath(path)
    x = r.left() - off
    while x < r.right():
        thumb(p, QRectF(x, r.top(), 34, r.height())); x += 36
    p.restore()
    win = QRectF(140, 82, 150, 62); p.save()
    shade = QPainterPath(); shade.addRoundedRect(r, 8, 8); hole = QPainterPath(); hole.addRoundedRect(win, 6, 6)
    p.fillPath(shade.subtracted(hole), QColor(0, 0, 0, 110)); p.restore()
    rrect(p, win, 6, None, GREEN, 2)
    for side in (win.left(), win.right()):
        rrect(p, QRectF(side - 4, win.center().y() - 13, 8, 26), 4, '#ffffff', GREEN, 1.5)
    nx = 160 + 100 * phase(t, .6, 2.8); p.fillRect(QRectF(nx, 74, 2, 78), QColor('#ffffff'))
    rrect(p, QRectF(nx - 26, 52, 54, 18), 6, '#ffffff'); text(p, QRectF(nx - 26, 52, 54, 18), '0:03:%02d' % int(17 + 8 * phase(t, .6, 2.8)), 9.5, '#0E0F11', True, Qt.AlignmentFlag.AlignCenter)
    text(p, QRectF(0, 170, 420, 18), 'até 5 s · as pílulas mudam o tamanho', 11, '#A9AAB1', False, Qt.AlignmentFlag.AlignCenter)


def s_square(p, t):
    pic = QRectF(16, 20, 388, 210); thumb(p, pic)
    a = phase(t, .3, 1.4); b = phase(t, 1.8, 3.0)
    side = 120 - 30 * b; x = 120 + 50 * a + 15 * b; y = 45 + 8 * b
    sq = QRectF(x, y, side, side)
    shade = QPainterPath(); shade.addRect(pic); hole = QPainterPath(); hole.addRect(sq)
    p.fillPath(shade.subtracted(hole), QColor(0, 0, 0, 90)); rrect(p, sq, 2, None, GREEN, 2)
    if t < 1.5: hand(p, sq.center().x(), sq.center().y(), 1 - phase(t, 1.3, 1.5))
    elif t < 3.3: hand(p, sq.right(), sq.bottom(), 1 - phase(t, 3.0, 3.3))
    text(p, QRectF(0, 244, 420, 18), 'arraste o quadrado · puxe um canto para aproximar', 11, '#A9AAB1', False, Qt.AlignmentFlag.AlignCenter)


def s_create(p, t):
    vcard(p, QRectF(16, 24, 388, 58), 'Figurinha criada · 512 × 512', 'MP4 · 5 s · com som')
    pressed = t > 1.1
    rr = QRectF(16, 98, 150, 34); s = press(t, 1.0)
    c = rr.center(); w, h = rr.width() * s, rr.height() * s
    rrect(p, QRectF(c.x() - w / 2, c.y() - h / 2, w, h), 9, GREEN if pressed else '#26282D')
    text(p, rr, '✦ Criar figurinha', 12, INK if pressed else '#ECEDEF', True, Qt.AlignmentFlag.AlignCenter)
    k = phase(t, 1.6, 2.1)
    if k:
        sc = .6 + .46 * k if k < 1 else 1; r = QRectF(300, 150, 80 * sc, 80 * sc); p.setOpacity(k)
        rrect(p, r.adjusted(-3, -3, 3, 3), 14, '#ffffff'); thumb(p, r); p.setOpacity(1)
    text(p, QRectF(16, 248, 388, 18), 'depois: o “?” ao lado da fala mostra como usar no WhatsApp', 10.5, '#A9AAB1')


def s_grid(p, t, marks=True, cta=False):
    tints = (('#3a3f46', '#1d2024'), ('#40384a', '#1d1a24'), ('#3a3f46', '#1d2024'), ('#384a40', '#1a241d'), ('#3a3f46', '#1d2024'), ('#40384a', '#1d1a24'))
    chosen = (0, 1, 3)
    for i in range(6):
        r = QRectF(16 + (i % 3) * 132, 16 + (i // 3) * 92, 124, 84); thumb(p, r, tints[i])
        c = QPointF(r.right() - 14, r.top() + 14)
        k = (1.0 if not marks else phase(t, .3 + chosen.index(i) * .6, .5 + chosen.index(i) * .6)) if i in chosen else 0.0
        if k < 1:   # c052b (user, 05/12): every picture shows its empty circle first, so the marking is what changes
            p.setPen(QPen(QColor(255, 255, 255, 150), 1.5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(c, 9, 9)
        if k:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(GREEN)); p.drawEllipse(c, 9 * k, 9 * k)
            text(p, QRectF(c.x() - 9, c.y() - 9, 18, 18), '✓', 10 * max(k, .01), INK, True, Qt.AlignmentFlag.AlignCenter)
    if cta: button(p, QRectF(16, 210, 150, 34), '⤓ Baixar 3 itens', True, press(t, 1.4))


def s_folder(p, t):
    f = QRectF(110, 60, 200, 150); rrect(p, QRectF(124, 48, 70, 20), 6, '#18191C'); rrect(p, f, 12, '#18191C', '#2c2e33')
    for i in range(3):
        k = phase(t, .3 + i * .3, .9 + i * .3)
        if k: p.setOpacity(k); thumb(p, QRectF(126 + i * 56, 90 - 40 * (1 - k), 50, 62)); p.setOpacity(1)
    text(p, QRectF(0, 230, 420, 18), 'salvas na pasta Imagens · também no Histórico', 11, '#A9AAB1', False, Qt.AlignmentFlag.AlignCenter)


def phone(p, r):
    rrect(p, r, 26, '#0B0C0E', '#2A2C31', 2); rrect(p, QRectF(r.center().x() - 26, r.top() + 8, 52, 12), 6, '#1b1c20')


def s_wa_arrive(p, t):
    ph = QRectF(130, 6, 160, 288); phone(p, ph)
    c = QPointF(ph.center().x(), ph.top() + 120)
    for rr, a in ((48, 90), (60, 45)):
        p.setPen(QPen(QColor(98, 197, 232, a), 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(c, rr, rr)
    k = phase(t, .2, 1.8); x = c.x() - 110 * (1 - k); y = c.y() - 120 * (1 - k); s = .5 + .5 * k
    p.save(); p.setOpacity(min(1, k * 2)); g = QLinearGradient(x - 24, y - 24, x + 24, y + 24); g.setColorAt(0, QColor(GREEN)); g.setColorAt(1, QColor(BLUE))
    rrect(p, QRectF(x - 24 * s, y - 24 * s, 48 * s, 48 * s), 10 * s, g); text(p, QRectF(x - 24, y - 24, 48, 48), 'MP4', 10 * s, INK, True, Qt.AlignmentFlag.AlignCenter); p.restore()
    text(p, QRectF(ph.left(), ph.bottom() - 40, ph.width(), 18), 'chegou no celular', 10, '#A9AAB1', False, Qt.AlignmentFlag.AlignCenter)


def s_wa_chat(p, t):
    ph = QRectF(130, 6, 160, 288); phone(p, ph); inner = ph.adjusted(10, 28, -10, -12)
    rrect(p, QRectF(inner.left(), inner.top(), inner.width(), 24), 7, '#16171A'); text(p, QRectF(inner.left() + 8, inner.top(), 100, 24), 'Conversa', 10)
    rrect(p, QRectF(inner.left(), inner.top() + 34, 90, 22), 9, '#1E2024'); text(p, QRectF(inner.left() + 8, inner.top() + 34, 90, 22), 'olha isso 😂', 9.5)
    rrect(p, QRectF(inner.right() - 60, inner.top() + 62, 60, 22), 9, '#1f3a30'); text(p, QRectF(inner.right() - 54, inner.top() + 62, 60, 22), 'kkkk', 9.5)
    k = phase(t, 1.6, 2.1)
    if k:
        p.setOpacity(k); m = QRectF(inner.left() + 2, inner.bottom() - 112, 110, 74); rrect(p, m, 9, '#202226')
        for i, s in enumerate(('Câmera', 'Fotos e vídeos', 'Documento')):
            rr = QRectF(m.left() + 4, m.top() + 4 + i * 22, m.width() - 8, 20)
            if i == 1: rrect(p, rr, 6, QColor(61, 220, 151, 46))
            text(p, rr.adjusted(6, 0, 0, 0), s, 9, GREEN if i == 1 else '#ECEDEF')
        p.setOpacity(1)
    bar_r = QRectF(inner.left(), inner.bottom() - 28, inner.width(), 28); rrect(p, bar_r, 14, '#16171A')
    s = press(t, 1.3); c = QPointF(bar_r.left() + 16, bar_r.center().y()); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#26282D')); p.drawEllipse(c, 10 * s, 10 * s)
    text(p, QRectF(c.x() - 10, c.y() - 10, 20, 20), '+', 12, '#ECEDEF', True, Qt.AlignmentFlag.AlignCenter)


def s_wa_make(p, t):
    ph = QRectF(130, 6, 160, 288); phone(p, ph); inner = ph.adjusted(12, 30, -12, -14)
    thumb(p, QRectF(inner.left(), inner.top(), inner.width(), 120))
    pressed = t > 1.2; rr = QRectF(inner.left(), inner.top() + 132, inner.width(), 30)
    rrect(p, rr, 9, GREEN if pressed else '#26282D'); text(p, rr, 'Criar figurinha', 10.5, INK if pressed else '#ECEDEF', True, Qt.AlignmentFlag.AlignCenter)
    k = phase(t, 1.8, 2.3)
    if k: p.setOpacity(k); r = QRectF(inner.right() - 66, inner.top() + 176, 62, 62); rrect(p, r.adjusted(-3, -3, 3, 3), 12, '#ffffff'); thumb(p, r); p.setOpacity(1)


SCENES = {
    'tr': (lambda p, t: s_paste(p, t, 'O que você quer transcrever?', 'youtube.com/watch?v=REFLEXAO'),
           lambda p, t: s_options(p, t, 'REFLEXAO SOBRE O EVENTO', 'YouTube · 10 min', ('Idioma', 'Locutores', 'Parte'), ('Português', 'Detectar', 'Inteiro'), 'Transcrever'),
           s_box, s_drag),
    'bx': (lambda p, t: s_paste(p, t, 'Cole um link para baixar', 'youtube.com/watch?v=REFLEXAO'),
           lambda p, t: s_options(p, t, 'REFLEXAO SOBRE O EVENTO', 'YouTube · 10 min · até 4K', ('Baixar como', 'Qualidade', 'Parte'), ('Vídeo', '4K', 'Inteiro'), '⤓ Baixar'),
           s_queue, s_done),
    'fg': (s_kind, s_film, s_square, s_create),
    'im': (lambda p, t: s_paste(p, t, 'Cole o link de um post', 'instagram.com/p/C1abcDEF'),
           lambda p, t: s_grid(p, t), lambda p, t: s_grid(p, t, marks=False, cta=True), s_folder),
    'wa': (s_wa_arrive, s_wa_chat, s_wa_make),
}


class SceneView(QWidget):
    """One scene, looping every 4 s, scaled into its rectangle; with reduced motion it rests on its last frame."""
    def __init__(self, parent=None, key='tr', index=0, band=True):
        super().__init__(parent); self.key = key; self.index = index; self.band = band; self.t0 = time.monotonic()
        self.timer = QTimer(self); self.timer.setInterval(33); self.timer.timeout.connect(self.update)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def show_scene(self, key, index):
        self.key, self.index, self.t0 = key, index, time.monotonic(); self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if not calm(): self.timer.start()

    def hideEvent(self, event): self.timer.stop(); super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(self.rect())
        if self.band:   # the brand's two lights behind the scene (Cycle's reference)
            p.fillRect(r, QColor('#0F1012'))
            for corner, color in ((r.topLeft(), QColor(61, 220, 151, 40)), (r.bottomRight(), QColor(98, 197, 232, 40))):
                g = QRadialGradient(corner, max(r.width(), r.height()) * .7); g.setColorAt(0, color); g.setColorAt(1, QColor(0, 0, 0, 0)); p.fillRect(r, g)
        t = 3.95 if calm() else (time.monotonic() - self.t0) % SCENE_S
        scenes = SCENES.get(self.key, ())
        if not scenes: return
        draw = scenes[max(0, min(len(scenes) - 1, self.index))]
        s = min(r.width() / 420, r.height() / 300); p.translate(r.center().x() - 210 * s, r.center().y() - 150 * s); p.scale(s, s)
        draw(p, t)


# ---------------------------------------------------------------- the tutorial card
class ArrowButton(QAbstractButton):
    """c052b (user, 05/12): "‹ Voltar" / "Próximo ›" became two arrows, same colours (grey back, green forward);
    on the last scene the green one shows a check."""
    def __init__(self, direction, green, parent=None):
        super().__init__(parent); self.direction = direction; self.green = green; self.hover = False; self.done = False
        self.setFixedSize(44, 36); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(tr('Próximo') if direction > 0 else tr('Voltar'))

    def set_done(self, on):
        self.done = on; self.setAccessibleName(tr('Pronto') if on else (tr('Próximo') if self.direction > 0 else tr('Voltar'))); self.update()

    def enterEvent(self, event): self.hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.update(); super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(self.rect())
        if self.green: fill, ink = ('#56E6A8' if self.hover else GREEN), INK
        else: fill, ink = ('#303136' if self.hover else '#26282D'), '#ECEDEF'
        if not self.isEnabled(): p.setOpacity(.35)
        rrect(p, r, 10, fill)
        pen = QPen(QColor(ink), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin); p.setPen(pen)
        c = r.center()
        if self.done:
            path = QPainterPath(); path.moveTo(c.x() - 6, c.y()); path.lineTo(c.x() - 1.5, c.y() + 4.5); path.lineTo(c.x() + 6.5, c.y() - 4.5); p.drawPath(path); return
        d = self.direction
        p.drawLine(QPointF(c.x() - 6 * d, c.y()), QPointF(c.x() + 6 * d, c.y()))
        p.drawLine(QPointF(c.x() + 6 * d, c.y()), QPointF(c.x() + 1 * d, c.y() - 5)); p.drawLine(QPointF(c.x() + 6 * d, c.y()), QPointF(c.x() + 1 * d, c.y() + 5))


OPEN_MS, CLOSE_MS = 340, 220


class TutorialOverlay(QWidget):
    """The card over the window: one scene at a time; "Caguei" closes; Esc closes. c052b (user, 05/12): it grows out
    of what was clicked (the peek, the "?", the invitation) and goes back into it when closed."""
    closed = Signal(str)

    def __init__(self, host, key, on_close=None, origin=None):
        super().__init__(host); self.key = key; self.n = 0; self.total = len(SCENES[key]); self.on_close = on_close
        self.origin = origin; self.dim = 1.0; self.ghost = None; self.ghost_rect = QRectF(); self.ghost_alpha = 1.0; self.run = None; self.leaving = False
        self.setGeometry(host.rect()); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); host.installEventFilter(self)
        self.card = QWidget(self); self.card.setObjectName('tutorialCard')
        self.card.setStyleSheet('#tutorialCard{background:#17181B;border-radius:18px;border:1px solid rgba(255,255,255,0.08);}'
                                'QLabel{background:transparent;}')
        box = QVBoxLayout(self.card); box.setContentsMargins(24, 18, 24, 18); box.setSpacing(0)
        top = QHBoxLayout(); self.title = QLabel(tr(TITLES[key])); self.title.setStyleSheet('font-size:16px;font-weight:700;color:#ECEDEF;')
        self.count = QLabel(''); self.count.setStyleSheet('font-size:12px;color:#8E9098;')
        x = QPushButton('✕'); x.setFlat(True); x.setCursor(Qt.CursorShape.PointingHandCursor); x.setFixedSize(28, 28)
        x.setStyleSheet('QPushButton{border:none;color:#A9AAB1;font-size:14px;background:transparent;}QPushButton:hover{color:#ECEDEF;}'); x.clicked.connect(self.close_it)
        top.addWidget(self.title); top.addStretch(1); top.addWidget(self.count); top.addWidget(x); box.addLayout(top); box.addSpacing(14)
        self.scene = SceneView(self.card, key, 0); self.scene.setMinimumHeight(330 if key != 'wa' else 400); box.addWidget(self.scene)
        box.addSpacing(16)
        self.caption = QLabel(''); self.caption.setWordWrap(True); self.caption.setStyleSheet('font-size:17px;font-weight:650;color:#ECEDEF;')
        box.addWidget(self.caption); box.addSpacing(16)
        foot = QHBoxLayout(); foot.setSpacing(8)
        self.dots = Dots(self.total); foot.addWidget(self.dots); foot.addStretch(1)
        self.skip = QPushButton(tr('Caguei')); self.skip.setCursor(Qt.CursorShape.PointingHandCursor); self.skip.setFixedHeight(36)
        self.skip.setStyleSheet('QPushButton{border:none;background:transparent;color:#A9AAB1;font-size:13px;padding:0 10px;}QPushButton:hover{color:#ECEDEF;}')
        self.skip.clicked.connect(self.close_it)
        self.back = ArrowButton(-1, False); self.back.clicked.connect(self.prev)
        self.next_b = ArrowButton(1, True); self.next_b.clicked.connect(self.forward)
        for b in (self.skip, self.back, self.next_b): foot.addWidget(b)
        box.addLayout(foot)
        self.nudge_timer = QTimer(self); self.nudge_timer.setSingleShot(True); self.nudge_timer.timeout.connect(self.nudge)
        self.go(0); self.place(); self.show(); self.raise_(); self.setFocus()
        self.grow()

    # -- the way in and out
    def origin_rect(self):
        o = self.origin
        try:
            if o is not None and o.isVisible():
                return QRectF(QRect(o.mapTo(self.parentWidget(), o.rect().topLeft()), o.size()))
        except RuntimeError:
            pass
        c = QRectF(self.card.geometry()); return QRectF(c.center().x() - c.width() * .4, c.center().y() - c.height() * .4, c.width() * .8, c.height() * .8)

    def animate(self, ms, start, end, done, curve):
        from PySide6.QtCore import QEasingCurve
        self.ghost = self.card.grab(); self.card.hide()
        run = QVariantAnimation(self); run.setDuration(ms); run.setStartValue(0.0); run.setEndValue(1.0); run.setEasingCurve(QEasingCurve(curve))
        a0, a1, r0, r1 = start[0], end[0], start[1], end[1]
        def step(k):
            k = float(k); self.dim = a0 + (a1 - a0) * k
            self.ghost_rect = QRectF(r0.x() + (r1.x() - r0.x()) * k, r0.y() + (r1.y() - r0.y()) * k,
                                     r0.width() + (r1.width() - r0.width()) * k, r0.height() + (r1.height() - r0.height()) * k)
            self.ghost_alpha = min(1.0, .25 + 1.5 * self.dim); self.update()
        run.valueChanged.connect(step); run.finished.connect(done); step(0.0); run.start(); self.run = run

    def grow(self):
        if calm() or not self.isVisible(): return
        from PySide6.QtCore import QEasingCurve
        def done():
            self.ghost = None; self.card.show(); self.update()
        self.animate(OPEN_MS, (0.0, self.origin_rect()), (1.0, QRectF(self.card.geometry())), done, QEasingCurve.Type.OutCubic)

    def shrink(self, then):
        from PySide6.QtCore import QEasingCurve
        if self.run is not None: self.run.stop()
        self.animate(CLOSE_MS, (1.0, QRectF(self.card.geometry())), (0.0, self.origin_rect()), then, QEasingCurve.Type.InCubic)

    def place(self):
        host = self.parentWidget(); self.setGeometry(host.rect())
        w = min(720 if self.key != 'wa' else 640, host.width() - 60); h = min(self.card.sizeHint().height(), host.height() - 40)
        self.card.setGeometry(int((host.width() - w) / 2), int((host.height() - h) / 2), w, h)

    def eventFilter(self, obj, event):
        if obj is self.parentWidget() and event.type() == QEvent.Type.Resize: self.place()
        return False

    def paintEvent(self, event):
        p = QPainter(self); p.fillRect(self.rect(), QColor(6, 7, 8, int(160 * max(0.0, min(1.0, self.dim)))))
        if self.ghost is not None and not self.ghost_rect.isNull():
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.setOpacity(self.ghost_alpha)
            p.drawPixmap(self.ghost_rect, self.ghost, QRectF(self.ghost.rect()))

    def mousePressEvent(self, event):   # the window behind does not get the click; a click outside the card closes it
        event.accept()
        if self.ghost is None and not self.card.geometry().contains(event.position().toPoint()): self.close_it()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape: self.close_it(); return
        if event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Return, Qt.Key.Key_Enter): self.forward(); return
        if event.key() == Qt.Key.Key_Left: self.prev(); return
        super().keyPressEvent(event)

    def go(self, n):
        self.n = max(0, min(self.total - 1, n)); self.scene.show_scene(self.key, self.n)
        self.caption.setText(tr(CAPTIONS[self.key][self.n])); self.count.setText(f'{self.n + 1}/{self.total}')
        self.dots.set(self.n); self.back.setEnabled(self.n > 0)
        self.next_b.set_done(self.n == self.total - 1)
        self.nudge_timer.stop()
        if not calm(): self.nudge_timer.start(NUDGE_AFTER_MS)

    def forward(self):
        if self.n >= self.total - 1: self.close_it()
        else: self.go(self.n + 1)

    def prev(self): self.go(self.n - 1)

    def nudge(self):
        """The scene has played once: the forward arrow moves a little, twice, so it is clear one can go on."""
        b = self.next_b; base = b.pos(); run = QVariantAnimation(self); run.setDuration(M.EMPHASIS + M.SLOW); run.setStartValue(0.0); run.setEndValue(2.0)
        run.valueChanged.connect(lambda v: b.move(base.x() + int(4 * math.sin(math.pi * (float(v) % 1.0))), base.y()))
        run.finished.connect(lambda: b.move(base)); run.start(); self._nudge = run

    def close_it(self):
        if self.leaving: return
        self.leaving = True; self.nudge_timer.stop()
        if self.on_close: self.on_close(self.key)
        self.closed.emit(self.key)
        def gone():
            self.hide(); self.deleteLater()
        if calm() or not self.isVisible(): gone()
        else: self.shrink(gone)


class Dots(QWidget):
    def __init__(self, total):
        super().__init__(); self.total = total; self.n = 0; self.setFixedSize(total * 13 + 12, 12)
    def set(self, n): self.n = n; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); x = 0.0
        for i in range(self.total):
            w = 18 if i == self.n else 7; rrect(p, QRectF(x, 2.5, w, 7), 3.5, GREEN if i == self.n else '#3a3c42'); x += w + 6


def open_tutorial(window, key, origin=None):
    """The tutorial card over the whole window (from the "?", a peek or an invitation); it grows out of `origin`."""
    host = window.centralWidget() if hasattr(window, 'centralWidget') and window.centralWidget() is not None else window
    old = getattr(window, '_tutorial', None)
    try:
        if old is not None and not old.leaving: old.leaving = True; old.hide(); old.deleteLater()
    except RuntimeError: pass
    tips = tips_for(window)
    window._tutorial = TutorialOverlay(host, key, on_close=lambda k: tips.see('tut_' + k), origin=origin)
    return window._tutorial


# ---------------------------------------------------------------- level 2: the empty screen's small scene
class Peek(QAbstractButton):
    """Under an empty tool: the tutorial's first scene in miniature + "Ver como funciona · 4 passos · 30 s"."""
    W, H = 440, 120

    def __init__(self, parent, window, key):
        super().__init__(parent); self.window = window; self.key = key; self.hover = False
        self.setFixedSize(self.W, self.H); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(tr('Ver como funciona')); self.clicked.connect(lambda: open_tutorial(window, key, origin=self))
        self.mini = SceneView(self, key, 0); self.mini.setGeometry(10, 10, 180, 100)

    def enterEvent(self, event): self.hover = True; self.update(); super().enterEvent(event)
    def leaveEvent(self, event): self.hover = False; self.update(); super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); r = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        rrect(p, r, 16, QColor(255, 255, 255, 14 if self.hover else 7), QColor(255, 255, 255, 16))
        text(p, QRectF(208, 36, 190, 20), tr('Ver como funciona'), 13.5, T('text'), True)
        n = len(SCENES[self.key]); text(p, QRectF(208, 58, 190, 18), tr('{n} passos · 30 s').format(n=n), 12, T('text_ter'))
        c = QPointF(self.width() - 30, self.height() / 2); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#26282D')); p.drawEllipse(c, 15, 15)
        text(p, QRectF(c.x() - 15, c.y() - 15, 30, 30), '▶', 10, '#ECEDEF', False, Qt.AlignmentFlag.AlignCenter)


def make_peek(parent, window, key, tool):
    """A Peek for this tool, or None once the tool was used (or the tips are off)."""
    tips = tips_for(window)
    if tips.used(tool) or not tips.enabled(): return None
    return Peek(parent, window, key)


def mark_used(window, tool):
    """The tool did its job once: its small scene goes for good."""
    tips_for(window).use(tool)
    for peek in getattr(window, '_peeks', {}).get(tool, []):
        try: peek.hide(); peek.deleteLater()
        except RuntimeError: pass
    if getattr(window, '_peeks', None): window._peeks[tool] = []


def attach_peek(host, window, key, tool):
    """c052: the empty screen's small scene, kept on `host.peek` (host.place() puts it under the hint)."""
    peek = make_peek(host, window, key, tool); host.peek = peek
    if peek is not None: remember_peek(window, tool, peek)   # no `destroyed` hook: it fires while Qt shuts down
    return peek


def place_peek(host, top, opacity, fade):
    peek = host.__dict__.get('peek')
    if peek is None: return 0
    try:
        peek.move(int((host.width() - peek.width()) / 2), int(top)); fade(peek, opacity); peek.raise_()
        return peek.height() + 16 if opacity > 0.01 else 0
    except RuntimeError:
        host.peek = None; return 0


def remember_peek(window, tool, peek):
    if peek is None: return
    window.__dict__.setdefault('_peeks', {}).setdefault(tool, []).append(peek)


# ---------------------------------------------------------------- level 3: an invitation at the right moment
class Invite(QWidget):
    """A small card under what was just touched; goes by itself after 8 s (the mouse over it holds the time)."""
    LIFE_MS = 8000

    def __init__(self, host, anchor, title, body, go_text, on_go, on_dismiss=None, width=320, above=False, at=None):
        super().__init__(host); self.host = host; self.anchor = anchor; self.at = at; self.on_go = on_go; self.on_dismiss = on_dismiss; self.left = 1.0
        self.above = above; self.setFixedWidth(width); self.setObjectName('inviteCard')
        self.setStyleSheet('#inviteCard{background:#1B1C20;border:1px solid rgba(255,255,255,0.10);border-radius:14px;}QLabel{background:transparent;}')
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        box = QVBoxLayout(self); box.setContentsMargins(14, 12, 14, 12); box.setSpacing(4)
        t = QLabel(title); t.setStyleSheet('font-size:13.5px;font-weight:700;color:#ECEDEF;'); b = QLabel(body); b.setWordWrap(True)
        b.setStyleSheet('font-size:12px;color:#A9AAB1;'); box.addWidget(t); box.addWidget(b)
        row = QHBoxLayout(); row.setContentsMargins(0, 8, 0, 4); row.setSpacing(6)
        go = QPushButton(go_text); go.setCursor(Qt.CursorShape.PointingHandCursor); go.setFixedHeight(30)
        go.setStyleSheet('QPushButton{border:none;background:#3DDC97;color:#05261A;font-weight:700;font-size:12px;border-radius:8px;padding:0 12px;}')
        no = QPushButton(tr('Agora não')); no.setCursor(Qt.CursorShape.PointingHandCursor); no.setFixedHeight(30)
        no.setStyleSheet('QPushButton{border:none;background:transparent;color:#A9AAB1;font-size:12px;padding:0 8px;}QPushButton:hover{color:#ECEDEF;}')
        go.clicked.connect(self.go); no.clicked.connect(self.dismiss); row.addWidget(go); row.addWidget(no); row.addStretch(1); box.addLayout(row)
        self.tick = QTimer(self); self.tick.setInterval(50); self.tick.timeout.connect(self.step)
        self.rise = 0; self.place(); self.show(); self.raise_()
        if not calm(): self.tick.start(); self.appear()
        host.installEventFilter(self)

    def appear(self):
        """c053 (user, 05/12): it comes in softly - a fade and a short rise - instead of popping."""
        from PySide6.QtCore import QEasingCurve
        from .chat_widgets import fades, snapshot_fade
        run = QVariantAnimation(self); run.setDuration(M.MEDIUM); run.setStartValue(0.0); run.setEndValue(1.0); run.setEasingCurve(QEasingCurve(QEasingCurve.Type.OutCubic))
        effect = None
        if fades():
            from PySide6.QtWidgets import QGraphicsOpacityEffect
            effect = QGraphicsOpacityEffect(self); self.setGraphicsEffect(effect)
        def step(k):
            k = float(k); self.rise = int(10 * (1 - k)); self.place()
            if effect is not None: effect.setOpacity(k)
            else: snapshot_fade(self.host, self, max(0.02, k))
        def done():
            self.rise = 0; self.place()
            if effect is not None: self.setGraphicsEffect(None)
            else: snapshot_fade(self.host, self, 1.0)
        run.valueChanged.connect(step); run.finished.connect(done); step(0.0); run.start(); self._appear = run

    def place(self):
        if self.at is not None:   # c052b: a fixed spot inside the host (the box invitation fell out of the window)
            self.adjustSize(); x, y = self.at(self)
            self.move(int(max(12, min(self.host.width() - self.width() - 12, x))), int(max(8, min(self.host.height() - self.height() - 12, y))) + getattr(self, 'rise', 0)); return
        try:
            a = self.anchor.mapTo(self.host, self.anchor.rect().bottomLeft()) if not self.above else self.anchor.mapTo(self.host, self.anchor.rect().topLeft())
        except RuntimeError:
            return
        self.adjustSize(); y = a.y() + 10 if not self.above else a.y() - self.height() - 10
        x = max(12, min(self.host.width() - self.width() - 12, a.x())); self.move(x, max(8, y) + getattr(self, 'rise', 0))

    def eventFilter(self, obj, event):
        if obj is self.host and event.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest): QTimer.singleShot(0, self.place)
        return False

    def step(self):
        if self.underMouse(): return
        self.left -= 50 / self.LIFE_MS; self.update()
        if self.left <= 0: self.dismiss()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self); r = self.rect()
        g = QLinearGradient(0, 0, r.width(), 0); g.setColorAt(0, QColor(GREEN)); g.setColorAt(1, QColor(BLUE))
        p.fillRect(QRectF(14, r.height() - 3, (r.width() - 28) * max(0.0, self.left), 2), g)

    def go(self):
        self.tick.stop()
        if self.on_go: self.on_go()   # c053c: first, while it is still on screen (the tutorial grows out of it)
        self.hide(); self.deleteLater()

    def dismiss(self):
        self.tick.stop(); self.hide(); self.deleteLater()
        if self.on_dismiss: self.on_dismiss()


def invite_sticker(window, anchor):
    """The first time "Figurinha" is chosen."""
    tips = tips_for(window)
    if tips.seen('invite_fg') or tips.seen('tut_fg') or not tips.enabled(): return None
    tips.see('invite_fg')
    host = window.centralWidget() if hasattr(window, 'centralWidget') and window.centralWidget() is not None else window
    # c053 (user, 05/12): low in the window, above the message box (it sat high up, on the right)
    inv = Invite(host, anchor, tr('Primeira figurinha?'), tr('Veja em 4 passos como escolher e enquadrar.'), tr('Ver · 30 s'),
                 None, width=340, at=lambda i: ((host.width() - i.width()) / 2, host.height() - i.height() - 104))
    inv.on_go = lambda: open_tutorial(window, 'fg', origin=inv)   # c053c (user, 05/12): it grows out of the invitation itself
    return inv


# ---------------------------------------------------------------- the "?" at the top
GROUPS_HELP = (('bx', 'download'), ('fg', 'download'), ('wa', 'download'), ('tr', 'transcribe'), ('tour', 'transcribe'), ('im', 'images'))


def help_menu(window, button):
    """The tutorials, from the "?" at the top: the one for this screen first, then all of them."""
    menu = build_help_menu(window, button)
    menu.exec(button.mapToGlobal(button.rect().bottomLeft()))


def build_help_menu(window, button):
    menu = QMenu(button)
    page = getattr(window, '_last_section', 'download')
    here = {'download': 'bx', 'images': 'im', 'transcribe': 'tr'}.get(page)
    tp = getattr(window, 'transcription_page', None)
    if page == 'transcribe' and getattr(tp, 'chat_layer_open', False): here = 'tour'
    cd = getattr(window, 'chat_download', None)
    if page == 'download' and getattr(cd, 'sticker_mode', False): here = 'fg'
    label = lambda k: tr('Tour da caixa de transcrição') if k == 'tour' else tr(TITLES[k])
    if here:
        act = menu.addAction(label(here) + '  ·  ' + tr('esta tela')); act.triggered.connect(lambda: run_help(window, here)); menu.addSeparator()
    for key, _ in GROUPS_HELP:
        if key == here: continue
        act = menu.addAction(label(key)); act.triggered.connect(lambda checked=False, k=key: run_help(window, k))
    return menu


def run_help(window, key):
    if key == 'tour':
        tp = getattr(window, 'transcription_page', None)
        if tp is not None and getattr(tp, 'chat_layer_open', False): start_box_tour(tp)
        else:
            try: window.navigate('transcribe')
            except Exception: pass
            if tp is not None and getattr(tp, 'chat_layer_open', False): start_box_tour(tp)
        return
    open_tutorial(window, key, origin=getattr(getattr(window, 'topbar', None), 'help_button', None))


# ---------------------------------------------------------------- the transcription box tour
MODULES = {   # ident: (group, one line)
    'text': ('read', 'A transcrição. Clique numa fala para o vídeo ir até ela.'),
    'player': ('read', 'Toca o vídeo ou o áudio; o texto acompanha.'),
    'video': ('read', 'O vídeo do arquivo, junto com o texto.'),
    'search': ('search', 'Ache qualquer palavra; os resultados acendem no texto.'),
    'locutores': ('adjust', 'Dê nome e cor a quem fala.'),
    'fala': ('adjust', 'Corrija o texto de uma fala e aplique.'),
    'trecho': ('export', 'Baixe só um pedaço, a partir das falas.'),
}
STOPS = (('read', 'TEXTO E PLAYER', 'Leia e ouça junto', 'Clique numa fala para o vídeo ir até ela; o texto acompanha o player.'),
         ('search', 'BUSCA', 'Ache qualquer palavra', 'Os resultados acendem no texto; Enter pula para o próximo.'),
         ('adjust', 'LOCUTORES E FALA', 'Ajuste quem fala e o que foi dito', 'Dê nome e cor aos locutores; escolha uma fala para corrigir e aplicar.'),
         ('export', 'TRECHO', 'Baixe só um pedaço', 'Escolha falas ou arraste na onda; o trecho sai como vídeo ou áudio.'),
         ('all', 'MONTE DO SEU JEITO', 'Arraste e redimensione', 'Segure o ⋮⋮ de um card para levá-lo a outro lugar; puxe a borda de baixo para mudar a altura.'))


class BoxTour(QWidget):
    """Over the transcription box: one group of the real cards lit at a time, wherever they are."""
    def __init__(self, page, stops):
        shell = page.chat
        super().__init__(shell); self.page = page; self.stops = stops; self.n = 0; self.rect_now = QRectF(); self.anim = None
        self.setGeometry(shell.rect()); shell.installEventFilter(self)
        self.tip = QWidget(self); self.tip.setObjectName('tourTip'); self.tip.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.tip.setStyleSheet('#tourTip{background:#17181B;border:1px solid rgba(255,255,255,0.09);border-radius:14px;}QLabel{background:transparent;}')
        self.tip.setFixedWidth(330); box = QVBoxLayout(self.tip); box.setContentsMargins(16, 14, 16, 14); box.setSpacing(4)
        top = QHBoxLayout(); self.module = QLabel(''); self.module.setStyleSheet('font-size:11.5px;font-weight:600;color:#3DDC97;')
        self.count = QLabel(''); self.count.setStyleSheet('font-size:11.5px;color:#8E9098;'); top.addWidget(self.module); top.addStretch(1); top.addWidget(self.count)
        box.addLayout(top)
        self.title = QLabel(''); self.title.setStyleSheet('font-size:16px;font-weight:700;color:#ECEDEF;'); box.addWidget(self.title)
        self.body = QLabel(''); self.body.setWordWrap(True); self.body.setStyleSheet('font-size:12.5px;color:#A9AAB1;'); box.addWidget(self.body)
        foot = QHBoxLayout(); foot.setContentsMargins(0, 10, 0, 0); foot.setSpacing(6)
        skip = QPushButton(tr('Caguei')); back = ArrowButton(-1, False); self.next_b = ArrowButton(1, True); self.back = back
        skip.setStyleSheet('QPushButton{border:none;background:transparent;color:#A9AAB1;font-size:13px;padding:0 6px;}')
        skip.setFixedHeight(32); skip.setCursor(Qt.CursorShape.PointingHandCursor)
        for b in (back, self.next_b): b.setFixedSize(40, 32)
        skip.clicked.connect(self.finish); back.clicked.connect(lambda: self.go(self.n - 1)); self.next_b.clicked.connect(self.forward)
        foot.addWidget(skip); foot.addStretch(1); foot.addWidget(back); foot.addWidget(self.next_b); box.addLayout(foot)
        self.dim = 1.0; self.show(); self.raise_(); self.go(0); self.setFocus()
        if not calm():   # c053: the tour dims in (it popped)
            run = QVariantAnimation(self); run.setDuration(M.MEDIUM); run.setStartValue(0.0); run.setEndValue(1.0)
            run.valueChanged.connect(lambda k: (setattr(self, 'dim', float(k)), self.update())); self.dim = 0.0; run.start(); self._dim_in = run

    def eventFilter(self, obj, event):
        if obj is self.parentWidget() and event.type() == QEvent.Type.Resize:
            self.setGeometry(self.parentWidget().rect()); self.go(self.n, animate=False)
        return False

    def target(self, idents):
        shell = self.parentWidget(); r = QRectF()
        cards = getattr(self.page.toolbox, 'cards', {})
        for ident in idents:
            card = cards.get(ident)
            if card is None or card.isHidden() or not card.isVisible(): continue
            g = QRectF(QRect(card.mapTo(shell, card.rect().topLeft()), card.size())); r = g if r.isNull() else r.united(g)
        if r.isNull():   # nothing of this group on screen: the whole box
            layer = getattr(self.page, 'chat_layer', None)
            if layer is not None: r = QRectF(QRect(layer.mapTo(shell, layer.rect().topLeft()), layer.size()))
        return r.adjusted(-6, -6, 6, 6)

    def go(self, n, animate=True):
        self.n = max(0, min(len(self.stops) - 1, n)); stop = self.stops[self.n]
        self.module.setText(stop['module']); self.title.setText(stop['title']); self.body.setText(stop['text'])
        self.count.setText(f'{self.n + 1}/{len(self.stops)}' if len(self.stops) > 1 else tr('Novo'))
        self.next_b.set_done(self.n == len(self.stops) - 1); self.back.setEnabled(self.n > 0)
        end = self.target(stop['idents']); start = QRectF(self.rect_now) if not self.rect_now.isNull() else end
        if self.anim is not None: self.anim.stop()
        if not animate or calm(): self.rect_now = end; self.place_tip(); self.update(); return
        self.anim = QVariantAnimation(self); self.anim.setDuration(M.SLOW); self.anim.setStartValue(0.0); self.anim.setEndValue(1.0)
        def step(k):
            k = ease(float(k)); self.rect_now = QRectF(start.x() + (end.x() - start.x()) * k, start.y() + (end.y() - start.y()) * k,
                                                     start.width() + (end.width() - start.width()) * k, start.height() + (end.height() - start.height()) * k)
            self.place_tip(); self.update()
        self.anim.valueChanged.connect(step); self.anim.start()

    def place_tip(self):
        r = self.rect_now; w = self.tip.width(); self.tip.adjustSize(); h = self.tip.height(); W, H = self.width(), self.height()
        if r.width() > W * .7: x, y = W - w - 40, max(20, r.top() + 40)
        elif r.right() + 18 + w < W - 12: x, y = r.right() + 18, r.top() + 10
        else: x, y = r.left() - w - 18, r.top() + 10
        self.tip.move(int(max(12, x)), int(max(12, min(H - h - 12, y))))

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        whole = QPainterPath(); whole.addRect(QRectF(self.rect())); hole = QPainterPath(); hole.addRoundedRect(self.rect_now, 16, 16)
        p.fillPath(whole.subtracted(hole), QColor(6, 7, 8, int(158 * getattr(self, 'dim', 1.0))))
        p.setPen(QPen(QColor(61, 220, 151, int(255 * getattr(self, 'dim', 1.0))), 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(self.rect_now, 16, 16)

    def mousePressEvent(self, event): event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape: self.finish(); return
        if event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Return, Qt.Key.Key_Enter): self.forward(); return
        if event.key() == Qt.Key.Key_Left: self.go(self.n - 1); return
        super().keyPressEvent(event)

    def forward(self):
        if self.n >= len(self.stops) - 1: self.finish()
        else: self.go(self.n + 1)

    def finish(self):
        tips = tips_for(self.page.window); tips.see('tour'); tips.know_modules(self.page.toolbox.cards.keys())
        self.hide(); self.deleteLater(); self.page._box_tour = None


def tour_stops(page, only=None):
    cards = getattr(page.toolbox, 'cards', {})
    present = [i for i, c in cards.items() if not c.isHidden()]
    if only:   # an update brought these cards: one "Novo" stop
        return [{'module': tr('NOVO'), 'title': tr(dict(TITLES_BOX).get(i, i)), 'text': tr(MODULES.get(i, ('', 'Um card novo na caixa.'))[1]), 'idents': [i]} for i in only]
    stops = []
    for group, module, title, body in STOPS:
        idents = present if group == 'all' else [i for i in present if MODULES.get(i, ('other',))[0] == group]
        if group == 'export':   # cards added later without a group of their own go with "export"
            idents += [i for i in present if i not in MODULES and i not in ('detalhes',)]
        if not idents and group != 'all': continue
        stops.append({'module': tr(module), 'title': tr(title), 'text': tr(body), 'idents': idents})
    return stops


TITLES_BOX = (('text', 'Texto'), ('player', 'Player'), ('video', 'Vídeo'), ('search', 'Busca'), ('locutores', 'Locutores'),
              ('fala', 'Fala'), ('trecho', 'Trecho'))


def start_box_tour(page, only=None):
    old = getattr(page, '_box_tour', None)
    try:
        if old is not None: old.finish()
    except RuntimeError: pass
    page._box_tour = BoxTour(page, tour_stops(page, only))
    return page._box_tour


def first_box_setup(page):
    """c052b: the first box has the tools the tour shows, once; from then on the person's own setup is kept.
    c053: called before the box is laid out (done after it had opened, the cards jumped)."""
    try:
        tips = tips_for(page.window)
        if tips.seen('tour') or tips.get('box_setup') or not tips.enabled(): return
        tips.put('box_setup')
        if not page.toolbox.is_default(): page.toolbox.reset()
    except Exception:
        pass


def box_opened(page):
    """The transcription box just opened: the first time, the invitation to the tour; later, a "Novo" stop for a card
    an update brought (once)."""
    window = page.window; tips = tips_for(window)
    if not tips.enabled(): return
    first_box_setup(page)   # normally done already, before the box opened
    cards = getattr(page.toolbox, 'cards', {})
    present = [i for i, c in cards.items() if not c.isHidden()]
    if not tips.seen('tour'):
        if tips.seen('invite_tour'): return
        tips.see('invite_tour')
        layer = getattr(page, 'chat_layer', None) or page.chat
        page._tour_invite = Invite(page.chat, layer, tr('Primeira transcrição pronta!'), tr('Quer conhecer a caixa em 30 s? Cada parte faz uma coisa.'),
                                   tr('Fazer tour'), lambda: start_box_tour(page), on_dismiss=lambda: (tips.see('tour'), tips.know_modules(present)),
                                   width=380, at=lambda inv: (24, page.chat.height() - inv.height() - 24))
        return
    known = tips.known_modules()
    fresh = [i for i in present if known and i not in known and i in cards]
    if fresh:
        QTimer.singleShot(400, lambda: start_box_tour(page, only=fresh))
