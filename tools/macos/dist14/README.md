# Distribution base for macOS 14+ (Horizon Downloader v1.0.1)

The v1.0 bundle required macOS 27.0.1: its Python, FFmpeg (and ~30 Homebrew libraries) and launchers
were built for the build machine. These scripts produce a base that runs on macOS 14 (Sonoma) or newer,
Apple Silicon only, without Homebrew at run time. Everything is built inside `builds/dist14/`.

1. `fetch.sh` — official sources/binaries (python.org 3.12.10 framework, nodejs.org 24.22.1, FFmpeg 9.0.2,
   x264, LAME, Opus, Ogg/Vorbis, dav1d, OpenSSL) + build-only tools (meson/ninja/pkgconf/cmake in a venv).
2. `build_ffmpeg.sh` — static FFmpeg/FFprobe 9.0.2 (GPL, separate processes, as in v1.0) with exactly the
   encoders/decoders the app uses (x264 for clips, LAME/Opus/Vorbis/AAC audio, dav1d for AV1 checks, OpenSSL
   for https), and the LGPL FFmpeg 7.1.5 shared libraries for the advanced engine — all `-mmacosx-version-min=14.0`.
3. `build_python.sh` — the python.org framework (macOS 10.13+) and the three runtimes installed from wheels
   resolved for `macosx_14_0_arm64` (PySide6 6.9.3: 6.10+ wheels require macOS 15/26 despite their tags).
4. `tools/macos/build_bundle.py` with `HORIZONTE_DIST=builds/dist14`, then `audit_bundle.py`: no native file may
   require more than macOS 14.0.
