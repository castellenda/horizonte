"""Native ARM64 CPython application bundle. Stdlib-only reproducible assembler."""
from pathlib import Path
import os,sys,shutil,subprocess,json,plistlib,py_compile,hashlib,stat,re,time
from functools import lru_cache
SOURCE=Path(__file__).resolve().parents[2]
ROOT=Path(os.environ.get('HORIZONTE_PROJECT_ROOT',str(SOURCE.parents[1]))).resolve()
HERE=Path(__file__).resolve().parent
APP=Path(os.environ.get('HORIZONTE_APP_BUNDLE',str(ROOT/'builds'/os.environ.get('HORIZONTE_BUILD_CANDIDATE','Horizon-managed-build')/'Horizon Downloader.app')))
if not any(APP.resolve().is_relative_to((ROOT/p).resolve()) for p in ['builds','candidates']):raise ValueError('Build output must remain inside project builds/candidates')
sys.path.insert(0,str(HERE))
from manage_environment import clone_file
C=APP/'Contents';RES=C/'Resources';PAYLOAD=RES/'app';RUNTIME=RES/'runtime';FW=C/'Frameworks'
# v1.0.1 (03/11): HORIZONTE_DIST=<dir> builds the distribution for macOS 14+ from the base made by
# tools/macos/dist14/*.sh (python.org framework, wheel runtimes, static FFmpeg, official Node) instead
# of the build machine's Homebrew, whose binaries require the build machine's macOS (27).
DIST=Path(os.environ['HORIZONTE_DIST']).resolve() if os.environ.get('HORIZONTE_DIST') else None
RELEASE=os.environ.get('HORIZONTE_RELEASE','1.0.1') if DIST else None
MIN_OS='14.0' if DIST else '27.0.1'
LGPL7=DIST/'ffmpeg7-lgpl/lib' if DIST else ROOT/'builds/ffmpeg7-lgpl/install/lib'
ORIGINAL=(DIST/'python/Python.framework' if DIST else Path('/opt/homebrew/opt/python@3.12/Frameworks/Python.framework')).resolve()
FRAMEWORK_INSTALL='/Library/Frameworks/Python.framework/'   # python.org install names
RUNTIMES=[(role,(DIST/'sites'/role) if DIST else env) for role,env in [('main',SOURCE/'.venv'),('mlx',SOURCE/'data/mlx-whisper/env'),('advanced',SOURCE/'data/diarization-095/env')]]
MAP={};MACHOS={};DEPENDENCIES={};EXTERNAL={}
MAGIC={b'\xcf\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca',b'\xca\xfe\xba\xbf'}
def run(args,**kw):return subprocess.check_output(list(map(str,args)),text=True,stderr=subprocess.STDOUT,**kw)
def is_macho(p):
 try:
  with p.open('rb') as f:return f.read(4) in MAGIC
 except (OSError,ValueError):return False
def copy(source,target):
 source=Path(source);target=Path(target);target.parent.mkdir(parents=True,exist_ok=True)

 if target.exists() or target.is_symlink():target.unlink()  # generated candidate output only
 clone_file(source,target);target.chmod(target.stat().st_mode|0o200);MAP.setdefault(str(source.resolve()),target)
 if is_macho(target):MACHOS[target]=source.resolve()
 return target
def tree(src,dest,ignore=None):
 src=Path(src);dest=Path(dest)
 for p in sorted(src.rglob('*')):
  rel=p.relative_to(src)
  if any(x in rel.parts for x in ['__pycache__','_CodeSignature','.cache','.git']):continue
  if ignore and ignore(rel):continue
  t=dest/rel
  if p.is_symlink():
   shared=[ROOT/'source/RC6-macos/models',ROOT/'source/RC6-macos/data/diarization-095/models']
   if p.is_dir() and any(p.resolve().is_relative_to(x) for x in shared):tree(p.resolve(),t,ignore);continue
   t.parent.mkdir(parents=True,exist_ok=True);t.symlink_to(os.readlink(p))
  elif p.is_file():copy(p,t)
  elif p.is_dir():t.mkdir(parents=True,exist_ok=True)
