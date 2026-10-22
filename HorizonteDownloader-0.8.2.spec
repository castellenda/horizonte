# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_all
from PyInstaller.utils.hooks import copy_metadata

datas = [('E:/Automações/Horizonte Downloader/Projeto-Atual/assets/horizonte.ico', 'assets'), ('E:/Automações/Horizonte Downloader/Projeto-Atual/models', 'models'), ('E:/Automações/Horizonte Downloader/Projeto-Atual/THIRD-PARTY.md', '.')]
binaries = [('E:/Automações/Horizonte Downloader/Projeto-Atual/gpu-runtime/*.dll', 'gpu-runtime'), ('E:/Automações/Horizonte Downloader/Projeto-Atual/bin/node.exe', 'bin'), ('E:/Automações/Horizonte Downloader/Projeto-Atual/bin/ffmpeg.exe', 'bin'), ('E:/Automações/Horizonte Downloader/Projeto-Atual/bin/ffprobe.exe', 'bin')]
datas.append((str(Path(SPECPATH)/'translations'), 'translations'))
hiddenimports = []
datas += copy_metadata('faster-whisper')
datas += copy_metadata('ctranslate2')
datas += copy_metadata('PySide6-Essentials')
datas += copy_metadata('certifi')
datas += copy_metadata('cffi')
datas += copy_metadata('curl_cffi')
tmp_ret = collect_all('yt_dlp')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('curl_cffi')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('cffi')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('yt_dlp_ejs')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('faster_whisper')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('ctranslate2')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('av')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('onnxruntime')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('tokenizers')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['E:/Automações/Horizonte Downloader/Projeto-Atual/main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='HorizonteDownloader-0.8.2',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version='E:/Automações/Horizonte Downloader/Projeto-Atual/installer/version_info.txt',
    icon=['E:/Automações/Horizonte Downloader/Projeto-Atual/assets/horizonte.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='HorizonteDownloader-0.8.2',
)
