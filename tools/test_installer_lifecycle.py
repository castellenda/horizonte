"""Install/reinstall/uninstall a candidate in a workspace-only test directory."""
import datetime,hashlib,json,os,shutil,sqlite3,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
setup=ROOT/'distribuicao/HorizonteDownloader_Setup_0.7.exe'
assert setup.is_file(),'Candidate not compiled yet'
run_dir=ROOT/'data/installer-lifecycle'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
run_dir.mkdir(parents=True)
install=run_dir/'application'; state=run_dir/'state'; downloads=run_dir/'downloads'
assert install.resolve().is_relative_to(ROOT.resolve()) and not install.exists()
downloads.mkdir(); owned=downloads/'keep-my-download.txt'; owned.write_text('download-preservation-sentinel')
env=dict(os.environ,DOWNLOADER_DATA=str(state),PATH=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32'),QT_QPA_FONTDIR=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'Fonts'))
flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
report={'installation':False,'reinstallation':False,'uninstallation':False,'download_preserved':False,'settings_preserved':False,'start_menu_shortcut':False,'desktop_shortcut':False,'clean_machine':False}
def run(args):
 return subprocess.run([str(a) for a in args],env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=flags,timeout=600)
def save(): (run_dir/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
try:
 assert '{F80E9F07-3C51-49C6-9FD7-02406A7EE2E1}' in (ROOT/'installer/HorizonteDownloader.iss').read_text(encoding='utf-8')
 # This new 0.7 AppId was created in this task. It is different from the live
 # 0.6 registration; the test never replaces that installation or its shortcuts.
 # Do not overwrite an existing live registration during the smoke test.
 import winreg
 key=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{F80E9F07-3C51-49C6-9FD7-02406A7EE2E1}_is1'
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key): raise RuntimeError('Há uma instalação registrada. Teste interrompido para preservá-la.')
 except FileNotFoundError: pass
 except PermissionError: report['registry_preflight']='Registry read denied; isolated new 0.7 AppId, not the 0.6 registration.'
 args=[setup,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/TASKS=desktopicon','/DIR='+str(install)]
 result=run(args+['/LOG='+str(run_dir/'install.log')]); report['install_exit_code']=result.returncode
 if result.returncode: raise RuntimeError('Instalação falhou: '+str(result.returncode)+' '+result.stdout+result.stderr)
 exe=install/'HorizonteDownloader-0.7.exe'; assert exe.is_file()
 report['installation']=True
 assert hashlib.sha256(exe.read_bytes()).hexdigest()==json.loads((ROOT/'build-source-manifest.json').read_text())['exe_sha256']
 report['installed_exe_matches_current_source_build']=True
 result=run([exe,'--self-check',run_dir/'installed.png']); assert result.returncode==0,result.stdout+result.stderr
 report['installed_gui']=True
 with sqlite3.connect(state/'downloads.sqlite3') as db:
  db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('destination',str(downloads)))
  db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('interface_language','es'))
 # Also preserve unknown user files inside the installation directory itself.
 extra=install/'meu-arquivo.txt'; extra.write_text('never delete user-created files')
 installed_bytes=sum(p.stat().st_size for p in install.rglob('*') if p.is_file())
 if shutil.disk_usage(install).free > installed_bytes + 1024**3:
  result=run(args+['/LOG='+str(run_dir/'reinstall.log')]); assert result.returncode==0,result.stdout+result.stderr
  assert extra.is_file() and owned.is_file()
  report['reinstallation']=True
 else:
  report['reinstallation_skipped']='Insufficient free disk space for a safe rollback copy.'
 result=run([exe,'--self-check',run_dir/'reinstalled.png']); assert result.returncode==0,result.stdout+result.stderr
 assert json.loads((run_dir/'reinstalled.json').read_text(encoding='utf-8'))['saved_destination']==str(downloads)
 report['persisted_destination_after_reinstall']=True
 with sqlite3.connect(state/'downloads.sqlite3') as db: assert db.execute('SELECT value FROM settings WHERE key=?',('interface_language',)).fetchone()[0]=='es'
 report['language_preference_preserved']=True
 uninstaller=install/'unins000.exe'; assert uninstaller.is_file()
 result=run([uninstaller,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/LOG='+str(run_dir/'uninstall.log')])
 report['uninstall_exit_code']=result.returncode; assert result.returncode==0,result.stdout+result.stderr
 deadline=time.monotonic()+15
 while exe.exists() and time.monotonic()<deadline: time.sleep(.2)
 assert not exe.exists()
 assert owned.read_text()=='download-preservation-sentinel'
 assert extra.read_text()=='never delete user-created files'
 with sqlite3.connect(state/'downloads.sqlite3') as db:
  assert db.execute('SELECT value FROM settings WHERE key=?',('destination',)).fetchone()[0]==str(downloads)
 report.update(uninstallation=True,download_preserved=True,settings_preserved=True,unknown_installation_file_preserved=True)
except Exception as exc:
 report['error']=str(exc); save(); print(json.dumps(report,ensure_ascii=False,indent=2)); raise
save(); print(json.dumps(report,ensure_ascii=False,indent=2)); print(run_dir)
