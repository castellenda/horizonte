"""Horizonte r3 design tokens.

One source of truth for colors, type and sizes on macOS and Windows.
- Tokens: DARK / LIGHT dictionaries (same keys).
- T(role): current value of a token.
- C(legacy_hex): maps the 0.x/1.0 hard-coded navy palette to the current theme,
  so older widgets follow the new look without rewriting their logic.
- qss(text): applies C() to every #rrggbb inside a style sheet string.
- build_style(): the application style sheet for the current mode.
The mode is chosen once at launch (system appearance or the user's preference).
"""
import colorsys
import re
import sys

DARK = dict(  # v1.0.6: palette of the "Janela única" canvas (bg #111214, surf #18191C, raised #26282D)
    window='#111214', sidebar='#0B0C0E', surface='#18191C', raised='#26282D',
    control='#202125', control_hover='#2A2C31', control_pressed='#1C1D21', field='#111214',
    border='#2A2C31', border_strong='#3A3D44', separator='#232428',
    text='#ECEDEF', text_sec='#A9AAB1', text_ter='#8E9098', text_disabled='#5E5F66',
    accent='#3DDC97', accent_hover='#5FE6AB', accent_pressed='#2FC283', on_accent='#05261A',
    accent_text='#3DDC97', accent_soft='#1A3329', nav_active='#26282D',
    selection='#2C5545', warning='#F3B84C', danger='#FF6B6B', info='#5CC8FF',
    thumb='#26282D', scrollbar='#3A3D44', tooltip='#2A2C31')

LIGHT = dict(  # v1.0.6: canvas palette (bg #F5F5F6, surf #FFFFFF, raised #E9E9EC)
    window='#F5F5F6', sidebar='#ECECEE', surface='#FFFFFF', raised='#E9E9EC',
    control='#FFFFFF', control_hover='#F0F0F2', control_pressed='#E4E4E8', field='#FFFFFF',
    border='#E1E1E5', border_strong='#C9C9D0', separator='#E6E6EB',
    text='#16171A', text_sec='#55565E', text_ter='#686A72', text_disabled='#A8A8B0',
    accent='#0B7D55', accent_hover='#086B45', accent_pressed='#065A3A', on_accent='#FFFFFF',
    accent_text='#08744F', accent_soft='#DDF1E8', nav_active='#E9E9EC',
    selection='#BFE6D3', warning='#B26A00', danger='#C62828', info='#2B8FD6',
    thumb='#E9E9EC', scrollbar='#C2C2CA', tooltip='#FFFFFF')

# v1.0.4: hidden "pink" mode (hold the logo for 3 s). Light-based: everything that branches on
# dark/light treats it as light; only the tokens differ.
PINK = dict(
    window='#FFE6F1', sidebar='#FFD6E8', surface='#FFF3F9', raised='#FFE0EE',
    control='#FFF3F9', control_hover='#FFE0EE', control_pressed='#FFCFE4', field='#FFFFFF',
    border='#F6B9D5', border_strong='#EE9EC4', separator='#F8C9DE',
    text='#45102C', text_sec='#7A2F57', text_ter='#8E3D67', text_disabled='#C48AA8',
    accent='#D12F80', accent_hover='#B8256F', accent_pressed='#9E1F60', on_accent='#FFFFFF',
    accent_text='#A81C64', accent_soft='#FBD3E6', nav_active='#FFC2DD',
    selection='#F9BFDA', warning='#9A5A00', danger='#B3261E', info='#1565C0',
    thumb='#FFD6E8', scrollbar='#EBA6C7', tooltip='#FFFFFF')
PALETTES = {'dark': DARK, 'light': LIGHT, 'pink': PINK}


def _system_mode():
    """OS appearance without Qt, so module-level colors are right from import."""
    try:
        if sys.platform == 'darwin':
            import subprocess
            result = subprocess.run(['defaults', 'read', '-g', 'AppleInterfaceStyle'],
                                    capture_output=True, text=True, timeout=2)
            return 'dark' if 'dark' in result.stdout.lower() else 'light'
        if sys.platform.startswith('win'):
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize')
            value, _ = winreg.QueryValueEx(key, 'AppsUseLightTheme')
            return 'light' if value else 'dark'
    except Exception:
        pass
    return 'dark'


def appearance_file():
    from .paths import data_dir
    return data_dir() / 'appearance.json'


def stored_appearance():
    """'system' (default), 'light', 'dark' or 'pink' — read before any widget exists."""
    import os
    forced = os.environ.get('HORIZONTE_APPEARANCE')
    if forced in ('light', 'dark', 'system', 'pink'):
        return forced
    try:
        import json
        value = json.loads(appearance_file().read_text(encoding='utf-8')).get('appearance')
        return value if value in ('light', 'dark', 'system', 'pink') else 'system'
    except Exception:
        return 'system'


def save_appearance(value):
    import json
    path = appearance_file()
    path.write_text(json.dumps({'appearance': value}), encoding='utf-8')


def _initial_mode():
    choice = stored_appearance()
    return choice if choice in ('light', 'dark', 'pink') else _system_mode()


_mode = _initial_mode()


def set_mode(mode):
    global _mode, STYLE
    _mode = mode if mode in ('light', 'pink') else 'dark'
    STYLE = build_style()


def mode():
    return _mode


def is_dark():
    return _mode == 'dark'


def T(role):
    return PALETTES.get(_mode, DARK)[role]


# Legacy palette: explicit roles for the colors that carry meaning.
_ACCENTS = {'#62e9ad', '#55e2ab', '#76edb9', '#79f1ba', '#73f1b7', '#67eeb1', '#42dd9d'}
_ACCENT_LIGHT = {'#80f2bd', '#a4f9d3'}
_ON_ACCENT = {'#10291e', '#10251d', '#0a251a', '#06241a'}
_EXPLICIT = {
    '#2c5144': 'accent_soft', '#345a4c': 'accent_soft', '#315b50': 'selection', '#315c50': 'selection',
    '#285543': 'selection', '#203e36': 'accent_soft', '#183032': 'nav_active', '#19332f': 'accent_soft',
    '#1b493f': 'accent_soft', '#96b7a6': 'text_sec', '#227461': 'accent_pressed',
    '#30242c': 'raised', '#482a34': 'control_hover', '#59303b': 'control_pressed',
}
# Saturated status/speaker colors keep their hue; light mode darkens them for contrast.
_STATUS = {'#ed707a': 'danger', '#e6b65e': 'warning', '#62c5e8': 'info'}


