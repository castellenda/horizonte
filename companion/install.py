"""Owned Native Messaging registration; stale repair is explicit and backed up."""
import datetime,json,os,re,sys,uuid,winreg
from pathlib import Path
from .identity import EXTENSION_ID
from .protocol import HOST_NAME
from .packaging import host_for_config
PREFIXES=('Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge')
VIEWS=(winreg.KEY_WOW64_32KEY,winreg.KEY_WOW64_64KEY)
ORIGIN='chrome-extension://'+EXTENSION_ID+'/'

def read_value(hive,key,view):
    try:
        with winreg.OpenKey(hive,key,0,winreg.KEY_READ|view) as handle:
            value,kind=winreg.QueryValueEx(handle,'')
        return dict(value=value,kind=kind)
    except FileNotFoundError:return None

def validity(value,name):
    if not isinstance(value,str) or not Path(value).is_absolute():return 'invalid_manifest_path'
    try:
        path=Path(value)
        if not path.is_file():return 'manifest_missing'
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(data,dict):return 'corrupt_manifest_or_config'
        if data.get('name')!=name or data.get('type')!='stdio' or not isinstance(data.get('allowed_origins'),list) or ORIGIN not in data['allowed_origins']:return 'incompatible_manifest'
        host=Path(data.get('path',''))
        if not host.is_absolute() or host.name!='HorizonteCompanionHost.exe' or not host.is_file():return 'host_missing_or_incompatible'
        config=json.loads((host.parent/'host_config.json').read_text(encoding='utf-8'))
        if not isinstance(config,dict):return 'corrupt_manifest_or_config'
        if host_for_config(config)!=name:return 'incompatible_host_config'
        app=(host.parent/config['application']).resolve()
        if not re.fullmatch(r'HorizonteDownloader-\d+\.\d+\.\d+(?:\.\d+)?\.exe',app.name) or not app.is_file():return 'application_missing_or_incompatible'
        for executable in (host,app):
            with executable.open('rb') as stream:
                if stream.read(2)!=b'MZ':return 'invalid_executable'
        return 'valid'
    except (ValueError,KeyError,TypeError,UnicodeError):return 'corrupt_manifest_or_config'
    except OSError:return 'unreadable_registration'

def backup_dir(base):
    from app.paths import known_folder
    return known_folder('localappdata')/'Horizonte Downloader 1.0/native-messaging-backups'

def inspect(base=None):
    base=Path(base or Path(sys.executable).parent).resolve()
    name=host_for_config(json.loads((base/'host_config.json').read_text(encoding='utf-8')))
    rows=[]
    for label,hive in (('HKCU',winreg.HKEY_CURRENT_USER),('HKLM',winreg.HKEY_LOCAL_MACHINE)):
        for prefix in PREFIXES:
            key=prefix+'\\NativeMessagingHosts\\'+name
            for view in VIEWS:
                old=read_value(hive,key,view)
                rows.append(dict(hive=label,key=key,view=view,previous=old,validity=validity(old['value'],name) if old else 'absent'))
    return dict(host=name,manifest=str(base/(name+'.json')),registrations=rows)

def register(base=None,remove=False,repair_stale=False):
    base=Path(base or Path(sys.executable).parent).resolve();plan=inspect(base)
    name=plan['host'];manifest=Path(plan['manifest']);changes=[]
    for row in plan['registrations']:
        old=row['previous'];same=bool(old and isinstance(old['value'],str) and Path(old['value']).resolve()==manifest)
        if row['hive']=='HKLM':
            if not remove and old and not same and row['validity']=='valid':raise ValueError('HOST_MACHINE_REGISTRATION_IN_USE')
            continue
        if remove:
            if same:changes.append(row)
        elif not same:
            if old and not (repair_stale and name==HOST_NAME and row['validity'] not in ('valid','unreadable_registration')):raise ValueError('HOST_ALREADY_REGISTERED')
            changes.append(row)
    data=dict(name=name,description='Horizonte Downloader Companion',path=str(base/'HorizonteCompanionHost.exe'),type='stdio',allowed_origins=[ORIGIN])
    if not remove:
        if not Path(data['path']).is_file():raise ValueError('HOST_NOT_INSTALLED')
        config=json.loads((base/'host_config.json').read_text(encoding='utf-8'))
        if not (base/config['application']).resolve().is_file():raise ValueError('APP_NOT_INSTALLED')
    # Back up before changing either the owned manifest or any registry value.
    old_manifest=manifest.read_text(encoding='utf-8',errors='replace') if manifest.is_file() else None
    backup=backup_dir(base);backup.mkdir(parents=True,exist_ok=True)
    record=backup/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex+'.json')
    with record.open('x',encoding='utf-8') as stream:
        json.dump(dict(schema=1,operation='unregister' if remove else 'repair' if repair_stale else 'register',base=str(base),plan=plan,owned_manifest_before=old_manifest),stream,ensure_ascii=False,indent=2)
    # Abort if another installer changed ownership since the preflight.
    for row in plan['registrations']:
        hive=winreg.HKEY_CURRENT_USER if row['hive']=='HKCU' else winreg.HKEY_LOCAL_MACHINE
        if read_value(hive,row['key'],row['view'])!=row['previous']:raise ValueError('REGISTRATION_CHANGED_DURING_REPAIR')
    if not remove:
        temporary=manifest.with_suffix('.'+uuid.uuid4().hex+'.tmp')
        try:
            temporary.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');temporary.replace(manifest)
        finally:temporary.unlink(missing_ok=True)
    changed=[]
    try:
        for row in changes:
            if remove:
                try:winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER,row['key'],row['view'],0)
                except FileNotFoundError:pass
            else:
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,row['key'],0,winreg.KEY_WRITE|row['view']) as handle:
                    winreg.SetValueEx(handle,'',0,winreg.REG_SZ,str(manifest))
            changed.append(row)
        if not remove:
            if validity(str(manifest),name)!='valid':raise ValueError('REGISTRATION_VERIFY_FAILED')
            for row in plan['registrations']:
                if row['hive']=='HKCU' and read_value(winreg.HKEY_CURRENT_USER,row['key'],row['view'])!={'value':str(manifest),'kind':winreg.REG_SZ}:raise ValueError('REGISTRATION_VERIFY_FAILED')
    except Exception:
        for row in reversed(changed):
            old=row['previous']
            if old:
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,row['key'],0,winreg.KEY_WRITE|row['view']) as handle:winreg.SetValueEx(handle,'',0,old['kind'],old['value'])
            else:
                try:winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER,row['key'],row['view'],0)
                except FileNotFoundError:pass
        if not remove:
            if old_manifest is None:manifest.unlink(missing_ok=True)
            else:manifest.write_text(old_manifest,encoding='utf-8')
        raise
    return dict(ok=True,host=name,manifest=str(manifest),backup=str(record),changed_values=len(changes))
