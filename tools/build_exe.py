"""Package the application; isolate CPython 3.10.0/1 dis compatibility fix here.



CPython issue: https://github.com/python/cpython/issues/89918

No installed Python or dependency files are modified.

"""

import dis

import os

import shutil

import sys

from pathlib import Path





def fix_old_disassembler():

    if sys.version_info[:3] not in ((3, 10, 0), (3, 10, 1)):

        return



    def unpack(code):

        extended_arg = 0

        for offset in range(0, len(code), 2):

            opcode = code[offset]

            if opcode >= dis.HAVE_ARGUMENT:

                argument = code[offset + 1] | extended_arg

                extended_arg = argument << 8 if opcode == dis.EXTENDED_ARG else 0

            else:

                argument = None

                extended_arg = 0

            yield offset, opcode, argument



    dis._unpack_opargs = unpack





def build():

    if sys.version_info < (3, 12):

        raise RuntimeError('A versão 0.4 exige Python 3.12 ou superior para compilar.')

    fix_old_disassembler()

    # Build from this interpreter and Windows runtime directories only. Unrelated

    # tools on PATH (e.g. Poppler) may ship incompatible DLLs with identical names.

    windows_directory = Path(os.environ.get('SystemRoot', 'C:/Windows'))

    os.environ['PATH'] = os.pathsep.join(str(path) for path in (

        Path(sys.executable).parent, Path(sys.base_prefix), Path(sys.base_prefix) / 'DLLs',

        windows_directory / 'System32', windows_directory, windows_directory / 'System32' / 'Wbem'))

    from PyInstaller.__main__ import run

    root = Path(__file__).resolve().parent.parent

    installer = '--installer' in sys.argv

    staging = root / ('build-installer' if installer else 'build-distribution')

    if installer:

        from make_icon import generate

        generate()

    run(['--noconfirm', '--clean', '--onedir', '--windowed', '--name', 'HorizonteDownloader-0.8.1',

         '--distpath', str(staging), '--workpath', str(root / 'build'), '--specpath', str(root),

         '--icon', str(root / 'assets' / 'horizonte.ico'),

         '--version-file', str(root / 'installer' / 'version_info.txt'),

         '--add-data', str(root / 'assets' / 'horizonte.ico') + ';assets',

         '--add-data', str(root / 'translations') + ';translations', '--collect-all', 'yt_dlp', '--collect-all', 'curl_cffi',

         '--collect-all', 'cffi', '--collect-all', 'yt_dlp_ejs',
         '--collect-all', 'faster_whisper', '--collect-all', 'ctranslate2',
         '--collect-all', 'av', '--collect-all', 'onnxruntime', '--collect-all', 'tokenizers',
         '--copy-metadata', 'faster-whisper', '--copy-metadata', 'ctranslate2',
         '--add-data', str(root / 'models') + ';models',
         '--add-binary', str(root / 'gpu-runtime' / '*.dll') + ';gpu-runtime',

         '--copy-metadata', 'PySide6-Essentials', '--copy-metadata', 'certifi',

         '--copy-metadata', 'cffi', '--copy-metadata', 'curl_cffi',

         '--add-binary', str(root / 'bin' / 'node.exe') + ';bin', '--add-binary', str(root / 'bin' / 'ffmpeg.exe') + ';bin',

         '--add-binary', str(root / 'bin' / 'ffprobe.exe') + ';bin', '--add-data',

         str(root / 'THIRD-PARTY.md') + ';.', str(root / 'main.py')])

    from packaging_runtime import deduplicate_gpu
    deduplicate_gpu(staging / 'HorizonteDownloader-0.8.1')

    # Copy compiled files from staging. Never let COLLECT recursively remove a

    # live distribution directory containing user settings or downloaded media.

    output = root / 'dist' / 'HorizonteDownloader-0.8.1-r2'

    shutil.copytree(staging / 'HorizonteDownloader-0.8.1', output, dirs_exist_ok=True)

    shutil.copy2(root / 'THIRD-PARTY.md', output / 'THIRD-PARTY.md')

    if (root / 'third-party').exists():

        shutil.copytree(root / 'third-party', output / 'third-party', dirs_exist_ok=True)

    print('Executable distribution: ' + str(output))





if __name__ == '__main__': build()

