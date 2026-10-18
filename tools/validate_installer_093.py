"""Real, isolated installer lifecycle with finally-restored own-host registrations.

No user queue is opened. Browsers use new profiles and owned loopback media.
QA AppId/shortcuts and installation directory are separate from normal installs.
"""
import hashlib,json,os,shutil,struct,subprocess,sys,time,uuid,winreg
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from companion.install import PREFIXES
from companion.protocol import HOST_NAME
from companion.identity import EXTENSION_ID
from app.paths import known_folder

BASE=ROOT/'data/installer-0.9.3'
INSTALL=BASE/'installed'
SETUP=ROOT/'distribuicao-0.9.3/HorizonteDownloader-Setup-0.9.3.exe'
EXPECTED=str(INSTALL/'companion'/f'{HOST_NAME}.json')
VIEWS=(winreg.KEY_WOW64_32KEY,winreg.KEY_WOW64_64KEY)

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def value(key,view):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_READ|view) as handle:return winreg.QueryValueEx(handle,'')
    except FileNotFoundError:return None

def write(key,view,data):
    if data is None:
        try:winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER,key,view,0)
        except FileNotFoundError:pass
    else:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_WRITE|view) as handle:winreg.SetValueEx(handle,'',0,data[1],data[0])

def setup(label):
    command=[str(SETUP),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/HORIZONTEQA=1','/TASKS=desktopicon','/DIR='+str(INSTALL),'/LOG='+str(BASE/(label+'.log'))]
    return subprocess.run(command,timeout=360,check=False).returncode

def userdata():
    path=known_folder('localappdata')/'Horizonte Downloader 0.9'
    return {p.name:sha(p) for p in path.glob('*') if p.is_file() and p.suffix in ('.json','.sqlite3','.db','-wal','-shm')}

def main():
    BASE.mkdir(parents=True,exist_ok=True)
    resume='--resume' in sys.argv
    if INSTALL.exists() and not resume:raise RuntimeError('Preserve previous QA installation and choose a new test directory.')
    if not SETUP.is_file():raise RuntimeError('Build the verified installer first.')
    build=json.loads((SETUP.parent/'BUILD.json').read_text(encoding='utf-8'))
    assert sha(SETUP)==build['parts'][0]['sha256']
    if not resume and shutil.disk_usage(ROOT).free<5_000_000_000:raise RuntimeError('Insufficient room for independent installer verification.')
    records=[(prefix+'\\NativeMessagingHosts\\'+HOST_NAME,view) for prefix in PREFIXES for view in VIEWS]
    original={(key,view):value(key,view) for key,view in records}
    (BASE/'registration-before.json').write_text(json.dumps([dict(key=k,view=v,value=d) for (k,v),d in original.items()],indent=2),encoding='utf-8')
    before=userdata();report=dict(installer=str(SETUP),installation=str(INSTALL),passed=False,public_downloads=0,checks={},browsers={})
    if resume:
        report=json.loads((BASE/'validation.json').read_text(encoding='utf-8'))
        assert report['registrations_restored'] and report['user_state_files_unchanged']
        assert report['checks']['reinstall_repairs_file_and_registration']
        assert sha(INSTALL/'HorizonteDownloader-0.9.3.exe')==build['compiled_exe_sha256']
        report['browsers']={}
    checks=report['checks']
    try:
        if resume:
            subprocess.run([str(INSTALL/'companion/HorizonteCompanionHost.exe'),'--register'],check=True,timeout=30)
            for key,view in records:assert value(key,view)==(EXPECTED,winreg.REG_SZ)
        shortcut=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Horizonte Downloader QA/Horizonte Downloader.lnk'
        desktop=Path(os.environ['USERPROFILE'])/'Desktop/Horizonte Downloader QA.lnk'
        uninstall_key='Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\HorizonteDownloader.Private.QA_is1'
        marker=BASE/'retained-download.txt'
        if resume:marker_sha=sha(marker)
        if not resume:
            assert setup('install')==0,'Installation failed; read install.log'
            checks['per_user_install']=True
            for key,view in records:assert value(key,view)==(EXPECTED,winreg.REG_SZ)
            manifest=json.loads(Path(EXPECTED).read_text(encoding='utf-8'))
            assert manifest['path']==str(INSTALL/'companion/HorizonteCompanionHost.exe')
            assert manifest['allowed_origins']==['chrome-extension://'+EXTENSION_ID+'/']
            checks['three_browsers_both_registry_views']=True
            payload=json.loads((ROOT/'installer/payload-manifest.json').read_text(encoding='utf-8'))
            for row in payload:
                path=INSTALL/row['file'];assert path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],row['file']
            checks['installed_payload_matches_all_files']=len(payload)
            exe=INSTALL/'HorizonteDownloader-0.9.3.exe'
            env=dict(os.environ,PATH='C:\\Windows\\System32',DOWNLOADER_DATA=str(BASE/'gui-state'),QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',TEMP=str(ROOT/'data/test-temp'),TMP=str(ROOT/'data/test-temp'))
            for name in ('PYTHONHOME','PYTHONPATH'):env.pop(name,None)
            subprocess.run([str(exe),'--runtime-check',str(BASE/'runtime.json')],env=env,check=True,timeout=90)
            subprocess.run([str(exe),'--self-check',str(BASE/'installed.png')],env=env,check=True,timeout=90)
            subprocess.run([str(exe),'--visual-check-092',str(BASE/'visual')],env=env,check=True,timeout=90)
            checks['installed_without_development_path']=True
            request=dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command='ping')
            body=json.dumps(request).encode('utf-8')
            ping=subprocess.run([str(INSTALL/'companion/HorizonteCompanionHost.exe'),'chrome-extension://'+EXTENSION_ID+'/'],input=struct.pack('<I',len(body))+body,capture_output=True,env=env,check=True,timeout=30)
            response=json.loads(ping.stdout[4:]);assert not response['connected'] and response['code']=='APP_CLOSED'
            checks['host_without_development_path']=True
            shortcut=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Horizonte Downloader QA/Horizonte Downloader.lnk'
            desktop=Path(os.environ['USERPROFILE'])/'Desktop/Horizonte Downloader QA.lnk'
            assert shortcut.is_file(),'Start menu shortcut missing'
            assert desktop.is_file(),'Optional desktop shortcut missing'
            checks['start_menu_and_optional_desktop_shortcuts']=True
            uninstall_key='Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\HorizonteDownloader.Private.QA_is1'
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,uninstall_key,0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as handle:
                assert winreg.QueryValueEx(handle,'InstallLocation')[0].rstrip('\\')==str(INSTALL)
                assert winreg.QueryValueEx(handle,'DisplayVersion')[0]=='0.9.3'
            checks['windows_uninstaller_registered_per_user']=True
            # A real native host waiting on stdin must block replacement, not be killed.
            host=subprocess.Popen([str(INSTALL/'companion/HorizonteCompanionHost.exe'),'chrome-extension://'+EXTENSION_ID+'/'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                time.sleep(1);assert host.poll() is None
                blocked=setup('running-host-blocked');assert blocked!=0 and host.poll() is None
                checks['running_host_blocks_install_without_termination']=blocked
            finally:
                host.stdin.close();host.wait(timeout=15)
            # Reinstallation repairs an installed file and a registration, preserving data.
            (INSTALL/'companion/extension/manifest.json').unlink()
            write(*records[0],None)
            marker=BASE/'retained-download.txt';marker.write_text('owned user media marker',encoding='utf-8');marker_sha=sha(marker)
            assert setup('reinstall-repair')==0
            assert sha(INSTALL/'companion/extension/manifest.json')==sha(ROOT/'companion/extension/manifest.json')
            for key,view in records:assert value(key,view)==(EXPECTED,winreg.REG_SZ)
            checks['reinstall_repairs_file_and_registration']=True
        else:exe=INSTALL/'HorizonteDownloader-0.9.3.exe'
        env=dict(os.environ,HORIZONTE_TEST_INSTALL_ROOT=str(INSTALL))
        for label,browser in (('brave',Path('C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe')),('edge',Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'))):
            if not browser.is_file():report['browsers'][label]=dict(executed=False,reason='Not installed');continue
            command=[shutil.which('node'),str(ROOT/'tools/validate_companion_browser_093.mjs'),str(browser),'--no-popup']
            if label=='edge':command+=['--smoke','--no-popup']
            with (BASE/(label+'.log')).open('w',encoding='utf-8') as log:
                result=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=300)
            report['browsers'][label]=dict(executed=True,returncode=result.returncode)
            assert result.returncode==0,label+' integration failed'
        report['browsers']['chrome']=dict(executed=False,reason='Chrome requires manual Load unpacked activation in a separate test profile; not claimed passed.')
        with (BASE/'cold-start.log').open('w',encoding='utf-8') as log:
            subprocess.run([sys.executable,str(ROOT/'tools/validate_companion_closed_093.py')],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
        checks['closed_app_started_and_local_download_completed_with_state_restored']=True
        # Simulate a subsequent portable registration: uninstall must preserve it.
        foreign=str(ROOT/'dist/HorizonteDownloader-0.9.2/companion'/f'{HOST_NAME}.json')
        write(*records[0],(foreign,winreg.REG_SZ))
        uninstall=INSTALL/'unins000.exe'
        assert uninstall.is_file()
        result=subprocess.run([str(uninstall),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/HORIZONTEQA=1','/LOG='+str(BASE/'uninstall.log')],timeout=180)
        assert result.returncode==0,'Uninstall failed'
        assert not exe.exists() and not (INSTALL/'companion/HorizonteCompanionHost.exe').exists()
        assert not shortcut.exists()
        assert not desktop.exists()
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,uninstall_key):raise AssertionError('Uninstall entry remains')
        except FileNotFoundError:pass
        for key,view in records:
            current=value(key,view)
            assert current is None or current==(foreign,winreg.REG_SZ),'Orphaned/foreign registry entry changed'
        assert value(*records[0])==(foreign,winreg.REG_SZ)
        assert sha(marker)==marker_sha
        checks['uninstall_preserves_foreign_registration_and_owned_media']=True
        report['passed']=True
    finally:
        restored=[]
        for (key,view),previous in original.items():
            current=value(key,view)
            allowed={None,(EXPECTED,winreg.REG_SZ),(str(ROOT/'dist/HorizonteDownloader-0.9.2/companion'/f'{HOST_NAME}.json'),winreg.REG_SZ),previous}
            if current not in allowed:raise RuntimeError('Concurrent registration detected; inspect before restoring')
            write(key,view,previous)
        for (key,view),previous in original.items():assert value(key,view)==previous
        report['registrations_restored']=True
        report['user_state_files_unchanged']=userdata()==before
        report['user_state_files_checked']=len(before)
        (BASE/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    assert report['user_state_files_unchanged']
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
