# fetch (part of base)
set -u; cd builds/dist14; mkdir -p downloads; cd downloads
get(){ name=$1; shift; [ -s "$name" ] && { echo "have $name"; return 0; }
  for u in "$@"; do echo "try $u"; curl -fL --retry 3 --connect-timeout 20 -o "$name.part" "$u" && mv "$name.part" "$name" && { echo "got $name"; return 0; }; done
  rm -f "$name.part"; echo "FAILED $name"; FAIL=1; return 1; }
get python-3.12.10-macos11.pkg https://www.python.org/ftp/python/3.12.10/python-3.12.10-macos11.pkg
get node-v24.22.1-darwin-arm64.tar.gz https://nodejs.org/dist/v24.22.1/node-v24.22.1-darwin-arm64.tar.gz
get node-SHASUMS256.txt https://nodejs.org/dist/v24.22.1/SHASUMS256.txt
get ffmpeg-9.0.2.tar.xz https://ffmpeg.org/releases/ffmpeg-9.0.2.tar.xz
get x264-stable.tar.bz2 https://code.videolan.org/videolan/x264/-/archive/stable/x264-stable.tar.bz2
get lame-3.100.tar.gz https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz https://sourceforge.net/projects/lame/files/lame/3.100/lame-3.100.tar.gz/download
get opus-1.5.2.tar.gz https://downloads.xiph.org/releases/opus/opus-1.5.2.tar.gz https://github.com/xiph/opus/releases/download/v1.5.2/opus-1.5.2.tar.gz
get libogg-1.3.6.tar.xz https://downloads.xiph.org/releases/ogg/libogg-1.3.6.tar.xz https://github.com/xiph/ogg/releases/download/v1.3.6/libogg-1.3.6.tar.xz
get libvorbis-1.3.7.tar.xz https://downloads.xiph.org/releases/vorbis/libvorbis-1.3.7.tar.xz https://github.com/xiph/vorbis/releases/download/v1.3.7/libvorbis-1.3.7.tar.xz
get dav1d.tar.bz2 https://code.videolan.org/videolan/dav1d/-/archive/1.5.1/dav1d-1.5.1.tar.bz2 https://downloads.videolan.org/pub/videolan/dav1d/1.5.1/dav1d-1.5.1.tar.xz
get openssl-3.5.4.tar.gz https://github.com/openssl/openssl/releases/download/openssl-3.5.4/openssl-3.5.4.tar.gz https://www.openssl.org/source/openssl-3.5.4.tar.gz
echo "== node checksum"; grep " node-v24.22.1-darwin-arm64.tar.gz" node-SHASUMS256.txt; shasum -a 256 node-v24.22.1-darwin-arm64.tar.gz
echo "== sha256"; shasum -a 256 *.pkg *.tar.* | tee ../SOURCES.sha256
cd ..; echo "== build tools venv"; /opt/homebrew/opt/python@3.12/bin/python3.12 -m venv tools && tools/bin/pip install --quiet --upgrade pip && tools/bin/pip install --quiet meson ninja pkgconf cmake && ls tools/bin | tr '\n' ' '
echo; pkgutil --check-signature downloads/python-3.12.10-macos11.pkg | head -4
[ "${FAIL:-0}" = 0 ] || { echo "FETCH FAILED"; exit 1; }
echo FETCH_DONE
