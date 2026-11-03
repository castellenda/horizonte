"""After tools/macos/release_resources.py: make Licenses/ describe the v1.0.1 (macOS 14) base and ship the
corresponding sources and build recipes of everything compiled for it. Re-signs the bundle (ad hoc)."""
import os, re, shutil, subprocess
from pathlib import Path
R = Path(os.environ['HORIZONTE_PROJECT_ROOT']); A = Path(os.environ['HORIZONTE_APP_BUNDLE']); B = R / 'builds/dist14'
assert A.resolve().is_relative_to((R / 'builds').resolve()), 'only a build output may be changed'
L = A / 'Contents/Resources/Licenses'; S = L / 'ThirdPartySources'; T = Path(__file__).resolve().parent
dist = S / 'macos14-base'; dist.mkdir(parents=True, exist_ok=True)
for archive in sorted((B / 'downloads').iterdir()):
    if archive.suffix in ('.xz', '.gz', '.bz2') and not archive.name.startswith(('node-', 'python-')):
        shutil.copy2(archive, dist / archive.name)       # FFmpeg 9.0.2, x264, LAME, Opus, Ogg, Vorbis, dav1d, OpenSSL
shutil.copy2(B / 'SOURCES.sha256', dist / 'SOURCES.sha256')
for name in ('fetch.sh', 'build_ffmpeg.sh', 'build_python.sh', 'README.md'):
    shutil.copy2(T / name, dist / name)
clean = lambda text: text.replace(str(R), '<PROJECT_ROOT>')
(dist / 'ffmpeg9-configure.txt').write_text(clean((B / 'ffmpeg9-configure.log').read_text(errors='replace')))
custom = S / 'ffmpeg-7-lgpl-build'; custom.mkdir(exist_ok=True)   # replace the v1.0 (macOS 27) recipe
shutil.copy2(B / 'work/ffmpeg7/ffbuild/config.mak', custom / 'config.mak')
(custom / 'configure-summary.txt').write_text((B / 'ffmpeg7-configure.log').read_text(errors='replace'))
(custom / 'BUILD.sh').write_text('# Run from the verified FFmpeg 7.1.5 source archive included in ../ffmpeg-7 (macOS 14 deployment target).\n'
    './configure --prefix="$PWD/../install" --install-name-dir=@loader_path --enable-shared --disable-static --enable-pic --disable-debug '
    '--disable-doc --disable-programs --disable-gpl --disable-nonfree --disable-autodetect --arch=arm64 --target-os=darwin --cc=/usr/bin/clang '
    '--extra-cflags="-arch arm64 -mmacosx-version-min=14.0" --extra-ldflags="-arch arm64 -mmacosx-version-min=14.0"\nmake -j8\nmake install\n')
for p in custom.iterdir():
    if p.is_file():p.write_text(clean(p.read_text(errors='replace')).replace(str(B / 'work/ffmpeg7'), '<BUILD_ROOT>'))
readme = L / 'README.md'; text = readme.read_text()
text = text.replace('Horizon Downloader macOS v1.0', 'Horizon Downloader macOS v1.0.1')
text = re.sub(r', inclusão da SDL3 carregada dinamicamente', '', text)
text += ('\n\n## Base macOS 14 (v1.0.1)\n\nPython (python.org 3.12.10), Node.js (nodejs.org 24.22.1) e as bibliotecas Python vêm das distribuições oficiais. '
         'FFmpeg/FFprobe 9.0.2 foram compilados para este pacote como programas estáticos (GPL v3, executados em processos separados) com x264, LAME, '
         'Opus, Ogg/Vorbis, dav1d e OpenSSL; fontes, somas SHA-256, configuração e receitas em ThirdPartySources/macos14-base. '
         'FFmpeg 7.1.5 LGPL foi recompilado com alvo macOS 14 (ThirdPartySources/ffmpeg-7-lgpl-build).\n')
readme.write_text(text)
subprocess.run(['/usr/bin/codesign', '--force', '--sign', '-', '--timestamp=none', str(A)], capture_output=True, check=True)
subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(A)], capture_output=True, check=True)
print('v1.0.1 license resources ready:', sorted(p.name for p in dist.iterdir()))