def code():
 for package in ['app','companion','entry','experiments/diarization095']:
  for p in sorted((SOURCE/package).glob('*.py')):
   if package=='app' and ('_check' in p.stem or p.stem.endswith('_check')):continue
   if package=='entry' and p.name!='production.py':continue
   if package=='companion' and p.stem in ['packaging','repair','host_check']:continue
   target=PAYLOAD/p.relative_to(SOURCE).with_suffix('.pyc');target.parent.mkdir(parents=True,exist_ok=True)
   py_compile.compile(str(p),cfile=str(target),dfile=p.relative_to(SOURCE).as_posix(),doraise=True)
 # c043: app/personality (a package of its own) with its message banks (JSON, read at run time)
 for p in sorted((SOURCE/'app/personality').rglob('*')) if (SOURCE/'app/personality').is_dir() else []:
  if '__pycache__' in p.parts or not p.is_file():continue
  target=PAYLOAD/p.relative_to(SOURCE);target.parent.mkdir(parents=True,exist_ok=True)
  if p.suffix=='.py':py_compile.compile(str(p),cfile=str(target.with_suffix('.pyc')),dfile=p.relative_to(SOURCE).as_posix(),doraise=True)
  elif p.suffix=='.json':shutil.copy2(p,target)
 (PAYLOAD/'experiments').mkdir(exist_ok=True);(PAYLOAD/'experiments/__init__.pyc').write_bytes(__import__('importlib.util',fromlist=['MAGIC_NUMBER']).MAGIC_NUMBER) if False else None
 boot=HERE/'bootstrap.py'
 if RELEASE:
  # The released app is not a candidate: v1.0 data/log folders and product name (checked strings).
  text=(SOURCE/'app/version.py').read_text()
  assert text.count('RELEASE = None')==1;release=PAYLOAD/'_release';release.mkdir(exist_ok=True)
  (release/'version.py').write_text(text.replace('RELEASE = None',"RELEASE = '"+RELEASE+"'"))
  py_compile.compile(str(release/'version.py'),cfile=str(PAYLOAD/'app/version.pyc'),dfile='app/version.py',doraise=True)
  text=boot.read_text()
  for old,new in [('Horizonte Downloader Candidates/v1.0.5','Horizonte Downloader'),('Horizon Downloader macOS v1.0.5 experimental start','Horizon Downloader macOS v'+RELEASE+' start')]:
   assert old in text,old;text=text.replace(old,new)
  (release/'bootstrap.py').write_text(text);boot=release/'bootstrap.py'
 py_compile.compile(str(boot),cfile=str(RES/'bootstrap.pyc'),dfile='bootstrap.py',doraise=True)
 if RELEASE:shutil.rmtree(PAYLOAD/'_release')
qt_modules={'QtCore','QtGui','QtWidgets','QtNetwork','QtSvg','QtMultimedia','QtMultimediaWidgets','QtOpenGL','QtOpenGLWidgets','QtTest'}
qt_frameworks={'QtCore.framework','QtGui.framework','QtWidgets.framework','QtNetwork.framework','QtSvg.framework','QtMultimedia.framework','QtOpenGL.framework','QtDBus.framework','QtTest.framework'}
def ignore_main(rel):
 if rel.parts[0] in {'pip','setuptools','wheel','_distutils_hack','pkg_resources'} or rel.parts[0].startswith(('pip-','setuptools-','wheel-')):return True
 if rel.name in {'libqpdf.dylib','distutils-precedence.pth'}:return True
 if rel.parts[0]=='PySide6':
  if len(rel.parts)>1:
   n=rel.parts[1]
   if n.startswith('Qt') and '.abi3.so' in n and n.split('.')[0] not in qt_modules:return True
   if n in {'include','typesystems','glue','scripts','lupdate','lrelease','designer','assistant','qmlformat','qmllint','qmlls','qmlimportscanner','qsb','balsam','balsamui','rcc','uic'}:return True
  if rel.parts[1:3]==('Qt','lib') and len(rel.parts)>3 and rel.parts[3] not in qt_frameworks:return True
  if rel.parts[1:3]==('Qt','plugins') and len(rel.parts)>3 and rel.parts[3] not in {'platforms','imageformats','multimedia','audio','iconengines','platforminputcontexts','styles'}:return True
  if rel.parts[1:3] in [('Qt','qml'),('Qt','libexec'),('Qt','translations'),('Qt','resources'),('Qt','metatypes')]:return True
 return any(x in {'include','Headers','tests','test'} for x in rel.parts) or rel.name in {'direct_url.json','distutils-precedence.pth'} or rel.suffix=='.pyc'
