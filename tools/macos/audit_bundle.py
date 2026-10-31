from pathlib import Path
import subprocess,json,re,hashlib,plistlib,time
R=Path(__import__('os').environ.get('HORIZONTE_PROJECT_ROOT',str(Path(__file__).resolve().parents[4]))).resolve();A=Path(__import__('os').environ.get('HORIZONTE_APP_BUNDLE','/Applications/Horizon Downloader.app'));report={'ok':False,'app':str(A),'native':[],'errors':[],'symlinks':0};deps={};magic={b'\xcf\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca',b'\xca\xfe\xba\xbf'}
for p in A.rglob('*'):
 if p.is_symlink():
  report['symlinks']+=1
  if not p.exists() or not p.resolve().is_relative_to(A):report['errors'].append('symlink:'+str(p.relative_to(A)))
  continue
 if not p.is_file():continue
 with p.open('rb') as f:m=f.read(4)
 if m not in magic:continue
 arch=subprocess.check_output(['/usr/bin/lipo','-archs',str(p)],text=True).strip();ls=subprocess.check_output(['/usr/bin/otool','-L',str(p)],text=True);lc=subprocess.check_output(['/usr/bin/otool','-l',str(p)],text=True);rel=str(p.relative_to(A));versions=re.findall(r'\bminos (\S+)',lc)+re.findall(r'\bversion (\d+\.\d+\.\d+)\n\s+sdk',lc)
 if arch!='arm64':report['errors'].append('architecture:'+rel+':'+arch)
 references=[line.strip().split(' (compatibility')[0] for line in ls.splitlines()[1:]];linked=[]
 for d in references:
  if d.startswith(('/System/Library/','/usr/lib/')):continue
  if d.startswith('@loader_path/'):
   target=(p.parent/d[len('@loader_path/'):]).resolve()
   # LC_ID_DYLIB may be a relative basename rather than a filesystem reference.
   if target==p.resolve():continue
   if not target.exists():report['errors'].append('missing:'+rel+':'+d)
   elif not target.is_relative_to(A):report['errors'].append('outside:'+rel+':'+d)
   else:linked.append(str(target.relative_to(A)))
  elif d.startswith('@executable_path/'):
   target=(A/'Contents/MacOS'/d[len('@executable_path/'):]).resolve()
   if not target.exists():report['errors'].append('missing:'+rel+':'+d)
   else:linked.append(str(target.relative_to(A)))
  else:report['errors'].append('unresolved:'+rel+':'+d)
 deps[rel]=linked;report['native'].append(dict(path=rel,architecture=arch,min_os=versions))
# Confirm no GPL FFmpeg executable-library graph is linked into Python/Qt/ASR.
roots=[n for n in deps if n.endswith('.so') or '.framework/' in n];visited=set();todo=list(roots)
while todo:
 n=todo.pop()
 if n in visited:continue
 visited.add(n);todo.extend(deps.get(n,[]))
gpl9='Contents/Frameworks/vendor/9aa1aa8f3f/libavutil.61.1.102.dylib';report['gpl_cli_avutil_loaded_in_python_or_qt']=gpl9 in visited
if gpl9 in visited:report['errors'].append('GPL FFmpeg linked into Python/Qt')
report['max_min_os']=max((v for n in report['native'] for v in n['min_os']),key=lambda s:tuple(map(int,s.split('.'))));report['min_info']=plistlib.loads((A/'Contents/Info.plist').read_bytes())['LSMinimumSystemVersion'];report['native_count']=len(report['native']);report['signature']=subprocess.run(['/usr/bin/codesign','--verify','--deep','--strict',str(A)],capture_output=True,text=True).returncode;report['ok']=not report['errors'] and report['signature']==0
(R/'logs/ENVIRONMENT_NATIVE_AUDIT.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='native'},indent=2))
