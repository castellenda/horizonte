"""Build only the pinned LGPL FFmpeg ABI used by the advanced runtime."""
from pathlib import Path
import hashlib,tarfile,subprocess,json
R=Path(__file__).resolve().parents[4]
archive=R/'builds/third-party-sources/ffmpeg-7/ffmpeg-7.1.5.tar.xz'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='de668509caf9e35e3cd162473441fdb29538c6d96ed080292b3cf9e6fc5d558f'
b=R/'builds/ffmpeg7-lgpl';b.mkdir(exist_ok=True);source=b/'ffmpeg-7.1.5'
if not source.exists():
 with tarfile.open(archive) as t:t.extractall(b,filter='data')
args=['./configure','--prefix='+str(b/'install'),'--install-name-dir=@loader_path','--enable-shared','--disable-static','--enable-pic','--disable-debug','--disable-doc','--disable-programs','--disable-gpl','--disable-nonfree','--disable-autodetect','--arch=arm64','--target-os=darwin','--cc=/usr/bin/clang','--extra-cflags=-arch arm64 -mmacosx-version-min=27.0','--extra-ldflags=-arch arm64 -mmacosx-version-min=27.0']
for command,name in [(args,'configure'),(['make','-j8'],'make'),(['make','install'],'install')]:
 with (b/(name+'.log')).open('w') as log:subprocess.run(command,cwd=source,stdout=log,stderr=subprocess.STDOUT,check=True)
assert 'License: LGPL version 2.1 or later' in (b/'configure.log').read_text()
