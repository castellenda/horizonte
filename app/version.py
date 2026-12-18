"""Single source of the product identity shown in the window, tray, About and IPC (r5).

Windows keeps its own numbering (RC6 line); macOS uses plain versions (1.0.4) from here on.
"""
import sys

# Set only by the macOS distribution build (tools/macos/build_bundle.py, HORIZONTE_DIST): the
# released app keeps the v1.0 data folder, so history, settings and the Companion link carry over.
RELEASE = None

MACOS_VERSION = RELEASE or '1.0.6'
# 18/12: the Windows build now comes from this same code (plataformas/windows); RC6 stays in the history (tag v1.0.0-rc6).
WINDOWS_VERSION = '1.0.6.1'
VERSION = MACOS_VERSION if sys.platform == 'darwin' else WINDOWS_VERSION
# Protocol-facing identifier (no spaces), e.g. 1.0.1-r5 or 1.0.0-rc6.
APP_ID_VERSION = VERSION.replace(' ', '-').lower()
DATA_NAMESPACE = 'Horizonte Downloader' if RELEASE else 'Horizonte Downloader Candidates/v' + MACOS_VERSION
# Windows test builds keep their own folder: the installed RC6 uses 'Horizonte Downloader 0.9' and must stay untouched.
WINDOWS_DATA_NAMESPACE = 'Horizonte Downloader Candidates/v' + WINDOWS_VERSION


def window_title():
    if sys.platform == 'darwin':
        return 'Horizon Downloader' if RELEASE else f'Horizonte Downloader — v{VERSION} (teste)'
    return f'Horizonte Downloader {VERSION} — candidata de teste'


def product_label():
    if sys.platform == 'darwin':
        return f'Horizon Downloader macOS v{VERSION}' if RELEASE else f'Horizon Downloader macOS v{VERSION} — Experimental'
    return f'Horizonte Downloader {VERSION}'
