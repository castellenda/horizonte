"""Local release management. Diagnose is read-only; promotion is explicit and reversible.

No recursive deletion, no downloading dependencies, no global settings changes.
"""
from pathlib import Path
import argparse, contextlib, copy, ctypes, datetime, fcntl, hashlib, json, os, plistlib, re, shutil, stat, subprocess, sys

ROOT = Path(os.environ.get('HORIZONTE_PROJECT_ROOT',str(Path(__file__).resolve().parents[4]))).resolve()
INSTALLATION = Path('/Applications/Horizon Downloader.app')
ID = re.compile(r'[a-z0-9][a-z0-9-]{0,55}\Z')
REQUIRED = ('startup', 'download', 'cpu', 'mlx', 'companion', 'user_data_preserved')
RESOURCE_NAMES = ('.venv', 'models', 'data/mlx-whisper/env',
                  'data/diarization-095/env', 'data/diarization-095/models',
                  'data/diarization-095/cache/nltk')


def run(args, **kwargs):
    return subprocess.check_output([str(a) for a in args], text=True,
                                   stderr=subprocess.STDOUT, **kwargs)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError('Metadata symlink refused')
    tmp = path.with_name(path.name + '.new')
    with tmp.open('x', encoding='utf8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
    tmp.chmod(0o600)
    tmp.replace(path)


def load(path):
    if Path(path).is_symlink():
        raise ValueError('Metadata symlink refused')
    return json.loads(Path(path).read_text())


@contextlib.contextmanager
def operation_lock(home):
    home.mkdir(parents=True, exist_ok=True)
    p=home/'operation.lock'
    if p.is_symlink():raise ValueError('Operation lock symlink refused')
    with p.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:yield
        finally:fcntl.flock(f,fcntl.LOCK_UN)


def bundle_manifest(app):
    """Full content, mode and link identity; reject every external/broken link."""
    app = Path(app)
    if app.is_symlink() or not app.is_dir():
        raise ValueError('Expected a real application directory')
    resolved = app.resolve()
    result = {}
    for p in sorted(app.rglob('*')):
        name = p.relative_to(app).as_posix()
        if p.is_symlink():
            if not p.exists() or not p.resolve().is_relative_to(resolved):
                raise ValueError('Non-portable bundle link: ' + name)
            result[name] = dict(link=os.readlink(p))
        elif p.is_file():
            result[name] = dict(bytes=p.stat().st_size,
                                mode=stat.S_IMODE(p.stat().st_mode), sha256=sha(p))
    return result


def identity(app):
    manifest = bundle_manifest(app)
    return hashlib.sha256(json.dumps(manifest, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def clone_file(src, dst):
    """APFS COW copy: independent inode, never hardlink a mutable build."""
    src, dst = Path(src).resolve(), Path(dst)
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    clone = getattr(ctypes.CDLL(None, use_errno=True), 'clonefile', None)
    if sys.platform == 'darwin' and clone is not None:
        clone.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
        clone.restype = ctypes.c_int
        if clone(os.fsencode(src), os.fsencode(dst), 0) == 0:
            return 'apfs-clone'
    shutil.copy2(src, dst)
    return 'copy-fallback'


def clone_bundle(src, dst):
    src, dst = Path(src), Path(dst)
    if dst.exists():
        raise FileExistsError('Build already exists; no overwrite')
    bundle_manifest(src)  # validate before creating any output
    dst.mkdir(parents=True)
    modes = {}
    for p in sorted(src.rglob('*')):
        q = dst / p.relative_to(src)
        if p.is_symlink():
            q.parent.mkdir(parents=True, exist_ok=True)
            q.symlink_to(os.readlink(p))
        elif p.is_dir():
            q.mkdir(exist_ok=True)
        elif p.is_file():
            method = clone_file(p, q)
            modes[method] = modes.get(method, 0) + 1
    return modes


def environment_fingerprint(source):
    result = {}
    for resource in RESOURCE_NAMES:
        p = source / resource
        if not p.is_dir():
            raise ValueError('Missing shared development resource: ' + str(p))
        if resource.endswith('env') or resource == '.venv':
            files = list(p.glob('pyvenv.cfg')) + list(p.glob('lib/python*/site-packages/*.dist-info/METADATA'))
        elif resource.endswith('nltk'):
            files = [x for x in p.rglob('*') if x.is_file()]
        else:
            files = [x for x in p.rglob('*') if x.is_file() and '.cache' not in x.parts]
        records = {x.relative_to(p).as_posix(): sha(x) for x in sorted(files)}
        result[resource] = dict(path=str(p.resolve()), files=len(records),
                                fingerprint=hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest())
    result['locks'] = {p.name: sha(p) for p in sorted(source.glob('requirements*')) if p.is_file()}
    return result


def share_resource(source,target):
    """Reuse resources while retaining tracked manifest files in placeholder directories."""
    source,target=Path(source),Path(target)
    if target.is_symlink():
        if target.resolve()!=source.resolve():raise ValueError('Unexpected shared resource target')
        return
    if not target.exists():
        target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(source,target_is_directory=source.is_dir());return
    if source.is_dir() and target.is_dir():
        for child in source.iterdir():share_resource(child,target/child.name)
    elif not source.is_file() or not target.is_file() or sha(source)!=sha(target):
        raise ValueError('Existing tracked resource differs; preserve and review: '+str(target))


class Manager:
    def __init__(self, root=ROOT, installation=INSTALLATION):
        self.root = Path(root)
        if self.root.is_symlink():
            raise ValueError('Project root cannot be a symlink')
        self.source = self.root / 'source/RC6-macos'
        self.installation = Path(installation)
        self.home = self.root / 'management'
        for p in [self.home,self.root/'candidates',self.root/'recovery',self.source]:
            if p.is_symlink():raise ValueError('Managed root symlink refused: '+str(p))

    def git(self, *args, source=None):
        return run(['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', '-C', source or self.source, *args],
                   env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'))

    def candidate(self, name):
        if not ID.fullmatch(name):
            raise ValueError('Use an identifier with lowercase letters, numbers and hyphens')
        p = self.root / 'candidates' / name
        if (self.root/'candidates').is_symlink() or p.is_symlink() or not p.resolve().is_relative_to(self.root.resolve()) or p.resolve().parent != (self.root / 'candidates').resolve():
            raise ValueError('Candidate path escape')
        return p

    def diagnose(self):
        categories = {}
        for name in ['source', 'builds', 'releases', 'backup', 'backups-rotativos', 'logs', 'management', 'candidates', 'recovery']:
            p = self.root / name
            if p.exists():
                categories[name] = dict(path=str(p), allocated_bytes=int(run(['/usr/bin/du', '-sk', p]).split()[0]) * 1024)
        if self.installation.exists():
            categories['installed'] = dict(path=str(self.installation), allocated_bytes=int(run(['/usr/bin/du', '-sk', self.installation]).split()[0]) * 1024)
        resources={}
        for name in RESOURCE_NAMES:
            p=self.source/name
            if p.exists():
                item=dict(path=str(p),allocated_bytes=int(run(['/usr/bin/du','-sk',p]).split()[0])*1024)
                if (p/'pyvenv.cfg').is_file():item['python_configuration']=(p/'pyvenv.cfg').read_text()
                resources[name]=item
        for item in [*categories.values(),*resources.values()]:item['GB']=round(item['allocated_bytes']/1e9,3)
        return dict(read_only=True, categories=categories, shared_resources=resources,
                    state=load(self.home/'state.json') if (self.home/'state.json').exists() else None,
                    git_head=self.git('rev-parse', 'HEAD').strip(), git_branch=self.git('branch','--show-current').strip(),
                    git_tags=self.git('tag','--list','macos-*').splitlines(),git_status=self.git('status', '--short'),
                    note='du sizes can count APFS shared blocks repeatedly; free-space changes are separate measurements')

    def prepare(self, name, version):
        p = self.candidate(name)
        if not version or not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ValueError('Supply --versao with three numeric fields')
        if p.exists():
            raise FileExistsError('One existing candidate must be reused, never overwritten')
        pending = [x for x in (self.root/'candidates').glob('*/candidate.json')
                   if load(x).get('status') not in ('approved','retained-checkpoint')]
        if pending:
            raise ValueError('An unfinished candidate already exists: ' + str(pending[0].parent))
        if self.git('diff', 'HEAD', '--').strip():
            raise ValueError('Commit tracked source changes before preparing a candidate')
        state = load(self.home/'state.json')
        if tuple(map(int, version.split('.'))) <= tuple(map(int, state['active']['version'].split('.'))):
            raise ValueError('Use a new version greater than the approved active version')
        if identity(self.installation) != state['active']['bundle_identity']:
            raise ValueError('Installed active version changed; review before preparing')
        resources = environment_fingerprint(self.source)
        p.mkdir(parents=True)
        head = self.git('rev-parse', 'HEAD').strip()
        value = dict(owner='Horizon-managed-candidate-v1', id=name, version=version, status='preparing', base=head,
                     active_identity=state['active']['bundle_identity'], resources=resources,
                     created=datetime.datetime.now(datetime.timezone.utc).isoformat())
        atomic(p/'candidate.json', value)
        try:
            self.git('worktree', 'add', '--detach', p/'source', head)
            for resource in RESOURCE_NAMES:
                target = p/'source'/resource
                share_resource(self.source/resource,target)
            value['status']='prepared';atomic(p/'candidate.json',value)
        except BaseException:
            value['status']='failed';atomic(p/'candidate.json',value);raise
        return dict(candidate=str(p), status='prepared', dependencies_copied=False,
                    next='Commit code changes in candidate/source; then preparar-atualizacao ID --compilar, --validar')

    def prepare_revision(self,name,parent,version):
        """Retain a tested checkpoint, create source-only successor with shared resources."""
        previous=self.candidate(parent);p=self.candidate(name);old=load(previous/'candidate.json')
        if p.exists():raise FileExistsError('Revision already exists; preserve it')
        if old.get('status') not in ('validated','development-tested'):
            raise ValueError('Finish testing the previous candidate before revising it')
        pending=[x for x in (self.root/'candidates').glob('*/candidate.json')
                 if x.parent!=previous and load(x).get('status') not in ('approved','retained-checkpoint')]
        if pending:raise ValueError('Another unfinished candidate must be reviewed first')
        if not re.fullmatch(r'\d+\.\d+\.\d+',str(version)) or tuple(map(int,version.split('.')))<=tuple(map(int,load(self.home/'state.json')['active']['version'].split('.'))):
            raise ValueError('Revision version must be greater than the active version')
        self.check_resources(previous,old)
        head=self.git('rev-parse','HEAD',source=previous/'source').strip()
        if self.git('status','--porcelain',source=previous/'source').strip() or head!=old.get('head'):
            raise ValueError('Previous checkpoint source differs; preserve for review')
        if identity(self.installation)!=old['active_identity']:raise ValueError('Active installation changed')
        p.mkdir();record=dict(owner='Horizon-managed-candidate-v1',id=name,version=version,
            status='preparing',base=head,active_identity=old['active_identity'],resources=old['resources'],
            previous_candidate=parent,development_only=True,created=datetime.datetime.now(datetime.timezone.utc).isoformat())
        atomic(p/'candidate.json',record)
        try:
            self.git('worktree','add','--detach',p/'source',head)
            for resource in RESOURCE_NAMES:share_resource(self.source/resource,p/'source'/resource)
            record['status']='prepared';atomic(p/'candidate.json',record);atomic(p/'previous-candidate.json',old)
            retained=dict(old,status='retained-checkpoint',superseded_by=name);atomic(previous/'candidate.json',retained)
        except BaseException:
            record['status']='failed';atomic(p/'candidate.json',record);raise
        return dict(candidate=str(p),status='prepared',dependencies_copied=False,app_copied=False)

    def check_resources(self, p, record):
        if environment_fingerprint(self.source) != record['resources']:
            raise ValueError('Shared dependency/model inventory changed; no unsafe reuse')
        if {x.name: sha(x) for x in sorted((p/'source').glob('requirements*')) if x.is_file()} != record['resources']['locks']:
            raise ValueError('Dependency changes need a separately versioned environment and full rebuild; reuse refused')

    def resume_prepare(self,name):
        p=self.candidate(name);record=load(p/'candidate.json')
        if record.get('owner')!='Horizon-managed-candidate-v1' or record.get('status')!='failed':raise ValueError('Only an owned failed preparation can resume')
        if (p/'build').exists() or self.git('rev-parse','HEAD',source=p/'source').strip()!=record['base']:raise ValueError('Candidate already built/advanced; preserve for review')
        self.check_resources(p,record)
        if identity(self.installation)!=record['active_identity']:raise ValueError('Active version changed')
        for resource in RESOURCE_NAMES:share_resource(self.source/resource,p/'source'/resource)
        record['status']='prepared';atomic(p/'candidate.json',record);return dict(candidate=str(p),status='prepared',dependencies_copied=False)

    def build(self, name, reuse=False):
        p = self.candidate(name); record = load(p/'candidate.json')
        self.check_resources(p, record)
        if self.git('status', '--porcelain', source=p/'source').strip():
            raise ValueError('Commit candidate changes before building')
        build_head=self.git('rev-parse','HEAD',source=p/'source').strip()
        if identity(self.installation) != record['active_identity']:
            raise ValueError('Active application changed')
        app = p/'build/Horizon Downloader.app'
        if reuse:
            if record.get('status')!='validated' or identity(app)!=record.get('validated_identity'):
                raise ValueError('Only the previously validated owned candidate can be rebuilt in place')
            if self.git('merge-base','--is-ancestor',record['head'],build_head,source=p/'source').strip():
                raise ValueError('Rebuild must extend the validated checkpoint')
            method={'existing-validated-candidate':1}
        else:method = clone_bundle(self.installation, app)
        env = dict(os.environ, HORIZONTE_PROJECT_ROOT=str(self.root), HORIZONTE_APP_BUNDLE=str(app), PYTHONDONTWRITEBYTECODE='1')
        builder = p/'source/tools/macos/build_bundle.py'
        command = ('import importlib.util,os;spec=importlib.util.spec_from_file_location("builder",'+repr(str(builder))+');'
                   'm=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);'
                   '[old.unlink() for package in ["app","companion","entry","experiments/diarization095"] for old in (m.PAYLOAD/package).glob("*.pyc")];m.code();'
                   'm.tree(m.SOURCE/"assets",m.PAYLOAD/"assets");'
                   'm.tree(m.SOURCE/"translations",m.PAYLOAD/"translations",lambda r:r.suffix!=".qm");'
                   'm.tree(m.SOURCE/"companion/extension",m.PAYLOAD/"companion/extension")')
        run([self.source/'.venv/bin/python', '-B', '-c', command], env=env)
        if self.git('status','--porcelain',source=p/'source').strip() or self.git('rev-parse','HEAD',source=p/'source').strip()!=build_head:
            record.update(status='failed',error='Source changed during build; generated app retained for review')
            atomic(p/'candidate.json',record)
            raise ValueError('Source changed during build; rebuild after review')
        info=app/'Contents/Info.plist';value=plistlib.loads(info.read_bytes())
        value['CFBundleVersion']=value['CFBundleShortVersionString']=record['version']
        info.write_bytes(plistlib.dumps(value))
        run(['/usr/bin/codesign', '--force', '--sign', '-', '--timestamp=none', app])
        run(['/usr/bin/codesign', '--verify', '--deep', '--strict', app])
        record.update(status='built', head=build_head, copy_methods=method)
        atomic(p/'candidate.json', record)
        return dict(candidate=str(app), status='built', methods=method, active_untouched=True)

    def validate(self, name):
        p = self.candidate(name);record = load(p/'candidate.json')
        self.check_resources(p, record)
        if record.get('status') not in ('built','validated') or self.git('status','--porcelain',source=p/'source').strip() or self.git('rev-parse','HEAD',source=p/'source').strip()!=record.get('head'):
            raise ValueError('Candidate source differs from built source; rebuild before validation')
        app = p/'build/Horizon Downloader.app'
        report_path = p/'validation.json'
        run([self.source/'.venv/bin/python', '-B', self.source/'tools/macos/validate_environment.py',
             '--app', app, '--output', report_path, '--private-host'])
        report = load(report_path)
        if not report.get('ok') or not all(report.get('checks', {}).get(x) for x in REQUIRED):
            raise ValueError('Mandatory tests did not pass')
        if self.git('status','--porcelain',source=p/'source').strip() or self.git('rev-parse','HEAD',source=p/'source').strip()!=record['head']:
            raise ValueError('Candidate source changed while tests ran; rebuild and revalidate')
        record.update(status='validated', validated_identity=identity(app))
        atomic(p/'candidate.json', record)
        return report

    def package(self,name):
        p=self.candidate(name);record=load(p/'candidate.json')
        if record.get('status')!='validated':raise ValueError('Validate the candidate before packaging')
        self.check_resources(p,record)
        app=p/'build/Horizon Downloader.app'
        if identity(app)!=record['validated_identity']:raise ValueError('Candidate changed after testing')
        version=record['version'];short=version[:-2] if version.endswith('.0') else version
        destination=self.root/'releases'/('Horizon-Downloader-macOS-v'+short)
        tools=p/'source/tools/macos'
        env=dict(os.environ,HORIZONTE_PROJECT_ROOT=str(self.root),PYTHONDONTWRITEBYTECODE='1')
        run([self.source/'.venv/bin/python','-B',tools/'package_release.py','--app',app,'--destination',destination],env=env)
        run([self.source/'.venv/bin/python','-B',tools/'verify_release.py','--release',destination,'--app',app,'--output',p/'package-validation.json'],env=env)
        record['distribution']=str(destination);atomic(p/'candidate.json',record)
        return dict(distribution=str(destination),validation=load(p/'package-validation.json'))

    def approval_plan(self, name):
        p = self.candidate(name);record = load(p/'candidate.json');state = load(self.home/'state.json')
        self.check_resources(p, record)
        if record.get('owner') != 'Horizon-managed-candidate-v1' or record.get('status') != 'validated':
            raise ValueError('Candidate has not been validated')
        app = p/'build/Horizon Downloader.app';report = load(p/'validation.json')
        current = identity(app)
        if current != record['validated_identity'] or report.get('bundle_identity') != current:
            raise ValueError('Candidate changed after testing')
        if not report.get('ok') or not all(report.get('checks', {}).get(x) for x in REQUIRED):
            raise ValueError('Incomplete functional validation')
        packages=load(p/'package-validation.json')
        if not packages.get('ok') or packages.get('app_identity')!=current:
            raise ValueError('Distribution/recovery packages are not validated for this candidate')
        distribution=Path(record['distribution'])
        if distribution.is_symlink() or distribution.resolve().parent!=(self.root/'releases').resolve():
            raise ValueError('Distribution path escape')
        for item in packages['packages']:
            if Path(item['name']).name!=item['name'] or sha(distribution/item['name'])!=item['sha256']:
                raise ValueError('Distribution package changed after validation')
        if self.git('status', '--porcelain', source=p/'source').strip() or self.git('rev-parse', 'HEAD', source=p/'source').strip() != record['head']:
            raise ValueError('Candidate code changed after testing')
        if identity(self.installation) != state['active']['bundle_identity'] or record['active_identity'] != state['active']['bundle_identity']:
            raise ValueError('Active application changed')
        plan = dict(operation='promote-and-validate', candidate=name, version=record['version'], source_head=record['head'], bundle_identity=current,
                    installation=str(self.installation), distribution=str(distribution), packages=packages['packages'],
                    recovery=str(self.root/'recovery'/name/'Horizon Downloader.app'),
                    permanent_deletions=[], retire_to_trash=[], existing_recovery=state.get('recovery'),
                    requires_explicit_human_approval=True, user_data_touched=False)
        previous = state.get('recovery', {})
        if previous.get('owner') == 'Horizon-managed-recovery-v1':
            old = Path(previous['path'])
            if old.is_symlink() or old.resolve().parent.parent != (self.root/'recovery').resolve():
                raise ValueError('Recovery ownership/path mismatch')
            plan['retire_to_trash'] = [dict(path=str(old.parent), bytes=int(run(['/usr/bin/du', '-sk', old.parent]).split()[0])*1024,
                                          category='Previously managed older recovery; move only after new recovery passes')]
        previous_distribution=state.get('distribution')
        if isinstance(previous_distribution,dict) and previous_distribution.get('owner')=='Horizon-managed-distribution-v1':
            old=Path(previous_distribution['path'])
            if old.is_symlink() or old.resolve().parent!=(self.root/'releases').resolve():raise ValueError('Previous distribution path mismatch')
            actual={x.name:sha(x) for x in old.iterdir() if x.is_file() and not x.is_symlink()}
            if actual!=previous_distribution['files'] or len(list(old.iterdir()))!=len(actual):
                plan['retained_unrecognized_distribution']='Previous release changed/has unknown entries; no cleanup allowed'
            elif old!=distribution:
                plan['retire_to_trash'].append(dict(path=str(old),bytes=int(run(['/usr/bin/du','-sk',old]).split()[0])*1024,
                                                   category='Obsolete previous distribution after approved replacement; recovery app retained separately'))
        token = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
        return dict(plan=plan, confirmation_token=token)

    def approve(self, name, token=None, authorization=None):
        proposed = self.approval_plan(name)
        if token is None and authorization is None:
            return proposed  # default is review, never promotion
        if not authorization or token != proposed['confirmation_token']:
            raise ValueError('Explicit authorization and current plan token are required')
        state = load(self.home/'state.json');p = self.candidate(name);app = p/'build/Horizon Downloader.app'
        old_state=copy.deepcopy(state)
        # Never terminate an application with potentially unsaved user work.
        processes = run(['/bin/ps', '-axo', 'comm='])
        if str(self.installation/'Contents/MacOS/Horizon Downloader') in processes.splitlines():
            raise ValueError('Close Horizon with Sair completamente before approving; no process was killed')
        tag='macos-approved-'+name
        if self.git('tag', '--list', tag).strip():
            raise ValueError('An approved tag is immutable and cannot be reused')
        backup = Path(proposed['plan']['recovery'])
        if backup.exists() or backup.parent.exists():
            raise FileExistsError('Recovery target already exists')
        journal = self.home/'transactions'/(name+'.json')
        atomic(journal, dict(status='authorized', old_state=old_state, authorization=authorization, **proposed))
        backup.parent.mkdir(parents=True)
        self.installation.rename(backup)
        committed=False
        try:
            app.rename(self.installation)
            # Verify recovery independently before marking the successor active.
            run(['/usr/bin/codesign', '--verify', '--deep', '--strict', backup])
            run([backup/'Contents/MacOS/Horizon Downloader', '-c', 'from app.runtime import diagnostics; diagnostics()'])
            report_path = p/'installed-validation.json'
            run([self.source/'.venv/bin/python', '-B', self.source/'tools/macos/validate_environment.py',
                 '--app', self.installation, '--output', report_path, '--private-host'])
            report = load(report_path)
            if not report.get('ok') or report.get('bundle_identity') != proposed['plan']['bundle_identity']:
                raise ValueError('Promoted application failed validation')
            record = load(p/'candidate.json')
            state.update(active=dict(path=str(self.installation), bundle_identity=report['bundle_identity'],
                                     version=record['version'], source_head=record['head'], candidate=name),
                         recovery=dict(owner='Horizon-managed-recovery-v1', path=str(backup),
                                       bundle_identity=record['active_identity'], previous_active=old_state['active'], verified=True))
            distribution=Path(record['distribution'])
            state['distribution']=dict(owner='Horizon-managed-distribution-v1',path=str(distribution),
                                       version=record['version'],files={x.name:sha(x) for x in distribution.iterdir() if x.is_file()})
            atomic(self.home/'state.json', state)
            record['status']='approved';atomic(p/'candidate.json', record)
            self.git('-c', 'user.name=Horizon local approval', '-c', 'user.email=horizon-local@localhost', '-c', 'tag.gpgSign=false',
                     'tag', '-a', tag, '-m', authorization, record['head'])
            committed=True
            moved=[];warnings=[]
            for item in proposed['plan']['retire_to_trash']:
                old=Path(item['path']);target=Path.home()/'.Trash'/('Horizon-retired-'+name+'-'+old.name)
                try:
                    if target.exists():raise FileExistsError('Trash destination collision; recovery retained')
                    old.rename(target);moved.append(str(target))
                except OSError as error:warnings.append(str(error))
            atomic(journal, dict(status='complete', old_state=old_state, authorization=authorization, moved_to_trash=moved, **proposed))
            return dict(ok=True, active=state['active'], recovery=state['recovery'], moved_to_trash=moved,
                        cleanup_warnings=warnings,
                        note='Trash is not emptied automatically. Candidate source and logs are retained, no second built application remains.')
        except BaseException:
            if committed:
                return dict(ok=True,active=state['active'],recovery=state['recovery'],
                            cleanup_warnings=['Promotion verified and committed; completion journal/cleanup needs manual review'])
            # Preserve the failed candidate and restore the previously functional app.
            if self.installation.exists():
                failed=p/'failed-promoted/Horizon Downloader.app';failed.parent.mkdir(exist_ok=True)
                self.installation.rename(failed)
            if backup.exists():backup.rename(self.installation)
            atomic(self.home/'state.json', old_state)
            failed_record=load(p/'candidate.json');failed_record['status']='failed';atomic(p/'candidate.json',failed_record)
            raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='operation', required=True)
    sub.add_parser('diagnosticar')
    p=sub.add_parser('preparar-atualizacao');p.add_argument('id');p.add_argument('--versao');p.add_argument('--a-partir');g=p.add_mutually_exclusive_group();g.add_argument('--compilar', action='store_true');g.add_argument('--validar', action='store_true');g.add_argument('--empacotar',action='store_true');g.add_argument('--retomar',action='store_true');g.add_argument('--recompilar',action='store_true')
    p=sub.add_parser('aprovar-atualizacao');p.add_argument('id');p.add_argument('--confirmar');p.add_argument('--autorizacao')
    args=parser.parse_args();m=Manager()
    if args.operation=='diagnosticar':result=m.diagnose()
    elif args.operation=='aprovar-atualizacao' and not args.confirmar and not args.autorizacao:result=m.approve(args.id)
    else:
        with operation_lock(m.home):
            if args.operation=='preparar-atualizacao':result=m.build(args.id,reuse=True) if args.recompilar else m.build(args.id) if args.compilar else m.validate(args.id) if args.validar else m.package(args.id) if args.empacotar else m.resume_prepare(args.id) if args.retomar else m.prepare_revision(args.id,args.a_partir,args.versao) if args.a_partir else m.prepare(args.id,args.versao)
            else:result=m.approve(args.id,args.confirmar,args.autorizacao)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__=='__main__':
    main()
