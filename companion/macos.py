"""macOS source/bundle Native Messaging setup; no registry or network service."""
import datetime, json, os, shlex, subprocess, sys, time, uuid, shutil
from pathlib import Path
from .identity import EXTENSION_ID
from .protocol import HOST_NAME, response
from .macos_transport import exchange

ORIGIN = 'chrome-extension://' + EXTENSION_ID + '/'
DIRECTORIES = {'Brave': 'BraveSoftware/Brave-Browser/NativeMessagingHosts',
               'Chrome': 'Google/Chrome/NativeMessagingHosts',
               'Edge': 'Microsoft Edge/NativeMessagingHosts'}

def config_path():
    explicit = os.environ.get('HORIZONTE_HOST_CONFIG')
    return Path(explicit) if explicit else Path(sys.executable).parent/'host_config.macos.json'

def configuration():
    config = json.loads(config_path().read_text(encoding='utf-8'))
    if config.get('schema') != 1 or config.get('mode') not in ('source', 'bundle'):
        raise ValueError('HOST_CONFIG')
    application = Path(config['application'])
    if not application.is_absolute() or not application.is_file(): raise ValueError('APP_NOT_INSTALLED')
    if config['mode'] == 'source':
        source = Path(config['source_root'])
        python = Path(config['python'])
        if application.resolve() != (source/'main.py').resolve() or not python.is_file():
            raise ValueError('HOST_CONFIG')
    return config

def verified(request, config, timeout=1500):
    probe = dict(v=1, id=uuid.uuid4().hex, created=int(time.time()), command='ping')
    identity = exchange(probe, timeout)
    if not identity.get('ok') or not identity.get('connected'): raise ValueError('APP_MISMATCH')
    if config['mode'] == 'source':
        valid = (Path(identity.get('source_entry') or '/invalid').resolve() == Path(config['application']).resolve()
                 and Path(identity.get('application') or '/invalid').resolve() == Path(config['python']).resolve())
    else:
        valid = identity.get('main_application') is True and Path(identity.get('application') or '/invalid').resolve() == Path(config['application']).resolve()
    if not valid: raise ValueError('APP_MISMATCH')
    result = dict(identity, id=request['id']) if request['command']=='ping' else exchange(request, 5000)
    return {k:v for k,v in result.items() if k not in ('application','source_entry','main_application','visible')}

def dispatch(request):
    config = configuration()
    # The browser host always uses its explicit installation's per-user state.
    os.environ['DOWNLOADER_DATA'] = config['data_directory']
    try: return verified(request, config)
    except (OSError, TimeoutError):
        if request['command'] not in ('enqueue','open','retry','task_open','transcribe','transcript_text','transcript_open','transcript_reveal','save_images'):
            return response(request, True, 'APP_CLOSED', connected=False, host_version='1.0.0-rc6')
    command = [config['python'], config['application']] if config['mode']=='source' else [config['application']]
    if request['command'] in ('enqueue','retry','transcribe','transcript_text','transcript_reveal','save_images'):
        command.append('--background')
    # Never inherit browser stdio: a Qt/ML diagnostic must not corrupt the native frame.
    subprocess.Popen(command, cwd=config.get('source_root') or str(Path(config['application']).parent),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True, start_new_session=True)
    deadline = time.monotonic()+12
    while time.monotonic()<deadline:
        try: return verified(request, config, 400)
        except (OSError, TimeoutError): time.sleep(.1)
    return response(request, False, 'APP_START_TIMEOUT', connected=False)

