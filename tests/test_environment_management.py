"""Management safety contracts. All promotion tests use tiny fake apps in temporary roots."""
from pathlib import Path
import importlib.util, json, os, subprocess, tempfile, unittest
from unittest.mock import patch

module=Path(__file__).with_name('manage_environment.py')
if not module.exists():module=Path(__file__).resolve().parents[1]/'tools/macos/manage_environment.py'
spec=importlib.util.spec_from_file_location('manager',module)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class ManagementSafety(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='horizon-manager-tests-')
        self.root=Path(self.temp.name);self.source=self.root/'source/RC6-macos';self.source.mkdir(parents=True)
        self.app=self.root/'Applications/Horizon Downloader.app';(self.app/'Contents/MacOS').mkdir(parents=True)
        (self.app/'Contents/MacOS/Horizon Downloader').write_text('old executable')
        (self.source/'code.py').write_text('print("original")\n')
        (self.source/'.gitignore').write_text('.venv\nmodels\ndata/\n')
        (self.source/'requirements.lock.txt').write_text('locked==1\n')
        for name in m.RESOURCE_NAMES:(self.source/name).mkdir(parents=True,exist_ok=True)
        for args in [('init','-q'),('config','user.name','Test'),('config','user.email','test@localhost'),('add','.'),('commit','-qm','baseline')]:
            subprocess.run(['/usr/bin/git','-C',str(self.source),*args],check=True,capture_output=True)
        self.manager=m.Manager(self.root,self.app)
        self.original=m.identity(self.app)
        self.state=dict(active=dict(version='1.0.0',path=str(self.app),bundle_identity=self.original),
                        recovery=dict(owner='legacy-protected-r4',path=str(self.root/'backups-rotativos/protected')))
        m.atomic(self.root/'management/state.json',self.state)

    def test_source_only_successor_preserves_validated_parent(self):
        parent,app=self.ready();before=m.identity(app)
        result=self.manager.prepare_revision('revision-r2','test-update','1.0.1')
        new=self.manager.candidate('revision-r2')
        self.assertFalse((new/'build').exists());self.assertFalse(result['app_copied'])
        self.assertEqual(m.identity(app),before);self.assertEqual(m.load(parent/'candidate.json')['status'],'retained-checkpoint')
        self.assertTrue((new/'source/.venv').is_symlink());self.assertEqual(m.load(new/'candidate.json')['base'],m.load(parent/'candidate.json')['head'])

    def tearDown(self):self.temp.cleanup()

    def ready(self):
        self.manager.prepare('test-update','1.0.1');p=self.manager.candidate('test-update')
        app=p/'build/Horizon Downloader.app';m.clone_bundle(self.app,app)
        (app/'Contents/MacOS/Horizon Downloader').write_text('new executable')
        rec=m.load(p/'candidate.json');rec.update(status='validated',head=self.manager.git('rev-parse','HEAD',source=p/'source').strip(),validated_identity=m.identity(app))
        m.atomic(p/'candidate.json',rec)
        m.atomic(p/'validation.json',dict(ok=True,bundle_identity=m.identity(app),checks={key:True for key in m.REQUIRED}))
        d=self.root/'releases/test-distribution';d.mkdir(parents=True)
        files=[]
        for name in ['test.dmg','test.zip']:
            f=d/name;f.write_text('owned test package');files.append(dict(name=name,bytes=f.stat().st_size,sha256=m.sha(f)))
        rec['distribution']=str(d);m.atomic(p/'candidate.json',rec)
        m.atomic(p/'package-validation.json',dict(ok=True,app_identity=m.identity(app),packages=files))
        return p,app

    def promotion_run(self,args,**kwargs):
        args=list(map(str,args))
        if args[:2]==['/bin/ps','-axo']:return ''
        if args[0]=='/usr/bin/codesign':return ''
        if 'validate_environment.py' in ' '.join(args):
            output=Path(args[args.index('--output')+1]);target=Path(args[args.index('--app')+1])
            m.atomic(output,dict(ok=not getattr(self,'fail_validation',False),bundle_identity=m.identity(target)));return '{}'
        if len(args)>1 and args[0]!='/usr/bin/git' and args[1]=='-c':return '{}'
        return self.real_run(args,**kwargs)

    def test_diagnose_has_no_new_files_or_metadata_changes(self):
        before={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertTrue(self.manager.diagnose()['read_only'])
        after={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before,after)

    def test_prepare_reuses_resources_without_app_copy(self):
        self.manager.prepare('candidate-one','1.0.1');p=self.manager.candidate('candidate-one')
        for resource in m.RESOURCE_NAMES:self.assertEqual((p/'source'/resource).resolve(),(self.source/resource).resolve())
        self.assertFalse((p/'build').exists());self.assertEqual(self.original,m.identity(self.app))

    def test_only_one_candidate(self):
        self.manager.prepare('first','1.0.1')
        with self.assertRaises(ValueError):self.manager.prepare('second','1.0.2')

    def test_existing_candidate_not_overwritten(self):
        self.manager.prepare('first','1.0.1')
        with self.assertRaises(FileExistsError):self.manager.prepare('first','1.0.1')

    def test_old_version_refused(self):
        with self.assertRaises(ValueError):self.manager.prepare('first','1.0.0')

    def test_path_escape_refused(self):
        for name in ['../source','/Applications','a/b','..','']:
            with self.assertRaises(ValueError):self.manager.candidate(name)

    def test_symlink_candidate_refused(self):
        (self.root/'candidates').mkdir();(self.root/'candidates/evil').symlink_to(self.source)
        with self.assertRaises(ValueError):self.manager.candidate('evil')

    def test_symlink_managed_root_refused(self):
        (self.root/'candidates').symlink_to(self.source)
        with self.assertRaises(ValueError):m.Manager(self.root,self.app)

    def test_clone_does_not_hardlink_or_modify_original(self):
        output=self.root/'copy.app';m.clone_bundle(self.app,output)
        old=self.app/'Contents/MacOS/Horizon Downloader';new=output/'Contents/MacOS/Horizon Downloader'
        self.assertNotEqual(old.stat().st_ino,new.stat().st_ino);new.write_text('changed')
        self.assertEqual(old.read_text(),'old executable')

    def test_external_bundle_link_refused(self):
        (self.app/'escape').symlink_to(self.source)
        with self.assertRaises(ValueError):m.bundle_manifest(self.app)

    def test_lock_change_reuse_refused(self):
        self.manager.prepare('candidate','1.0.1');p=self.manager.candidate('candidate')
        (p/'source/requirements.lock.txt').write_text('new dependency\n')
        with self.assertRaises(ValueError):self.manager.check_resources(p,m.load(p/'candidate.json'))

    def test_no_unvalidated_promotion(self):
        self.manager.prepare('candidate','1.0.1')
        with self.assertRaises(ValueError):self.manager.approve('candidate')

    def test_approval_default_only_plan(self):
        p,app=self.ready();plan=self.manager.approve('test-update')
        self.assertTrue(plan['plan']['requires_explicit_human_approval']);self.assertEqual(plan['plan']['permanent_deletions'],[])
        self.assertEqual(self.original,m.identity(self.app));self.assertTrue(app.exists())

    def test_token_alone_is_not_authorization(self):
        self.ready();plan=self.manager.approval_plan('test-update')
        with self.assertRaises(ValueError):self.manager.approve('test-update',plan['confirmation_token'])

    def test_wrong_token_refused(self):
        self.ready()
        with self.assertRaises(ValueError):self.manager.approve('test-update','wrong','Human approved')

    def test_modified_candidate_invalidates_approval(self):
        p,app=self.ready();(app/'Contents/MacOS/Horizon Downloader').write_text('tampered')
        with self.assertRaises(ValueError):self.manager.approve('test-update')

    def test_active_changed_refused(self):
        self.ready();(self.app/'Contents/MacOS/Horizon Downloader').write_text('different active')
        with self.assertRaises(ValueError):self.manager.approve('test-update')

    def test_missing_mandatory_test_refused(self):
        p,app=self.ready();report=m.load(p/'validation.json');report['checks']['mlx']=False;m.atomic(p/'validation.json',report)
        with self.assertRaises(ValueError):self.manager.approve('test-update')

    def test_changed_distribution_refuses_promotion(self):
        p,app=self.ready();d=Path(m.load(p/'candidate.json')['distribution']);(d/'test.dmg').write_text('changed')
        with self.assertRaises(ValueError):self.manager.approve('test-update')

    def test_source_changed_after_build_requires_rebuild(self):
        p,app=self.ready();(p/'source/code.py').write_text('print("new unbuilt code")\n')
        self.manager.git('add','code.py',source=p/'source')
        self.manager.git('commit','-qm','new code after build',source=p/'source')
        with self.assertRaisesRegex(ValueError,'rebuild'):self.manager.validate('test-update')

    def test_unverified_distribution_refused(self):
        p,app=self.ready();r=m.load(p/'package-validation.json');r['ok']=False;m.atomic(p/'package-validation.json',r)
        with self.assertRaises(ValueError):self.manager.approve('test-update')

    def test_candidate_packaging_receives_canonical_project_root(self):
        p,app=self.ready();calls=[]
        def invoke(args,**kwargs):
            self.assertEqual(kwargs['env']['HORIZONTE_PROJECT_ROOT'],str(self.root));calls.append(list(map(str,args)))
            return ''
        with patch.object(m,'run',side_effect=invoke):self.manager.package('test-update')
        self.assertEqual(len(calls),2)
        self.assertIn(str(p/'source/tools/macos/package_release.py'),calls[0])

    def test_live_application_is_not_killed_or_replaced(self):
        self.ready();plan=self.manager.approval_plan('test-update');self.real_run=m.run
        def wrapper(args,**kwargs):
            if str(args[0])=='/bin/ps':return str(self.app/'Contents/MacOS/Horizon Downloader')+'\n'
            return self.real_run(args,**kwargs)
        with patch.object(m,'run',side_effect=wrapper):
            with self.assertRaises(ValueError):self.manager.approve('test-update',plan['confirmation_token'],'Human approved')
        self.assertEqual(self.original,m.identity(self.app))

    def test_failed_validation_rolls_back_and_retains_failed_candidate(self):
        self.ready();plan=self.manager.approval_plan('test-update');self.real_run=m.run;self.fail_validation=True
        with patch.object(m,'run',side_effect=self.promotion_run):
            with self.assertRaises(ValueError):self.manager.approve('test-update',plan['confirmation_token'],'Human approved')
        self.assertEqual(m.identity(self.app),self.original)
        self.assertTrue((self.manager.candidate('test-update')/'failed-promoted/Horizon Downloader.app').exists())
        self.assertEqual(m.load(self.root/'management/state.json'),self.state)
        self.assertFalse(self.manager.git('tag','--list','macos-approved-test-update').strip())

    def test_authorized_promotion_retains_verified_previous_app(self):
        p,app=self.ready();new=m.identity(app);plan=self.manager.approval_plan('test-update');self.real_run=m.run
        with patch.object(m,'run',side_effect=self.promotion_run):result=self.manager.approve('test-update',plan['confirmation_token'],'Human approved in test')
        self.assertTrue(result['ok']);self.assertEqual(m.identity(self.app),new)
        self.assertEqual(m.identity(Path(result['recovery']['path'])),self.original)
        self.assertEqual(m.load(p/'candidate.json')['status'],'approved');self.assertFalse(app.exists())
        self.assertTrue(self.manager.git('tag','--list','macos-approved-test-update').strip())


if __name__=='__main__':unittest.main()

class SharedTrackedManifest(unittest.TestCase):
    def test_manifest_preserved_models_linked_and_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/'original';target=p/'candidate';source.mkdir();target.mkdir()
            (source/'manifest.json').write_text('same');(target/'manifest.json').write_text('same')
            (source/'weights').mkdir();(source/'weights/model').write_bytes(b'owned')
            m.share_resource(source,target)
            self.assertFalse((target/'manifest.json').is_symlink());self.assertTrue((target/'weights').is_symlink())
            self.assertEqual((target/'weights/model').read_bytes(),b'owned')
            (target/'manifest.json').write_text('changed')
            with self.assertRaises(ValueError):m.share_resource(source,target)
