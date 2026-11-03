# step: ffmpeg
# Static FFmpeg 9.0.2 programs + LGPL FFmpeg 7.1.5 libraries for macOS 14+ (arm64). Inputs from fetch.sh.
set -euo pipefail
B=$PWD/builds/dist14; P=$B/deps; W=$B/work; mkdir -p $P $W
export PATH=$B/tools/bin:/usr/bin:/bin:/usr/sbin:/sbin MACOSX_DEPLOYMENT_TARGET=14.0
ln -sf pkgconf $B/tools/bin/pkg-config
export CC=clang CXX=clang++ CFLAGS="-arch arm64 -mmacosx-version-min=14.0 -O2" CXXFLAGS="-arch arm64 -mmacosx-version-min=14.0 -O2" LDFLAGS="-arch arm64 -mmacosx-version-min=14.0"
export PKG_CONFIG_PATH=$P/lib/pkgconfig PKG_CONFIG_LIBDIR=$P/lib/pkgconfig
J=$(sysctl -n hw.ncpu)
have(){ [ -f "$P/.done-$1" ] && echo "== $1 (already built)"; }
mark(){ touch "$P/.done-$1"; }
unpack(){ rm -rf "$W/$2"; mkdir -p "$W/$2"; tar -xf "$B/downloads/$1" -C "$W/$2" --strip-components 1; cd "$W/$2"; }
have openssl || { echo "== openssl"; unpack openssl-3.5.4.tar.gz openssl
./Configure darwin64-arm64-cc no-shared no-tests no-docs no-apps --prefix=$P --libdir=lib -mmacosx-version-min=14.0 >/dev/null; make -j$J >/dev/null; make install_sw >/dev/null
mark openssl; }
have x264 || { echo "== x264"; unpack x264-stable.tar.bz2 x264
./configure --prefix=$P --enable-static --disable-cli --enable-pic --extra-cflags="$CFLAGS" --extra-ldflags="$LDFLAGS" >/dev/null; make -j$J >/dev/null; make install >/dev/null
mark x264; }
have lame || { echo "== lame"; unpack lame-3.100.tar.gz lame
./configure --prefix=$P --disable-shared --enable-static --disable-frontend --disable-dependency-tracking >/dev/null; make -j$J >/dev/null; make install >/dev/null
mark lame; }
have ogg || { echo "== ogg"; unpack libogg-1.3.6.tar.xz ogg
./configure --prefix=$P --disable-shared --enable-static --disable-dependency-tracking >/dev/null; make -j$J >/dev/null; make install >/dev/null
mark ogg; }
have vorbis || { echo "== vorbis"; unpack libvorbis-1.3.7.tar.xz vorbis
sed -i '' 's/-force_cpusubtype_ALL//g' configure; ./configure --prefix=$P --disable-shared --enable-static --disable-dependency-tracking --disable-oggtest >/dev/null; make -j$J >/dev/null; make install >/dev/null
mark vorbis; }
have opus || { echo "== opus"; unpack opus-1.5.2.tar.gz opus
./configure --prefix=$P --disable-shared --enable-static --disable-doc --disable-extra-programs --disable-dependency-tracking >/dev/null; make -j$J >/dev/null; make install >/dev/null
mark opus; }
have dav1d || { echo "== dav1d"; unpack dav1d.tar.bz2 dav1d
meson setup build --prefix=$P --libdir=lib --default-library=static --buildtype=release -Denable_tools=false -Denable_tests=false >/dev/null; ninja -C build install >/dev/null
mark dav1d; }
echo "== ffmpeg 9.0.2 (static programs)"; unpack ffmpeg-9.0.2.tar.xz ffmpeg9
./configure --prefix=$B/ffmpeg9 --cc=clang --arch=arm64 --target-os=darwin --pkg-config=pkgconf --pkg-config-flags=--static \
  --enable-gpl --enable-version3 --disable-shared --enable-static --disable-ffplay --disable-doc --disable-debug \
  --disable-autodetect --enable-videotoolbox --enable-audiotoolbox --enable-zlib --enable-bzlib --enable-iconv --enable-neon \
  --enable-openssl --enable-libx264 --enable-libmp3lame --enable-libopus --enable-libvorbis --enable-libdav1d \
  --extra-cflags="$CFLAGS -I$P/include" --extra-ldflags="$LDFLAGS -L$P/lib" --extra-libs="-liconv -lz -lbz2" > $B/ffmpeg9-configure.log 2>&1 || { tail -40 ffbuild/config.log; exit 1; }
make -j$J >/dev/null; make install >/dev/null
$B/ffmpeg9/bin/ffmpeg -hide_banner -version | head -1; otool -L $B/ffmpeg9/bin/ffmpeg | tail -n +2
for e in libx264 aac libmp3lame libopus libvorbis flac pcm_s16le; do $B/ffmpeg9/bin/ffmpeg -hide_banner -h encoder=$e >/dev/null 2>&1 && echo "enc ok $e" || echo "ENC MISSING $e"; done
for d in libdav1d h264 hevc vp9 vp8 aac opus; do $B/ffmpeg9/bin/ffmpeg -hide_banner -h decoder=$d >/dev/null 2>&1 && echo "dec ok $d" || echo "DEC MISSING $d"; done
$B/ffmpeg9/bin/ffmpeg -hide_banner -protocols 2>/dev/null | grep -wq https && echo "https ok"
echo "== ffmpeg 7.1.5 LGPL (shared, advanced engine)"; rm -rf $W/ffmpeg7; mkdir -p $W/ffmpeg7; tar -xf builds/third-party-sources/ffmpeg-7/ffmpeg-7.1.5.tar.xz -C $W/ffmpeg7 --strip-components 1 2>/dev/null || tar -xf $B/../third-party-sources/ffmpeg-7/ffmpeg-7.1.5.tar.xz -C $W/ffmpeg7 --strip-components 1
cd $W/ffmpeg7
./configure --prefix=$B/ffmpeg7-lgpl --install-name-dir=@loader_path --enable-shared --disable-static --enable-pic --disable-debug --disable-doc --disable-programs --disable-gpl --disable-nonfree --disable-autodetect --arch=arm64 --target-os=darwin --cc=/usr/bin/clang --extra-cflags="-arch arm64 -mmacosx-version-min=14.0" --extra-ldflags="-arch arm64 -mmacosx-version-min=14.0" > $B/ffmpeg7-configure.log 2>&1
grep -q 'License: LGPL version 2.1 or later' $B/ffmpeg7-configure.log && echo "lgpl ok"
make -j$J >/dev/null; make install >/dev/null; ls $B/ffmpeg7-lgpl/lib/*.dylib | head -20
for f in $B/ffmpeg9/bin/ffmpeg $B/ffmpeg9/bin/ffprobe $B/ffmpeg7-lgpl/lib/libavcodec.61.dylib; do echo "$f: $(otool -l $f | awk '/minos/{print $2}' | sort -u | tr '\n' ' ')"; done
echo FFMPEG_DONE
