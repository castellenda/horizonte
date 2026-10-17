# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_all
from PyInstaller.utils.hooks import copy_metadata

datas = [('C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/assets/horizonte.ico', 'assets'), ('C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/models', 'models'), ('C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/THIRD-PARTY.md', '.')]
binaries = [('C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/gpu-runtime/*.dll', 'gpu-runtime'), ('C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/bin/node.exe', 'bin'), ('C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/bin/ffmpeg.exe', 'bin'), ('C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/bin/ffprobe.exe', 'bin')]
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
    ['C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/main.py'],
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
    name='HorizonteDownloader-0.8.1',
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
    version='C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/installer/version_info.txt',
    icon=['C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/assets/horizonte.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='HorizonteDownloader-0.8.1',
)