def _hls(value):
    value = value.lstrip('#')
    r, g, b = (int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hls(r, g, b)


def _hex(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return '#%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255))


def _neutral(lightness):
    """Map the legacy navy ramp (dark UI) onto the neutral graphite ramp."""
    ramp = ((0.085, 'field'), (0.12, 'window'), (0.165, 'surface'), (0.21, 'raised'),
            (0.25, 'control'), (0.33, 'border_strong'), (0.48, 'text_disabled'),
            (0.60, 'text_ter'), (0.72, 'text_sec'), (2.0, 'text'))
    for limit, role in ramp:
        if lightness < limit:
            return T(role)
    return T('text')


def C(value):
    """Current-theme equivalent of a legacy color literal."""
    if not isinstance(value, str) or not value.startswith('#') or len(value) != 7:
        return value
    key = value.lower()
    if key in _ACCENTS:
        return T('accent')
    if key in _ACCENT_LIGHT:
        return T('accent_hover')
    if key in _ON_ACCENT:
        return T('on_accent')
    if key in _EXPLICIT:
        return T(_EXPLICIT[key])
    if key in _STATUS:
        return T(_STATUS[key])
    if key in ('#ffffff', '#f4f7fa', '#f5f7fa') and _mode == 'dark':
        return '#FFFFFF'
    h, l, s = _hls(key)
    if s > 0.42 and 0.25 < l < 0.85:          # meaningful hue (speakers, states)
        return value if _mode == 'dark' else _hex(h, l * 0.62, min(1, s * 1.1))
    return _neutral(l)


def hue(value):
    """Keep a brand/state hue; darker in light mode so it keeps contrast."""
    if _mode == 'dark':
        return value
    h, l, s = _hls(value.lower())
    return _hex(h, l * 0.62, min(1, s * 1.1))


_HEX = re.compile(r'#[0-9A-Fa-f]{6}\b')


class Themed(str):
    """A style sheet already mapped to the current mode that remembers its template,
    so it can be mapped again when the mode changes while the app is open (r6)."""
    template = ''


def qss(text):
    value = Themed(_HEX.sub(lambda match: C(match.group(0)), text))
    value.template = getattr(text, 'template', text)
    return value


_STYLED = None


def track_styles():
    """Remember which widgets received a qss() style sheet (weakly), once per process."""
    global _STYLED
    if _STYLED is not None:
        return
    import weakref
    from PySide6.QtWidgets import QWidget
    _STYLED = weakref.WeakKeyDictionary()
    original = QWidget.setStyleSheet

    def setStyleSheet(widget, text):
        try:
            if isinstance(text, Themed):
                _STYLED[widget] = text.template
            else:
                _STYLED.pop(widget, None)
        except TypeError:
            pass
        original(widget, text)
    QWidget.setStyleSheet = setStyleSheet


def restyle_tracked():
    """Map every remembered style sheet to the current mode."""
    for widget, template in list((_STYLED or {}).items()):
        try:
            widget.setStyleSheet(qss(template))
        except RuntimeError:  # widget already destroyed on the C++ side
            pass


def ui_font_family():
    if sys.platform == 'darwin':
        return None                     # Qt already uses San Francisco on macOS.
    if sys.platform.startswith('win'):
        return '"Segoe UI Variable Text", "Segoe UI"'
    return None


def build_style():
    t = PALETTES.get(_mode, DARK)
    family = ui_font_family()
    family_rule = f'font-family: {family};' if family else ''
    return f'''
QWidget {{ color: {t['text']}; {family_rule} font-size: 13px; }}
QMainWindow, QWidget#shell, QWidget#mainPage {{ background: {t['window']}; }}
QFrame#sidebar {{ background: {t['sidebar']}; border: none; border-right: 1px solid {t['separator']}; }}
QFrame#sidebar QLabel {{ background: transparent; }}
QLabel#brandName {{ font-size: 13px; font-weight: 600; }}
QLabel#brandSub {{ color: {t['text_sec']}; font-size: 13px; }}
QLabel#version {{ color: {t['text_ter']}; font-size: 11px; }}
QFrame#pageHeader {{ background: transparent; border: none; border-bottom: 1px solid {t['separator']}; }}
QLabel#pageTitle, QLabel#headerTitle {{ font-size: 15px; font-weight: 600; }}
QLabel#pageSubtitle {{ color: {t['text_sec']}; font-size: 12px; }}
QLabel#title {{ font-size: 15px; font-weight: 600; }}
QLabel#sectionLabel {{ color: {t['text_sec']}; font-size: 11px; font-weight: 600; }}
QLabel#settingTitle {{ font-size: 13px; font-weight: 600; }}
QWidget#settingRow {{ background: transparent; }}
QLabel#author {{ color: {t['text_sec']}; font-size: 12px; }}
QLabel#muted {{ color: {t['text_sec']}; font-size: 12px; }}
QLabel#fieldLabel {{ color: {t['text_sec']}; font-size: 11px; }}
QLabel#platform {{ color: {t['text_sec']}; background: {t['raised']}; border-radius: 5px; padding: 1px 7px; font-size: 11px; }}
QLabel#operationTitle {{ font-size: 13px; font-weight: 600; }}
QLabel#operationCaption {{ color: {t['text_sec']}; font-size: 12px; }}
QLabel#metrics {{ color: {t['text_sec']}; font-size: 12px; }}
QLabel#sidebarTagline {{ color: {t['text_sec']}; font-size: 12px; }}
QFrame#panel, QFrame#progressCard, QFrame#historyRow, QFrame#inspectorCard, QWidget#speakerCard {{
 background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 10px;
}}
QWidget#speakerCard QLabel, QFrame#panel QLabel, QFrame#progressCard QLabel, QFrame#historyRow QLabel, QFrame#inspectorCard QLabel {{ background: transparent; border: none; }}
QFrame#panel QLabel#platform {{ background: {t['raised']}; border-radius: 5px; }}
QFrame#plain, QFrame#inputStack {{ background: transparent; border: none; }}
QFrame#inspector {{ background: {t['sidebar']}; border: none; border-left: 1px solid {t['separator']}; }}
QFrame#otherOptions {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 10px; }}
QFrame#separator {{ background: {t['separator']}; border: none; max-height: 1px; }}
QLineEdit, QComboBox {{
 background: {t['field']}; color: {t['text']}; border: 1px solid {t['border_strong']};
 border-radius: 6px; padding: 4px 8px; font-size: 13px; min-height: 18px;
 selection-background-color: {t['selection']}; selection-color: {t['text']};
}}
QComboBox {{ background: {t['control']}; padding-right: 22px; }}
QComboBox:hover {{ background: {t['control_hover']}; }}
QLineEdit:focus, QComboBox:focus {{ border-color: {t['accent']}; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox::down-arrow {{ width: 8px; height: 8px; }}
QComboBox QAbstractItemView {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border_strong']};
 selection-background-color: {t['selection']}; selection-color: {t['text']}; padding: 0; outline: 0; }}
QComboBox QAbstractItemView::item {{ padding: 4px 10px; }}
QComboBox:disabled, QLineEdit:disabled {{ color: {t['text_disabled']}; border-color: {t['border']}; }}
QFrame#urlField {{ background: {t['field']}; border: 1px solid {t['border_strong']}; border-radius: 8px; }}
QLineEdit#urlInput {{ border: none; background: transparent; padding: 0; font-size: 13px; }}
QPushButton {{
 background: {t['control']}; border: 1px solid {t['border_strong']}; border-radius: 6px;
 color: {t['text']}; padding: 5px 12px; font-size: 13px; font-weight: 500;
}}
QPushButton:hover {{ background: {t['control_hover']}; }}
QPushButton:pressed {{ background: {t['control_pressed']}; }}
QPushButton:disabled {{ color: {t['text_disabled']}; background: {t['control']}; border-color: {t['border']}; }}
QPushButton#primary {{ background: {t['accent']}; color: {t['on_accent']}; border: 1px solid {t['accent']}; font-weight: 600; }}
QPushButton#primary:hover {{ background: {t['accent_hover']}; border-color: {t['accent_hover']}; }}
QPushButton#primary:pressed {{ background: {t['accent_pressed']}; }}
QPushButton#primary:disabled {{ background: {t['accent_soft']}; color: {t['text_ter']}; border-color: {t['accent_soft']}; }}
QPushButton#secondary {{ background: {t['control']}; color: {t['text_sec']}; }}
QPushButton#secondary:disabled {{ background: {t['control']}; color: {t['text_sec']}; border-color: {t['border']}; }}
QPushButton#ghost {{ background: transparent; border: none; color: {t['text_sec']}; padding: 4px 6px; font-weight: 400; }}
QPushButton#ghost:hover {{ color: {t['text']}; background: {t['raised']}; }}
QPushButton#danger {{ color: {t['danger']}; }}
QPushButton#repeat {{ background: {t['control']}; color: {t['text_sec']}; }}
QPushButton#nav {{ background: transparent; border: none; border-radius: 7px; text-align: left; color: {t['text']};
 font-size: 13px; font-weight: 400; padding: 0 10px; }}
QPushButton#nav:checked {{ background: {t['nav_active']}; font-weight: 500; }}
QPushButton#nav:hover:!checked {{ background: {t['raised']}; }}
QPushButton#historyAction {{ padding: 4px; background: transparent; border: none; border-radius: 6px; }}
QPushButton#historyAction:hover {{ background: {t['raised']}; }}
QPushButton#historyAction:disabled {{ background: transparent; }}
QPushButton#audioOption, QPushButton#futureOption {{ text-align: left; padding: 8px 12px; background: {t['surface']};
 border: 1px solid {t['border']}; font-weight: 400; font-size: 12px; }}
QPushButton#audioOption:hover {{ border-color: {t['accent']}; }}
QPushButton#futureOption:disabled {{ background: {t['surface']}; color: {t['text_ter']}; }}
QProgressBar {{ background: {t['raised']}; border: none; border-radius: 2px; min-height: 4px; max-height: 4px; }}
QProgressBar::chunk {{ background: {t['accent']}; border-radius: 2px; }}
QPlainTextEdit, QTextEdit {{ background: {t['field']}; color: {t['text']}; border: 1px solid {t['border']};
 border-radius: 8px; padding: 6px; font-size: 12px; selection-background-color: {t['selection']}; selection-color: {t['text']}; }}
QToolButton {{ color: {t['text_sec']}; border: none; background: transparent; padding: 3px 0; font-size: 12px; }}
QToolButton:hover {{ color: {t['text']}; }}
QCheckBox {{ color: {t['text']}; spacing: 7px; padding: 2px; font-size: 13px; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border-radius: 4px; border: 1px solid {t['border_strong']}; background: {t['control']}; }}
QCheckBox::indicator:checked {{ background: {t['accent']}; border-color: {t['accent']}; }}
QCheckBox::indicator:disabled {{ background: {t['raised']}; border-color: {t['border']}; }}
/* v1.0.4: transcription redesign (chips, strip, caps headings, transcript surface) */
QLabel#capsLabel {{ color: {t['text_ter']}; font-size: 11px; font-weight: 600; letter-spacing: 0.6px; }}
QCheckBox#chip {{ color: {t['text_sec']}; background: transparent; border: 1px solid {t['border']}; border-radius: 13px; padding: 4px 12px; font-size: 12px; font-weight: 600; spacing: 0; }}
QCheckBox#chip::indicator {{ width: 0; height: 0; border: none; background: transparent; }}
QCheckBox#chip:checked {{ color: {t['accent_text']}; background: {t['accent_soft']}; border-color: {t['accent']}; }}
QCheckBox#chip:disabled {{ color: {t['text_disabled']}; }}
QFrame#reviewStrip {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 12px; }}
QFrame#reviewStrip QLabel {{ background: transparent; border: none; }}
QPlainTextEdit#transcript {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 12px; padding: 12px 16px 12px 6px; font-size: 14px; }}
QLabel#strip_clock {{ color: {t['text_sec']}; font-size: 12px; font-family: 'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace; }}
QPushButton#flatStrip {{ background: transparent; border: none; border-radius: 8px; color: {t['text_sec']}; font-weight: 650; padding: 0 6px; }}
QPushButton#flatStrip:hover {{ background: {t['raised']}; color: {t['text']}; }}
QPushButton#flatStrip::menu-indicator {{ image: none; width: 0; }}
QPushButton#stripChip {{ background: transparent; border: 1px solid {t['border']}; border-radius: 13px; padding: 0 11px; color: {t['text_sec']}; font-size: 12px; font-weight: 650; }}
QPushButton#stripChip:checked {{ background: {t['accent_soft']}; border-color: {t['accent']}; color: {t['accent_text']}; }}
QCheckBox#stripToggle {{ background: transparent; border: none; border-radius: 8px; padding: 0 0 0 8px; spacing: 0; }}
QCheckBox#stripToggle:hover {{ background: {t['raised']}; }}
QCheckBox#stripToggle:checked {{ background: {t['accent_soft']}; }}
QCheckBox#stripToggle::indicator {{ width: 0; height: 0; border: none; background: transparent; }}
QLabel#rowLabel {{ color: {t['text_sec']}; font-size: 12px; }}
QTableWidget {{ background: {t['surface']}; alternate-background-color: {t['raised']}; border: 1px solid {t['border']};
 border-radius: 8px; gridline-color: {t['separator']}; selection-background-color: {t['selection']}; selection-color: {t['text']}; font-size: 12px; }}
QHeaderView::section {{ background: {t['raised']}; color: {t['text_sec']}; border: none; padding: 6px; font-size: 11px; }}
QScrollArea, QStackedWidget {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t['scrollbar']}; border-radius: 3px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {t['scrollbar']}; border-radius: 3px; min-width: 30px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QSplitter::handle {{ background: {t['separator']}; }}
QToolTip {{ background: {t['tooltip']}; color: {t['text']}; border: 1px solid {t['border_strong']}; padding: 4px 6px; }}
QPushButton[compact="true"] {{ padding: 4px 10px; font-size: 13px; border-radius: 6px; }}
QComboBox[compact="true"], QLineEdit[compact="true"] {{ padding: 3px 8px; padding-right: 22px; font-size: 13px; min-height: 20px; }}
QLineEdit[compact="true"] {{ padding-right: 8px; }}
QLabel#queueTitle {{ font-size: 13px; font-weight: 500; }}
QLabel#queueHeading {{ font-size: 13px; font-weight: 600; }}
QFrame#panel QLabel#queueIcon {{ background: {t['raised']}; border-radius: 5px; }}
QPushButton#queueFilter {{ padding: 2px 8px; background: transparent; border: none; border-radius: 5px; color: {t['text_sec']};
 font-size: 12px; font-weight: 400; }}
QPushButton#queueFilter:checked {{ color: {t['text']}; background: {t['nav_active']}; font-weight: 500; }}
QPushButton#queueFilter:hover:!checked {{ color: {t['text']}; }}
QTableWidget#centralQueue {{ background: transparent; border: none; border-radius: 0; selection-background-color: transparent; }}
QTableWidget#centralQueue QProgressBar {{ min-height: 4px; max-height: 4px; border-radius: 2px; }}
QFrame#panel QLabel#queueStatus {{ background: transparent; color: {t['text_sec']}; border-radius: 0; padding: 0; font-size: 12px; }}
QFrame#sourceSwitch {{ background: {t['raised']}; border: none; border-radius: 7px; }}
QPushButton#sourceSegment {{ background: transparent; color: {t['text_sec']}; border: none; border-radius: 5px; padding: 3px 10px; font-size: 12px; font-weight: 400; }}
QPushButton#sourceSegment:checked {{ background: {t['control_hover'] if _mode == 'dark' else t['surface']}; color: {t['text']}; font-weight: 500; }}
QPushButton#sourceSegment:hover:!checked {{ color: {t['text']}; }}
QPushButton#sourceSegment:disabled {{ color: {t['text_disabled']}; }}
QWidget#queueCell {{ background: {t['surface']}; border-bottom: 1px solid {t['separator']}; }}
QWidget#queueCell[active="true"] {{ background: {t['surface']}; }}
QWidget#queueCell QLabel {{ border: none; background: transparent; }}
QMenu {{ background: {t['surface']}; border: 1px solid {t['border_strong']}; padding: 4px; border-radius: 8px; }}
QMenu::item {{ padding: 5px 14px; border-radius: 5px; }}
QMenu::item:selected {{ background: {t['selection']}; }}
QFrame#historyItem {{ background: transparent; border: none; border-bottom: 1px solid {t['separator']}; border-radius: 0; }}
QFrame#historyItem:hover {{ background: {t['raised']}; }}
QFrame#historyItem QLabel {{ background: transparent; border: none; }}
QPushButton#inspectorTab {{ background: transparent; border: none; border-radius: 0; border-bottom: 2px solid {t['separator']};
 color: {t['text_sec']}; padding: 8px 4px; font-size: 13px; font-weight: 500; }}
QPushButton#inspectorTab:checked {{ color: {t['accent_text']}; border-bottom: 2px solid {t['accent']}; }}
QPushButton#inspectorTab:hover:!checked {{ color: {t['text']}; }}
QTabWidget::pane {{ border: 0; }}
QTabBar::tab {{ background: transparent; color: {t['text_sec']}; padding: 6px 14px; font-size: 12px; border: none; }}
QTabBar::tab:selected {{ color: {t['text']}; border-bottom: 2px solid {t['accent']}; }}
/* v1.0.6: window with the sections on top */
QFrame#topBar {{ background: {t['window']}; border: none; }}
QLabel#topBrand {{ font-size: 15px; font-weight: 700; }}
QPushButton#roundIcon {{ background: transparent; border: none; border-radius: 18px; padding: 0; }}
QPushButton#roundIcon:hover {{ background: {t['raised']}; }}
QPushButton#roundIcon[active="true"] {{ background: {t['raised']}; }}
QPushButton#queuePill {{ background: {t['accent_soft']}; color: {t['accent_text']}; border: none; border-radius: 15px; padding: 0 12px; font-size: 12px; font-weight: 600; }}
QPushButton#queuePill:hover {{ background: {t['selection']}; }}
/* v1.0.6: conversation pages */
QLabel#heroTitle {{ font-size: 32px; font-weight: 650; }}
QLabel#bubbleBadge {{ font-size: 11px; font-weight: 650; padding: 2px 7px; border-radius: 6px; background: {t['window']}; color: {t['text_sec']}; }}
QLabel#bubbleText {{ font-size: 13.5px; background: transparent; }}
QLabel#replyText {{ font-size: 13.5px; line-height: 150%; }}
QLabel#replyMuted {{ font-size: 12.5px; color: {t['text_ter']}; }}
QLabel#cardTitle {{ font-size: 15.5px; font-weight: 650; }}
QLabel#cardMeta {{ font-size: 13px; color: {t['text_sec']}; }}
QLabel#softPill {{ font-size: 11.5px; font-weight: 600; padding: 3px 8px; border-radius: 10px; background: {t['accent_soft']}; color: {t['accent_text']}; }}
QLabel#monoSmall {{ font-size: 12.5px; color: {t['text_sec']}; font-family: "JetBrains Mono", Menlo, monospace; }}
QFrame#chatCard {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 16px; }}
QFrame#chatCardCell {{ background: transparent; border: none; border-left: 1px solid {t['border']}; border-radius: 0; }}
QFrame#chatCardLine {{ background: {t['border']}; border: none; }}
QFrame#chatCard[joinBottom="true"] {{ border-bottom-left-radius: 6px; border-bottom-right-radius: 6px; }}
QFrame#chatCard[joinTop="true"] {{ border-top-left-radius: 6px; border-top-right-radius: 6px; }}
QFrame#segTrack {{ background: {t['window']}; border: none; border-radius: 9px; }}
QPushButton#segItem {{ background: transparent; border: none; border-radius: 7px; padding: 0 12px; color: {t['text_sec']}; font-size: 12.5px; font-weight: 600; }}
QPushButton#segItem:checked {{ background: {t['raised']}; color: {t['text']}; }}
QPushButton#selectButton {{ background: {t['window']}; border: none; border-radius: 8px; padding: 0 10px; text-align: left; font-size: 13px; font-weight: 600; }}
QPushButton#selectButton::menu-indicator {{ subcontrol-position: right center; right: 8px; }}
QPushButton#pillPrimary {{ background: {t['accent']}; color: {t['on_accent']}; border: none; border-radius: 21px; padding: 0 22px; font-size: 14px; font-weight: 650; }}
QPushButton#pillPrimary:hover {{ background: {t['accent_hover']}; }}
QPushButton#choice {{ background: transparent; color: {t['text']}; border: 1px solid {t['border']}; border-radius: 18px; padding: 0 16px; font-size: 13.5px; font-weight: 600; }}
QPushButton#choice:hover {{ background: {t['raised']}; }}
QPushButton#choicePrimary {{ background: {t['accent_soft']}; color: {t['accent_text']}; border: 1px solid {t['accent']}; border-radius: 18px; padding: 0 16px; font-size: 13.5px; font-weight: 650; }}
QPushButton#pillPrimaryMid {{ background: {t['accent']}; color: {t['on_accent']}; border: none; border-radius: 19px; padding: 0 18px; font-size: 13.5px; font-weight: 650; }}
QPushButton#pillPrimaryMid:hover {{ background: {t['accent_hover']}; }}
QPushButton#pillGhostMid {{ background: transparent; color: {t['text']}; border: 1px solid {t['border']}; border-radius: 19px; padding: 0 16px; font-size: 13.5px; font-weight: 600; }}
QPushButton#pillGhostMid:hover {{ background: {t['raised']}; }}
QPushButton#pillPrimary:disabled {{ background: {t['accent_soft']}; color: {t['text_ter']}; }}
QPushButton#pillGhost {{ background: transparent; border: 1px solid {t['border']}; border-radius: 21px; padding: 0 16px; font-size: 13.5px; font-weight: 600; }}
QPushButton#pillGhost:hover {{ background: {t['raised']}; }}
QPushButton#pillSmall {{ background: transparent; border: 1px solid {t['border']}; border-radius: 17px; padding: 0 14px; font-size: 12.5px; font-weight: 600; }}
QPushButton#ghostHelp {{ background: transparent; border: none; border-radius: 9px; padding: 0 10px; font-size: 12.5px; color: {t['text_sec']}; }}
QPushButton#ghostHelp:hover {{ background: {t['raised']}; color: {t['text']}; }}
QPushButton#pillSmall:hover {{ background: {t['raised']}; }}
QPushButton#pillSmallPrimary {{ background: {t['accent']}; color: {t['on_accent']}; border: none; border-radius: 17px; padding: 0 14px; font-size: 12.5px; font-weight: 650; }}
QPushButton#linkButton {{ background: transparent; border: none; padding: 0; color: {t['accent_text']}; font-weight: 600; }}
QPushButton#stepButton {{ background: {t['raised']}; border: none; border-radius: 6px; min-width: 24px; max-width: 24px; min-height: 24px; max-height: 24px; padding: 0; font-size: 14px; font-weight: 600; }}
QFrame#timeBox {{ background: {t['window']}; border: 1px solid {t['border']}; border-radius: 10px; }}
QLineEdit#timeEdit {{ background: transparent; border: 1px solid transparent; border-radius: 6px; padding: 2px 4px; font-size: 13px; font-weight: 600; font-family: "JetBrains Mono", Menlo, monospace; color: {t['text']}; min-height: 0; }}
QLineEdit#timeEdit:hover {{ border-color: {t['border']}; }}
QLineEdit#timeEdit:focus {{ border-color: {t['accent']}; background: {t['surface']}; }}
QFrame#composer {{ background: transparent; border: none; }}
QLineEdit#composerField {{ background: transparent; border: none; padding: 0; font-size: 15px; }}
QPushButton#composerPlus {{ background: transparent; border: 1px solid {t['border']}; border-radius: 17px; padding: 0; }}
QPushButton#composerPlus:hover {{ background: {t['raised']}; }}
QPushButton#composerSend {{ background: {t['raised']}; border: none; border-radius: 19px; padding: 0; }}
QPushButton#composerSend[ready="true"] {{ background: {t['accent']}; }}
QPushButton#heroChip {{ background: transparent; border: 1px solid {t['border']}; border-radius: 16px; padding: 0 14px; color: {t['text_sec']}; font-size: 12.5px; font-weight: 600; }}
QPushButton#heroChip:hover {{ background: {t['raised']}; color: {t['text']}; }}
QPushButton#recentTile {{ background: transparent; border: none; text-align: left; padding: 0; }}
QLabel#capsLabel {{ font-size: 10.5px; font-weight: 700; letter-spacing: 1px; color: {t['text_ter']}; }}
QLabel#sectionMuted {{ font-size: 12.5px; font-weight: 650; color: {t['text_sec']}; }}
QLabel#tileTitle {{ font-size: 13px; font-weight: 600; }}
QFrame#plainCell {{ background: transparent; border: none; }}
QFrame#termsBox {{ background: {t['window']}; border: none; border-radius: 9px; }}
QLineEdit#termsInput {{ background: transparent; border: none; padding: 0 4px; font-size: 13px; min-height: 0; }}
QPushButton#termChip {{ background: {t['raised']}; border: none; border-radius: 13px; padding: 0 10px; font-size: 12.5px; font-weight: 600; }}
QPushButton#termChip:hover {{ background: {t['border_strong']}; }}
QLabel#stageText {{ font-size: 13.5px; color: {t['text_sec']}; }}
QLabel#stageText[stage="run"] {{ color: {t['text']}; font-weight: 600; }}
QLabel#stageText[stage="wait"] {{ color: {t['text_ter']}; }}
QFrame#warnCard {{ background: #2A2418; border: 1px solid #5A4A22; border-radius: 12px; }}
QLabel#warnText {{ color: #F2C66D; font-size: 13px; }}
QPushButton#linkMuted {{ background: transparent; border: none; padding: 0 4px; color: {t['text_sec']}; font-size: 12.5px; }}
QPushButton#linkMuted:hover {{ color: {t['text']}; text-decoration: underline; }}
QPushButton#termsToggle {{ background: transparent; border: none; border-radius: 16px; text-align: left; padding: 0; }}
QPushButton#termsToggle:hover {{ background: {t['raised']}; }}
QLabel#termsCaption {{ font-size: 13px; font-weight: 650; color: {t['text']}; }}
QLabel#termsBadge {{ background: {t['raised']}; color: {t['text_sec']}; border-radius: 9px; padding: 1px 8px; font-size: 12px; font-weight: 600; }}
QLabel#toolGrip {{ color: {t['text_ter']}; font-size: 13px; letter-spacing: -2px; }}
QPushButton#toolClose {{ background: transparent; border: none; border-radius: 12px; color: {t['text_ter']}; font-size: 15px; padding: 0; }}
QPushButton#toolClose:hover {{ background: {t['raised']}; color: {t['text']}; }}
QFrame#toolLine {{ background: {t['border']}; border: none; }}
QFrame#toolCornerQuiet {{ background: transparent; border: none; }}
QFrame#toolCornerQuiet QPushButton#toolClose {{ font-size: 13px; border-radius: 6px; color: {t['text_ter']}; }}
QFrame#toolCorner {{ background: {t['raised']}; border: 1px solid {t['border_strong']}; border-radius: 8px; }}
QScrollArea#toolScroll, QWidget#toolBody {{ background: transparent; border: none; }}
QFrame#toolMenu {{ background: {t['surface']}; border: 1px solid {t['border_strong']}; border-radius: 14px; }}
QLabel#toolDetails {{ font-size: 12.5px; }}
QPushButton#toolPill {{ background: transparent; border: 1px solid {t['border']}; border-radius: 14px; padding: 0 12px; font-size: 12.5px; font-weight: 600; min-height: 28px; max-height: 28px; }}
QPushButton#toolPill:hover {{ background: {t['raised']}; }}
QPushButton#toolPillAccent {{ background: rgba(61,220,151,0.14); color: {t['accent']}; border: 1px solid rgba(61,220,151,0.45); border-radius: 14px; padding: 0 12px; font-size: 12.5px; font-weight: 650; min-height: 28px; max-height: 28px; }}
QPushButton#toolPillAccent:hover {{ background: rgba(61,220,151,0.24); }}
QFrame#toolSeg {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 14px; }}
QPushButton#toolSegButton {{ background: transparent; border: none; border-radius: 11px; padding: 0 10px; min-height: 22px; max-height: 22px; font-size: 12px; font-weight: 600; color: {t['text_sec']}; }}
QPushButton#toolSegButton:checked {{ background: {t['raised']}; color: {t['text']}; }}
QLabel#monoTick {{ font-size: 10.5px; color: {t['text_ter']}; font-family: "JetBrains Mono", Menlo, monospace; }}
QLabel#stickerEnd {{ font-size: 13px; font-weight: 600; color: {t['text_sec']}; font-family: "JetBrains Mono", Menlo, monospace; }}
QLabel#stickerWarning {{ font-size: 12px; color: {t['text_sec']}; }}
QSlider#stickerZoom::groove:horizontal {{ height: 4px; border-radius: 2px; background: {t['border']}; }}
QSlider#stickerZoom::sub-page:horizontal {{ height: 4px; border-radius: 2px; background: {t['accent']}; }}
QSlider#stickerZoom::handle:horizontal {{ width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; background: {t['text']}; }}
QLabel#doneText {{ font-size: 14px; font-weight: 650; color: {t['accent_text']}; }}
QLabel#greyPill {{ font-size: 11.5px; font-weight: 600; padding: 3px 9px; border-radius: 10px; background: {t['raised']}; color: {t['text_sec']}; }}
QFrame#queueSheet {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 18px; }}
QFrame#queueSheet QFrame#panel {{ background: transparent; border: none; }}
QLabel#sheetTitle {{ font-size: 17px; font-weight: 700; }}
QLabel#replyMuted[error="true"] {{ color: {t['danger']}; }}
QWidget#settingsBackdrop {{ background: {t['window']}; }}
QFrame#settingsSheet {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 20px; }}
QFrame#settingsNav {{ background: {t['window']}; border: none; border-right: 1px solid {t['border']}; border-top-left-radius: 20px; border-bottom-left-radius: 20px; }}
QLabel#settingsNavTitle {{ font-size: 12px; font-weight: 700; letter-spacing: 1px; color: {t['text_ter']}; }}
QPushButton#settingsCategory {{ background: transparent; border: none; border-radius: 10px; padding: 0 12px; text-align: left; font-size: 13.5px; font-weight: 500; color: {t['text_sec']}; }}
QPushButton#settingsCategory:hover {{ color: {t['text']}; }}
QPushButton#settingsCategory:checked {{ background: {t['raised']}; color: {t['text']}; font-weight: 600; }}
QLabel#settingsTitle {{ font-size: 22px; font-weight: 700; }}
QWidget#settingsContent {{ background: transparent; }}
QFrame#settingsCard {{ background: {t['window']}; border: 1px solid {t['border']}; border-radius: 16px; }}
QFrame#settingsCard QWidget#settingRow {{ background: transparent; }}
QLabel#pageTitleLarge {{ font-size: 24px; font-weight: 700; }}
QLineEdit#historySearch {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 17px; padding: 0 12px; font-size: 14px; }}
QLineEdit#historySearch:focus {{ border-color: {t['accent']}; }}
QPushButton#filterPill {{ background: transparent; border: 1px solid {t['border']}; border-radius: 16px; padding: 0 14px; color: {t['text_sec']}; font-size: 13px; font-weight: 600; }}
QPushButton#filterPill:hover {{ background: {t['raised']}; color: {t['text']}; }}
QPushButton#filterPill:checked {{ background: {t['accent_soft']}; border-color: {t['accent']}; color: {t['accent_text']}; }}
QFrame#historyCard {{ background: transparent; border: none; }}
QFrame#historyCard QPushButton#historyAction {{ background: transparent; border: none; border-radius: 15px; }}
QFrame#historyCard QPushButton#historyAction:hover {{ background: {t['raised']}; }}
''' + tecla_style(t)


BACKDROP = False   # c032: a background texture is on (app/backdrop.py paints it on the window's base layer)


REFERO = True   # c034: the "Refero" look (flat); False goes back to the lit keys of c028


def tecla_style(t):
    """v1.0.6.1 c028 - option A "Tecla iluminada" (canvas "Tecla-A", approved 27/11): buttons are keys with a lit top
    edge and a darker bottom edge, the main action is a lit mint key, choices sit in a sunken track, cards have a
    slightly lit top. Appended after the base sheet, so only these looks change (sizes, names and behaviour stay)."""
    dark = _mode == 'dark'
    v = 'qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {}, stop:1 {})'.format
    if dark:
        key, key_hover, key_down = v('rgba(255,255,255,10)', 'rgba(255,255,255,24)'), v('rgba(255,255,255,16)', 'rgba(255,255,255,32)'), 'rgba(255,255,255,8)'
        line, top, bottom, line_hover = 'rgba(255,255,255,38)', 'rgba(255,255,255,54)', 'rgba(0,0,0,120)', 'rgba(255,255,255,84)'
        track, track_line, seg_on, seg_top = '#0E0F11', 'rgba(255,255,255,16)', v('#2A2C31', '#222428'), 'rgba(255,255,255,24)'
        main, main_hover, main_line, main_top = v('#5BE6AA', '#3DDC97'), v('#70ECB7', '#52E3A4'), 'rgba(0,0,0,140)', 'rgba(255,255,255,160)'
        card, card_line, card_top = v('#1B1C20', '#16171A'), 'rgba(255,255,255,20)', 'rgba(255,255,255,32)'
        badge = 'rgba(5,38,26,40)'
        if REFERO:   # c034 (canvas "Refero", approved 29/11): flat keys and panels - no lit edges, no gradients
            key, key_hover, key_down = '#26272B', '#303136', '#222327'
            line = top = bottom = line_hover = 'transparent'   # transparent borders keep every size as it was
            track, track_line, seg_on, seg_top = '#0F1012', 'rgba(255,255,255,18)', '#2A2B30', 'transparent'
            main, main_hover, main_line, main_top = '#3DDC97', '#56E6A8', 'transparent', 'transparent'
            card, card_line, card_top = '#18191C', 'transparent', 'transparent'
    else:
        key, key_hover, key_down = v('#FFFFFF', '#F1F1F4'), v('#FFFFFF', '#EAEAEE'), t['control_pressed']
        line, top, bottom, line_hover = 'rgba(0,0,0,36)', 'rgba(0,0,0,22)', 'rgba(0,0,0,72)', 'rgba(0,0,0,74)'
        track, track_line, seg_on, seg_top = t['raised'], 'rgba(0,0,0,16)', t['surface'], 'rgba(0,0,0,20)'
        main, main_hover, main_line, main_top = t['accent'], t['accent_hover'], 'rgba(0,0,0,70)', 'rgba(255,255,255,110)'
        card, card_line, card_top = t['surface'], t['border'], t['border']
        badge = 'rgba(255,255,255,46)'
    keys = ('QPushButton', 'QPushButton#secondary', 'QPushButton#repeat', 'QPushButton#pillGhost', 'QPushButton#pillGhostMid',
            'QPushButton#pillSmall', 'QPushButton#choice', 'QPushButton#toolPill', 'QPushButton#heroChip', 'QPushButton#selectButton')
    mains = ('QPushButton#primary', 'QPushButton#pillPrimary', 'QPushButton#pillPrimaryMid', 'QPushButton#pillSmallPrimary')
    on = lambda names, state: ', '.join(n + state for n in names)
    return f"""
{on(keys, '')} {{ background: {key}; color: {t['text']}; border: 1px solid {line}; border-top-color: {top}; border-bottom-color: {bottom}; border-radius: 8px; }}
{on(keys, ':hover')} {{ background: {key_hover}; border-color: {line_hover}; border-bottom-color: {bottom}; }}
{on(keys, ':pressed')} {{ background: {key_down}; border-top-color: {bottom}; }}
{on(keys, ':disabled')} {{ background: {key}; color: {t['text_disabled']}; border-color: {line}; }}
{on(mains, '')} {{ background: {main}; color: {t['on_accent']}; border: 1px solid {main_line}; border-top-color: {main_top}; border-radius: 8px; }}
{on(mains, ':hover')} {{ background: {main_hover}; }}
{on(mains, ':pressed')} {{ background: {t['accent_pressed']}; }}
{on(mains, ':disabled')} {{ background: {t['accent_soft']}; color: {t['text_ter']}; border-color: {t['accent_soft']}; }}
QPushButton#pillPrimary {{ border-radius: 9px; padding: 0 21px; }}
QPushButton#pillPrimaryMid {{ padding: 0 17px; }}
QPushButton#pillSmallPrimary {{ padding: 0 13px; }}   /* these had no border: 1 px less padding keeps every size as it was */
QPushButton#choicePrimary {{ border-radius: 8px; }}
QPushButton#stripChip, QPushButton#filterPill {{ border-radius: 8px; }}
QFrame#segTrack, QFrame#toolSeg, QFrame#sourceSwitch {{ background: {track}; border: 1px solid {track_line}; border-radius: 10px; }}
QPushButton#segItem, QPushButton#toolSegButton, QPushButton#sourceSegment {{ background: transparent; border: 1px solid transparent; border-radius: 7px; color: {t['text_ter']}; }}
QPushButton#segItem {{ padding: 0 11px; }}
QPushButton#selectButton {{ padding: 0 9px; }}
QPushButton#toolSegButton {{ padding: 0 9px; }}
QPushButton#sourceSegment {{ padding: 2px 9px; }}
QPushButton#segItem:hover:!checked, QPushButton#toolSegButton:hover:!checked, QPushButton#sourceSegment:hover:!checked {{ color: {t['text_sec']}; }}
QPushButton#segItem:checked, QPushButton#toolSegButton:checked, QPushButton#sourceSegment:checked {{ background: {seg_on}; color: {t['text']}; border: 1px solid transparent; border-top-color: {seg_top}; }}
QFrame#chatCard {{ background: {card}; border: 1px solid {card_line}; border-top-color: {card_top}; }}
QPushButton#composerSend, QPushButton#composerSend[ready="true"] {{ background: transparent; border: none; }}
QPushButton#composerPlus {{ background: transparent; border: none; border-radius: 17px; }}
QPushButton#composerPlus:hover {{ background: rgba(255,255,255,0.06); }}   /* c055 (user, 05/12): only the "+", no square around it */   /* c030: painted by SendKey (green ball + glow) */
{'QWidget#shell, QWidget#mainPage { background: transparent; }' if BACKDROP else ''}
QFrame#userBubble QLabel#bubbleText {{ color: {t['on_accent']}; font-weight: 500; }}
QFrame#userBubble QLabel#bubbleBadge {{ background: {badge}; color: {t['on_accent']}; }}
{refero_bubble(t) if REFERO else ''}
"""


def refero_bubble(t):
    """c034 (canvas "Refero"): your message is a neutral grey balloon; the site's name sits in a soft green tag."""
    dark = t['window'].lower() == '#111214'
    key, key_hover, divider = ('#26272B', '#303136', 'rgba(255,255,255,20)') if dark else (t['raised'], t['border'], t['border'])
    return (f"QFrame#userBubble QLabel#bubbleText {{ color: {t['text']}; font-weight: 500; }}\n"
            f"QFrame#userBubble QLabel#bubbleBadge {{ background: rgba(61,220,151,31); color: {t['accent']}; font-weight: 700; border-radius: 6px; padding: 2px 8px; }}\n"
            # c035: the Trecho card's double button (Baixar | Adicionar à fila), the full width of the card
            f"QFrame#clipPair {{ background: transparent; border: none; }}\n"
            f"QPushButton#clipPairLeft, QPushButton#clipPairRight {{ background: {key}; color: {t['text']}; border: none; font-size: 12.5px; font-weight: 600; padding: 0 10px; }}\n"
            f"QPushButton#clipPairLeft {{ border-top-left-radius: 8px; border-bottom-left-radius: 8px; border-top-right-radius: 0; border-bottom-right-radius: 0; }}\n"
            f"QPushButton#clipPairRight {{ border-top-right-radius: 8px; border-bottom-right-radius: 8px; border-top-left-radius: 0; border-bottom-left-radius: 0; border-left: 1px solid {divider}; }}\n"
            f"QPushButton#clipPairSolo {{ background: {key}; color: {t['text']}; border: none; font-size: 12.5px; font-weight: 600; padding: 0 10px; border-radius: 8px; }}\n"
            f"QPushButton#clipPairLeft:hover, QPushButton#clipPairRight:hover, QPushButton#clipPairSolo:hover {{ background: {key_hover}; }}\n"
            f"QPushButton#clipPairLeft:disabled, QPushButton#clipPairRight:disabled {{ color: {t['text_disabled']}; }}")


STYLE = build_style()


def apply(app, store=None):
    """Install the style sheet for the mode chosen at import time."""
    track_styles()
    app.setStyleSheet(STYLE)
    return _mode


def system_mode():
    return _system_mode()

def style_of(widget):
    """v1.0.3: widget.style() guarded - PySide6 may hand back a stale wrapper of another type (seen as
    QWidgetItem in the macOS bundle after layout items were removed); fall back to the app style."""
    from PySide6.QtWidgets import QApplication, QStyle
    try: style = widget.style()
    except RuntimeError: style = None
    return style if isinstance(style, QStyle) else QApplication.style()
