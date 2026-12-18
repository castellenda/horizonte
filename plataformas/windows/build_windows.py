"""Gera o Horizonte para Windows a partir do código compartilhado (rodar no Windows, na raiz do repositório).

    python plataformas\\windows\\build_windows.py

Pré-requisitos na raiz: bin\\ffmpeg.exe, bin\\ffprobe.exe, bin\\node.exe; opcional models\\whisper-turbo\\ (transcrição).
O GitHub Actions (.github/workflows/windows.yml) prepara tudo isso sozinho.
Saída: dist\\Horizonte-Downloader-<versão>\\ (pasta portátil: o .exe precisa da pasta _internal ao lado).
"""
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def version():
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from app.version import WINDOWS_VERSION
    return WINDOWS_VERSION


def build():
    if os.name != 'nt':
        raise SystemExit('Este script gera a versão Windows e precisa rodar no Windows.')
    for tool in ('ffmpeg.exe', 'ffprobe.exe', 'node.exe'):
        if not (ROOT / 'bin' / tool).is_file():
            raise SystemExit(f'Falta bin\\{tool} (veja plataformas/windows/README.md).')
    v = version(); name = 'Horizonte Downloader'
    out = ROOT / 'dist' / f'Horizonte-Downloader-{v}'
    if out.exists():
        raise SystemExit(f'{out} já existe: use outra pasta ou apague a anterior.')
    from PyInstaller.__main__ import run
    sep = ';'
    args = ['--noconfirm', '--clean', '--onedir', '--windowed', '--name', name,
            '--distpath', str(ROOT / 'build-windows' / 'dist'), '--workpath', str(ROOT / 'build-windows' / 'work'),
            '--specpath', str(ROOT / 'build-windows'),
            '--icon', str(ROOT / 'assets' / 'horizonte.ico'),
            '--paths', str(ROOT / 'vendor'),          # o yt-dlp atualizado que o app usa (vendor/)
            '--add-data', str(ROOT / 'assets') + sep + 'assets',
            '--add-data', str(ROOT / 'translations') + sep + 'translations',
            '--add-data', str(ROOT / 'THIRD-PARTY.md') + sep + '.',
            '--collect-all', 'yt_dlp', '--collect-all', 'yt_dlp_ejs', '--collect-all', 'curl_cffi', '--collect-all', 'cffi',
            '--collect-all', 'faster_whisper', '--collect-all', 'ctranslate2', '--collect-all', 'av',
            '--collect-all', 'onnxruntime', '--collect-all', 'tokenizers',
            '--copy-metadata', 'faster-whisper', '--copy-metadata', 'ctranslate2', '--copy-metadata', 'certifi',
            '--copy-metadata', 'PySide6-Essentials', '--copy-metadata', 'cffi', '--copy-metadata', 'curl_cffi',
            '--hidden-import', 'PySide6.QtMultimedia', '--hidden-import', 'PySide6.QtSvg', '--hidden-import', 'PySide6.QtNetwork']
    for tool in ('ffmpeg.exe', 'ffprobe.exe', 'node.exe'):
        args += ['--add-binary', str(ROOT / 'bin' / tool) + sep + 'bin']
    model = ROOT / 'models' / 'whisper-turbo'
    if (model / 'model.bin').is_file():
        args += ['--add-data', str(model) + sep + 'models/whisper-turbo']
    else:
        print('AVISO: sem models\\whisper-turbo — o app abre, mas a transcrição pedirá o modelo.')
    if (ROOT / 'gpu-runtime').is_dir() and list((ROOT / 'gpu-runtime').glob('*.dll')):
        args += ['--add-binary', str(ROOT / 'gpu-runtime' / '*.dll') + sep + 'gpu-runtime']
    run(args + [str(ROOT / 'main.py')])
    shutil.copytree(ROOT / 'build-windows' / 'dist' / name, out)
    if (ROOT / 'third-party').exists():
        shutil.copytree(ROOT / 'third-party', out / 'third-party', dirs_exist_ok=True)
    (out / 'VERSAO.txt').write_text(f'Horizonte Downloader {v} (Windows)\n', encoding='utf-8')
    print('Pronto: ' + str(out))
    return out


if __name__ == '__main__':
    build()