@lru_cache(maxsize=None)
def deps(original):
 text=run(['/usr/bin/otool','-L','-arch','arm64',original]);ids=run(['/usr/bin/otool','-D','-arch','arm64',original]).splitlines()[1:];return [line.strip().split(' (compatibility')[0] for line in text.splitlines()[1:] if 'compatibility version' in line and line.strip().split(' (compatibility')[0] not in [x.strip() for x in ids]]
@lru_cache(maxsize=None)
def rpaths(original):
 text=run(['/usr/bin/otool','-l','-arch','arm64',original]);return re.findall(r'cmd LC_RPATH\n.*?\n\s*path (.*?) \(offset',text,re.S)
def expand(value,original):return value.replace('@loader_path',str(original.parent)).replace('@executable_path',str(ORIGINAL/'Versions/3.12/Resources/Python.app/Contents/MacOS'))
def resolve(dep,original):
 if 'libpython3.12' in dep:return ORIGINAL/'Versions/3.12/Python'
 if dep.startswith(('/System/','/usr/lib/')):return None
 if DIST and dep.startswith(FRAMEWORK_INSTALL):
  p=ORIGINAL/dep[len(FRAMEWORK_INSTALL):]
  if p.exists():return p.resolve()
 if dep.startswith('/'):
  p=Path(dep)
  if p.exists():return p.resolve()
 if dep.startswith('@loader_path'):
  p=Path(expand(dep,original))
  if p.exists():return p.resolve()
 if dep.startswith('@rpath/'):
  tail=dep[len('@rpath/'):]
  for ancestor in original.parents:
   if ancestor.name=='PySide6':
    candidate=ancestor/'Qt/lib'/tail
    if candidate.exists():return candidate.resolve()
  for base in rpaths(original)+[str(original.parent),str(original.parent/'Qt/lib'),str(original.parent.parent/'Qt/lib')]:
   p=Path(expand(base,original))/tail
   if p.exists():return p.resolve()
 if dep.startswith('@rpath/'):
  for ancestor in original.parents:
   if ancestor.name=='site-packages':
    for part in ['torch/lib','torchaudio/lib','torchcodec','mlx/lib']:
     candidate=ancestor/part/dep[len('@rpath/'):]
     if candidate.exists():return candidate.resolve()
  candidate=LGPL7/dep[len('@rpath/'):]  # Audited local LGPL build, never Homebrew GPL in-process.
  if candidate.exists():return candidate.resolve()
 if dep=='@rpath/libomp.dylib':
  for ancestor in original.parents:
   if ancestor.name=='site-packages':
    candidate=ancestor/'torch/lib/libomp.dylib'
    if candidate.exists():return candidate.resolve()
 raise RuntimeError('Unresolved dependency '+dep+' in '+str(original))
def external(source):
 if source.is_relative_to(APP):return source
 if str(source) in MAP:return MAP[str(source)]
 if DIST and source.is_relative_to(ORIGINAL):
  # python.org libraries (libssl/libcrypto...) keep their place inside the bundled framework.
  target=FW/'Python.framework'/source.relative_to(ORIGINAL);copy(source,target);EXTERNAL[str(source)]=str(target.relative_to(APP));return target
 # Qt frameworks keep their resource layout and version links.
 if '.framework' in str(source):
  parts=source.parts;idx=next(i for i,x in enumerate(parts) if x.endswith('.framework'))
  base=Path(*parts[:idx+1]);dest=RUNTIME/'site-main/PySide6/Qt/lib'/base.name
  if base.name=='Python.framework':raise RuntimeError('Unexpected Python framework mapping '+str(source))
  if not dest.exists():tree(base,dest,lambda rel:any(x in ['Headers'] for x in rel.parts))
  else:
   for member in base.rglob('*'):
    copied=dest/member.relative_to(base)
    if member.is_file() and not member.is_symlink() and copied.is_file():
     MAP.setdefault(str(member.resolve()),copied)
     if is_macho(copied):MACHOS[copied]=member.resolve()
  target=dest/source.relative_to(base)
  MAP[str(source)]=target;return target
 target=FW/'vendor'/hashlib.sha256(str(source.parent).encode()).hexdigest()[:10]/source.name
 copy(source,target);EXTERNAL[str(source)]=str(target.relative_to(APP))
 if source.name.startswith('libSDL2'):
  dynamic=Path('/opt/homebrew/opt/sdl3/lib/libSDL3.0.dylib').resolve();copy(dynamic,target.parent/'libSDL3.dylib');EXTERNAL[str(dynamic)]=str((target.parent/'libSDL3.dylib').relative_to(APP))
 return target