def install(source_root=None, state=None, browser_root=None):
    from app.paths import root, data_dir
    source = Path(source_root or root()).resolve()
    data = Path(state or data_dir()).resolve()
    base = data/'companion';base.mkdir(parents=True, exist_ok=True, mode=0o700)
    host = base/'HorizonteCompanionHost'
    config = base/'host_config.macos.json'
    frozen = bool(getattr(sys, 'frozen', False))
    settings = dict(schema=1, mode='bundle' if frozen else 'source',
                    application=str(Path(sys.executable).resolve()) if frozen else str(source/'main.py'),
                    data_directory=str(data), source_root=str(source),
                    python=str(source/'.venv/bin/python') if not frozen else str(Path(sys.executable)))
    if not Path(settings['application']).is_file() or not Path(settings['python']).is_file():
        raise ValueError('APP_NOT_INSTALLED')
    if frozen:
        # A stable, user-owned extension location survives moving the .app.
        extension=base/'extension';bundled=source/'companion/extension'
        if extension.exists():
            old=json.loads((extension/'manifest.json').read_text())
            expected=json.loads((bundled/'manifest.json').read_text())
            if old.get('key')!=expected.get('key'):raise ValueError('EXTENSION_DIRECTORY_IN_USE')
            saved=base/'registration-backups';saved.mkdir(exist_ok=True)
            shutil.copytree(extension,saved/('extension-'+uuid.uuid4().hex))
        shutil.copytree(bundled,extension,dirs_exist_ok=True)
    q = shlex.quote
    if frozen:
        command = 'exec '+q(str(Path(sys.executable).parent/'Horizon-NativeHost'))+' "$@"'
    else:
        command = 'cd '+q(str(source))+'\nexec '+q(settings['python'])+' -m companion.native_host "$@"'
    launcher = '#!/bin/sh\nunset PYTHONHOME PYTHONPATH\nexport HORIZONTE_HOST_CONFIG='+q(str(config))+'\n'+command+'\n'
    manifest = dict(name=HOST_NAME, description='Horizonte Downloader Companion', path=str(host),
                    type='stdio', allowed_origins=[ORIGIN])
    support = Path(browser_root) if browser_root else Path.home()/'Library/Application Support'
    apps = {'Brave': 'Brave Browser', 'Chrome': 'Google Chrome', 'Edge': 'Microsoft Edge'}
    targets = [support/relative/(HOST_NAME+'.json') for name, relative in DIRECTORIES.items()
               if browser_root is not None or (support/relative).parent.is_dir()
               or (Path('/Applications')/(apps[name]+'.app')).is_dir()]
    previous = {}
    for target in targets:
        if target.is_symlink(): raise ValueError('REGISTRATION_SYMLINK')
        if target.exists():
            text = target.read_text(encoding='utf-8'); old = json.loads(text)
            if old.get('path') != str(host) or old.get('name') != HOST_NAME or old.get('allowed_origins') != [ORIGIN]:
                raise ValueError('HOST_ALREADY_REGISTERED:'+str(target))
            previous[str(target)] = text
    # System-level registrations with a different owner are not overwritten.
    if browser_root is None:
        for directory in DIRECTORIES.values():
            global_path = Path('/Library/Application Support')/directory/(HOST_NAME+'.json')
            if global_path.exists() and json.loads(global_path.read_text()).get('path') != str(host):
                raise ValueError('HOST_MACHINE_REGISTRATION_IN_USE')
    record = base/'registration-backups';record.mkdir(exist_ok=True, mode=0o700)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
    saved = record/(stamp+'.json')
    saved.write_text(json.dumps(dict(manifests=previous,host_before=host.read_text() if host.exists() else None,
                                    config_before=config.read_text() if config.exists() else None),indent=2));saved.chmod(0o600)
    # Recheck immediately before replacing an owned manifest.
    for target in targets:
        if target.exists() and target.read_text()!=previous.get(str(target)):raise ValueError('REGISTRATION_CHANGED')
    def atomic(path, text, mode):
        temp = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
        with temp.open('x') as f:f.write(text)
        temp.chmod(mode);temp.replace(path)
    atomic(config, json.dumps(settings,indent=2)+'\n', 0o600)
    atomic(host, launcher, 0o700)
    for target in targets:
        target.parent.mkdir(parents=True,exist_ok=True)
        atomic(target,json.dumps(manifest,indent=2)+'\n',0o600)
    return dict(ok=True, host=HOST_NAME, executable=str(host), manifests=[str(p) for p in targets], backup=str(saved))
