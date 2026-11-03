"""Immutable bundle bootstrap. No personal tokens, developer paths or global tools."""
import sys,os,runpy,traceback,datetime
from pathlib import Path
exe=Path(sys.executable).resolve();contents=exe.parent.parent;resources=contents/'Resources';app=resources/'app'
role='advanced' if exe.name=='Horizon-Advanced' else 'mlx' if exe.name=='Horizon-MLX' else 'main'
packages=resources/'runtime'/('site-'+role)
sys.path.insert(0,str(packages));sys.path.insert(0,str(app))
import site
site.addsitedir(str(packages))
sys.dont_write_bytecode=True;sys._MEIPASS=str(app)
if role=='main':sys.frozen=True
os.environ.update(PATH=str(app/'bin')+':/usr/bin:/bin:/usr/sbin:/sbin',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONUNBUFFERED='1')
for key in ['PYTHONPATH','PYTHONHOME','HORIZONTE_MLX_PYTHON','HORIZONTE_MLX_MODEL']:os.environ.pop(key,None)
ca=resources/'runtime/site-main/certifi/cacert.pem'
for key in ['SSL_CERT_FILE','REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE']:os.environ[key]=str(ca)
os.environ['OPENSSL_CONF']=str(app/'openssl.cnf')
os.environ['QT_PLUGIN_PATH']=str(resources/'runtime/site-main/PySide6/Qt/plugins')
os.environ['QML2_IMPORT_PATH']=str(resources/'runtime/site-main/PySide6/Qt/qml')
state=Path(os.environ.get('DOWNLOADER_DATA',str(Path.home()/'Library/Application Support/Horizonte Downloader Candidates/v1.0.1-r6')))
os.environ['NUMBA_CACHE_DIR']=str(state/'runtime-cache/numba')
os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN','1');os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY','1')
args=sys.argv[1:]
while args and args[0] in ('-u','-B','-s','-S','-E','-P','-I'):args.pop(0)
gui=role=='main' and exe.name!='Horizon-NativeHost' and (not args or args[0] in ('--background','--companion-assistant'))
if gui:
 logs=Path.home()/'Library/Logs/Horizonte Downloader Candidates/v1.0.1-r6';logs.mkdir(parents=True,exist_ok=True)
 log=(logs/'application.log').open('a',encoding='utf-8',buffering=1)
 os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);sys.stdout=log;sys.stderr=log
 print('\nHorizon Downloader macOS v1.0.1-r6 experimental start',datetime.datetime.now().isoformat(),flush=True)
try:
 if args and args[0]=='--multiprocessing-fork':
  from multiprocessing.spawn import spawn_main
  values={key:(None if value=='None' else int(value)) for key,value in (arg.split('=',1) for arg in args[1:])}
  spawn_main(**values);raise SystemExit(0)
 if exe.name=='Horizon-NativeHost':
  from companion.native_host import main
  raise SystemExit(main())
 if args and args[0]=='-c':
  sys.argv=['-c']+args[2:];exec(compile(args[1],'<command>','exec'),{'__name__':'__main__'});raise SystemExit(0)
 if args and args[0]=='-m':
  sys.argv=[args[1]]+args[2:];runpy.run_module(args[1],run_name='__main__',alter_sys=True);raise SystemExit(0)
 if args and args[0].endswith(('.py','.pyc')):
  sys.argv=args;runpy.run_path(args[0],run_name='__main__');raise SystemExit(0)
 if args and args[0] not in ('--worker','--transcribe-worker','--cut-worker','--native-host','--background','--companion-assistant'):raise ValueError('Unknown application arguments')
 sys.argv=[str(exe)]+args
 runpy.run_path(str(app/'entry/production.pyc'),run_name='__main__')
except SystemExit:raise
except BaseException:
 traceback.print_exc()
 if gui:
  try:
   from PySide6.QtWidgets import QApplication,QMessageBox
   qt=QApplication.instance() or QApplication([])
   QMessageBox.critical(None,'Horizon Downloader','Não foi possível iniciar. Consulte ~/Library/Logs/Horizonte Downloader/application.log.')
  except BaseException:pass
 raise SystemExit(1)