def relocate():
 handled=set()
 while True:
  pending=[p for p in MACHOS if p not in handled]
  if not pending:break
  for p in pending:
   if (p.parent.name=='torchcodec' and re.search(r'(core|custom_ops|pybind_ops)[456]\.',p.name)) or ('torchaudio' in p.parts and 'sox' in p.name) or ('torio' in p.parts and re.search(r'ffmpeg[456]\.',p.name)):
    p.unlink(missing_ok=True);del MACHOS[p];continue
   original=MACHOS[p];handled.add(p);p.chmod(p.stat().st_mode|0o200)
   arches=run(['/usr/bin/lipo','-archs',p]).strip().split()
   if 'arm64' not in arches:raise RuntimeError('No ARM64: '+str(p))
   if len(arches)>1:
    tmp=p.with_name(p.name+'.arm64');run(['/usr/bin/lipo',p,'-thin','arm64','-output',tmp]);tmp.replace(p)
   subprocess.run(['/usr/bin/codesign','--remove-signature',str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   for dep in deps(original):
    source=resolve(dep,original)
    if source is None:continue
    target=external(source)
    relative='@loader_path/'+os.path.relpath(target,p.parent)
    run(['/usr/bin/install_name_tool','-change',dep,relative,p]);DEPENDENCIES.setdefault(str(p.relative_to(APP)),[]).append(dict(original=dep,bundled=str(target.relative_to(APP))))
   if p.suffix in ('.dylib','.so') or '.framework/' in str(p):
    subprocess.run(['/usr/bin/install_name_tool','-id','@loader_path/'+p.name,str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   for path in rpaths(original):
    if path.startswith(('/opt/','/Users/')):subprocess.run(['/usr/bin/install_name_tool','-delete_rpath',path,str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 print('Relocated native objects:',len(handled),flush=True)
 return handled

def sign():
 for p in sorted(MACHOS,key=lambda p:len(p.parts),reverse=True):
  if p==C/'MacOS/Horizon Downloader':continue
  run(['/usr/bin/codesign','--force','--sign','-','--timestamp=none',p])
 frameworks=sorted([p for p in APP.rglob('*.framework') if p.is_dir()],key=lambda p:len(p.parts),reverse=True)
 for p in frameworks:run(['/usr/bin/codesign','--force','--sign','-','--timestamp=none',p])
 run(['/usr/bin/codesign','--force','--sign','-','--timestamp=none',APP]);print(run(['/usr/bin/codesign','--verify','--deep','--strict','--verbose=2',APP]),flush=True)

def build():
 if APP.exists():raise RuntimeError('Candidate output already exists; preserve and select a new candidate')
 for p in [C/'MacOS',RES,FW]:p.mkdir(parents=True,exist_ok=True)
 # CPython standard library + framework. No external interpreter or symlink is retained.
 version=FW/'Python.framework/Versions/3.12'
 copy(ORIGINAL/'Versions/3.12/Python',version/'Python')
 tree(ORIGINAL/'Versions/3.12/lib/python3.12',version/'lib/python3.12',lambda rel:rel.parts[0] in ['site-packages','test','ensurepip','idlelib','tkinter','turtledemo','config-3.12-darwin'] or rel.name.startswith('_tkinter'))
 copy(ORIGINAL/'Versions/3.12/Resources/Info.plist',version/'Resources/Info.plist')
 (FW/'Python.framework/Versions/Current').symlink_to('3.12');(FW/'Python.framework/Python').symlink_to('Versions/Current/Python');(FW/'Python.framework/Resources').symlink_to('Versions/Current/Resources')
 for role,env in RUNTIMES:
  print('Copy runtime',role,flush=True)
  tree(env/'lib/python3.12/site-packages',RUNTIME/('site-'+role),ignore_main if role=='main' else lambda rel:any(x in {'__pycache__','include','tests','test'} for x in rel.parts) or rel.parts[0] in {'pip','setuptools','wheel','_distutils_hack','pkg_resources'} or rel.parts[0].startswith(('pip-','setuptools-','wheel-')) or rel.name in {'direct_url.json','distutils-precedence.pth'} or rel.suffix=='.pyc')
 code();tree(SOURCE/'assets',PAYLOAD/'assets');tree(SOURCE/'translations',PAYLOAD/'translations',lambda rel:rel.suffix!='.qm');tree(SOURCE/'companion/extension',PAYLOAD/'companion/extension')
 tree(SOURCE/'models',PAYLOAD/'models',lambda rel:'.cache' in rel.parts)
 for model in ['alignment','community-1']:tree(SOURCE/'data/diarization-095/models'/model,PAYLOAD/'data/diarization-095/models'/model,lambda rel:'.cache' in rel.parts)
 tree(SOURCE/'data/diarization-095/cache/nltk',PAYLOAD/'data/diarization-095/cache/nltk')
 for name in ['ffmpeg','ffprobe']:copy((DIST/'ffmpeg9/bin' if DIST else Path('/opt/homebrew/opt/ffmpeg/bin'))/name,PAYLOAD/'bin'/name)
 if DIST:
  node=DIST/'work/node';node.mkdir(parents=True,exist_ok=True)
  run(['/usr/bin/tar','-xzf',DIST/'downloads/node-v24.22.1-darwin-arm64.tar.gz','-C',node,'--strip-components','1'])
  copy(node/'bin/node',PAYLOAD/'bin/node')
 else:copy('/opt/homebrew/opt/node@24/bin/node',PAYLOAD/'bin/node')
 if not (LGPL7/'libavutil.59.dylib').is_file():raise RuntimeError('Build the documented LGPL FFmpeg 7.1.5 first')
 for p in LGPL7.glob('*.dylib'):
  if p.is_file():copy(p,PAYLOAD/'lib/ffmpeg7'/p.name)
 (PAYLOAD/'openssl.cnf').write_text("# Use OpenSSL built-in defaults; no machine-specific configuration.\n")
 (PAYLOAD/'installation.json').write_text(json.dumps(dict(schema=1,data_namespace='Horizonte Downloader',distribution='Horizon Downloader macOS v'+(RELEASE or '1.0'))))
 (PAYLOAD/'advanced-runtime.json').write_text(json.dumps(dict(runtime_root='.',python='data/diarization-095/env/bin/python',asr_python='.venv/bin/python')))
 # Preserve the RC6 interpreter invocation contracts using in-bundle native launchers.
 for location,role in [('data/mlx-whisper/env/bin/python','Horizon-MLX'),('data/diarization-095/env/bin/python','Horizon-Advanced'),('.venv/bin/python','Horizon Downloader')]:
  p=PAYLOAD/location;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(os.path.relpath(C/'MacOS'/role,p.parent))
 main=C/'MacOS/Horizon Downloader'
 run(['/usr/bin/clang','-arch','arm64','-mmacosx-version-min='+MIN_OS,'-I'+str(ORIGINAL/'Versions/3.12/include/python3.12'),HERE/'launcher.c','-F'+str(FW),'-framework','Python','-Wl,-rpath,@executable_path/../Frameworks','-o',main])
 MACHOS[main]=main;MAP[str(main)]=main
 for name in ['Horizon-MLX','Horizon-Advanced','Horizon-NativeHost']:copy(main,C/'MacOS'/name);MACHOS[C/'MacOS'/name]=main
 iconset=ROOT/'builds/Horizon-v1.0-icon.iconset';iconset.mkdir(exist_ok=True)
 for size in [16,32,128,256,512]:
  # v1.0.3: from the 1024 px icon on Apple's grid (was the 256 px PNG upscaled, drawn edge to edge)
  for scale in [1,2]:run(['/usr/bin/sips','-z',size*scale,size*scale,SOURCE/'assets/horizonte-macos.png','--out',iconset/('icon_'+str(size)+'x'+str(size)+('@2x' if scale==2 else '')+'.png')])
 run(['/usr/bin/iconutil','-c','icns',iconset,'-o',RES/'Horizon.icns'])
 info=dict(CFBundleName='Horizon Downloader',CFBundleDisplayName='Horizon Downloader',CFBundleIdentifier='com.horizonte.downloader',CFBundleExecutable='Horizon Downloader',CFBundlePackageType='APPL',CFBundleShortVersionString=RELEASE or '1.0.0',CFBundleVersion=RELEASE or '1.0.0',CFBundleIconFile='Horizon',LSMinimumSystemVersion=MIN_OS,NSHighResolutionCapable=True,NSPrincipalClass='NSApplication',LSApplicationCategoryType='public.app-category.utilities',NSSupportsAutomaticGraphicsSwitching=True)
 (C/'Info.plist').write_bytes(plistlib.dumps(info));(C/'PkgInfo').write_bytes(b'APPL????')
 (ROOT/'logs'/('BUNDLE_MAP-'+APP.parent.name+'.json')).write_text(json.dumps({'map':{k:str(v) for k,v in MAP.items()},'machos':{str(k):str(v) for k,v in MACHOS.items()}},indent=2))
 objects=relocate()
 (ROOT/'logs/MACOS_V1_NATIVE_DEPENDENCIES.json').write_text(json.dumps(dict(external=EXTERNAL,dependencies=DEPENDENCIES),indent=2))
 # License files ship with each Python distribution; collect a searchable inventory.
 inventory=[]
 from email.parser import Parser
 for role in ['main','mlx','advanced']:
  for meta in (RUNTIME/('site-'+role)).glob('*.dist-info/METADATA'):
   m=Parser().parsestr(meta.read_text(errors='replace'));inventory.append(dict(runtime=role,name=m.get('Name'),version=m.get('Version'),license=m.get('License-Expression') or m.get('License'),url=m.get('Home-page')))
 licenses=RES/'Licenses';licenses.mkdir(exist_ok=True);(licenses/'PYTHON_DEPENDENCIES.json').write_text(json.dumps(inventory,indent=2))
 # Verify no runtime symlink escapes the .app.
 for p in APP.rglob('*'):
  if p.is_symlink() and not p.resolve().is_relative_to(APP):raise RuntimeError('External symlink '+str(p)+' -> '+str(p.resolve()))
 sign();print('BUILD',APP,flush=True)
def resume():
 mapping=json.loads((ROOT/'logs'/('BUNDLE_MAP-'+APP.parent.name+'.json')).read_text())
 MAP.update({k:Path(v) for k,v in mapping['map'].items()});MACHOS.update({Path(k):Path(v) for k,v in mapping['machos'].items()})
 code();relocate()
 (ROOT/'logs/MACOS_V1_NATIVE_DEPENDENCIES.json').write_text(json.dumps(dict(external=EXTERNAL,dependencies=DEPENDENCIES),indent=2))
 from email.parser import Parser
 inventory=[]
 for role in ['main','mlx','advanced']:
  for meta in (RUNTIME/('site-'+role)).glob('*.dist-info/METADATA'):
   m=Parser().parsestr(meta.read_text(errors='replace'));inventory.append(dict(runtime=role,name=m.get('Name'),version=m.get('Version'),license=m.get('License-Expression') or m.get('License'),url=m.get('Home-page')))
 licenses=RES/'Licenses';licenses.mkdir(exist_ok=True);(licenses/'PYTHON_DEPENDENCIES.json').write_text(json.dumps(inventory,indent=2))
 for p in APP.rglob('*'):
  if p.is_symlink() and not p.resolve().is_relative_to(APP):raise RuntimeError('External symlink '+str(p))
 sign();print('BUILD',APP,flush=True)
if __name__=='__main__':
 if '--resume' in sys.argv:resume()
 else:build()
