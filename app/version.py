"""Single source of the product identity shown in the window, tray, About and IPC (r5).

Windows keeps its own numbering (RC6 line); macOS candidates use 1.0.1-rN.
"""
import sys

MACOS_VERSION = '1.0.1-r5'
WINDOWS_VERSION = '1.0.0 RC6'
VERSION = MACOS_VERSION if sys.platform == 'darwin' else WINDOWS_VERSION
# Protocol-facing identifier (no spaces), e.g. 1.0.1-r5 or 1.0.0-rc6.
APP_ID_VERSION = VERSION.replace(' ', '-').lower()
DATA_NAMESPACE = 'Horizonte Downloader Candidates/v' + MACOS_VERSION


def window_title():
    if sys.platform == 'darwin':
        return f'Horizonte Downloader — v{VERSION} (teste)'
    return f'Horizonte Downloader {VERSION} — candidata de teste'


def product_label():
    return f'Horizon Downloader macOS v{VERSION} — Experimental' if sys.platform == 'darwin' else f'Horizonte Downloader {VERSION}'
