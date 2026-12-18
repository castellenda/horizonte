import hashlib,json,time,uuid,unittest,sys
from pathlib import Path
from unittest.mock import patch
import test_companion_queue as base
from test_transcription_project import example
from companion.protocol import validate,encode
from app import transcription_project as projects
from app.companion_transcription import CompanionTranscriptions


def request(command='transcribe',**values):
    return validate(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**values))

class TranscriptionCompanion(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    setUp=base.CompanionQueue.setUp
    tearDown=base.CompanionQueue.tearDown
    @unittest.skipUnless(sys.platform=='darwin','macOS Companion processing default')
    def test_macos_companion_defaults_auto_without_changing_ui_selection(self):
        page=self.w.transcription_page
        page.device.setCurrentIndex(page.device.findData('cpu'))
        for speakers,timecodes in ((False,False),(False,True),(True,False),(True,True)):
            result,start=self.start(speakers,timecodes)
            self.assertTrue(result['ok'])
            self.assertEqual(start.call_args.kwargs['job']['device'],'auto')
            self.assertEqual(page.device.currentData(),'cpu')
            self.assertEqual(bool(start.call_args.kwargs['job'].get('advanced')),speakers or timecodes)

    def start(self,speakers=False,timecodes=False):
        page=self.w.transcription_page
        if speakers or timecodes:
            try:
                from app.advanced_runtime import configuration;configuration(require_diarization=speakers)
            except (ValueError,OSError,KeyError) as exc:self.skipTest('r6: advanced runtime not installed here: '+str(exc)[:80])
        def launch(**kwargs):page.process=object()
        with patch.object(page,'start',side_effect=launch) as start:
            result=self.bridge.handle(request(url='https://example.invalid/media.mp4',speakers=speakers,timecodes=timecodes))
        page.process=None
        return result,start
    def test_flags_use_same_worker_and_preserve_preferences(self):
        page=self.w.transcription_page;before=(page.identify_speakers.isChecked(),page.include_timecodes.isChecked(),page.destination.text(),self.w.store.get('transcription_destination'))
        for speakers,timecodes in ((False,False),(False,True),(True,False),(True,True)):
            result,start=self.start(speakers,timecodes);self.assertTrue(result['ok']);kwargs=start.call_args.kwargs
            self.assertTrue(kwargs['external']);job=kwargs['job'];self.assertEqual(bool(job.get('advanced')),speakers or timecodes)
            if speakers or timecodes:self.assertEqual((job['advanced_options']['speakers'],job['advanced_options']['timecodes']),(speakers,True))  # r6: timestamps always kept
            self.assertEqual(before,(page.identify_speakers.isChecked(),page.include_timecodes.isChecked(),page.destination.text(),self.w.store.get('transcription_destination')))
    def test_busy_manual_or_companion_cannot_be_replaced(self):
        page=self.w.transcription_page;page.process=object()
        try:
            with patch.object(page,'start') as start:
                result=self.bridge.handle(request(url='https://example.invalid/x',speakers=False,timecodes=False))
            self.assertEqual(result['code'],'TRANSCRIPTION_BUSY');start.assert_not_called()
        finally:page.process=None
    def test_independent_download_and_error_states(self):
        first=self.bridge.handle(base.request());qid=first['task_ids'][0];q=self.w.download_queue
        q.model.update(qid,status='running');q.active_id=qid
        result,_=self.start();manager=self.w.companion_transcriptions;tid=result['task_id']
        manager.worker_event(tid,dict(event='transcription_progress',percent=37.5));manager.worker_event(tid,dict(event='error',message='controlled AI failure'));manager.finished(tid,1,False)
        self.assertEqual(q.active_id,qid);self.assertEqual(q.model.get(qid)['status'],'running')
        result,_=self.start();tid=result['task_id'];manager.worker_event(tid,dict(event='transcription_progress',percent=61))
        q.model.update(qid,status='failed');self.assertEqual(manager.tasks[tid]['percent'],61);self.assertIsNone(manager.tasks[tid]['error'])
    def test_receipt_is_durable_and_conflicting_replay_rejected(self):
        page=self.w.transcription_page;r=request(url='https://example.invalid/x',speakers=False,timecodes=False)
        with patch.object(page,'start',side_effect=lambda **k:setattr(page,'process',object())):
            result=self.bridge.handle(r)
        page.process=None;manager=self.w.companion_transcriptions
        self.assertEqual(json.loads(manager.path.read_text(encoding='utf-8'))['receipts'][r['id']]['task_id'],result['task_id'])
        again=self.bridge.handle(r);self.assertTrue(again['duplicate']);self.assertEqual(again['task_id'],result['task_id'])
        with self.assertRaisesRegex(ValueError,'REQUEST_CONFLICT'):self.bridge.handle(dict(r,url='https://example.invalid/other'))
        restored=CompanionTranscriptions(self.w);self.assertEqual(restored.tasks[result['task_id']]['state'],'interrupted')
    def test_language_and_playlist_rejected_before_worker(self):
        page=self.w.transcription_page;page.language.addItem('English','en');page.language.setCurrentIndex(page.language.findData('en'))
        with patch.object(page,'start') as start:
            result=self.bridge.handle(request(url='https://example.invalid/x',speakers=True,timecodes=False))
            self.assertEqual(result['code'],'ADVANCED_LANGUAGE_UNSUPPORTED')
            result=self.bridge.handle(request(url='https://www.youtube.com/playlist?list=PL123',speakers=False,timecodes=False))
            self.assertEqual(result['code'],'INDIVIDUAL_VIDEO_REQUIRED')
        start.assert_not_called()
    def result(self):
        result,_=self.start(True,True);manager=self.w.companion_transcriptions;task=manager.tasks[result['task_id']]
        project=example();project['id']=task['id'];directory=Path(self.temp.name)/'transcription/projects'/task['id'];directory.mkdir(parents=True)
        projects.save(project,directory/'project.json');destination=Path(task['job']['destination']);destination.mkdir(parents=True,exist_ok=True)
        output=destination/(task['id']+'.txt');output.write_text('real export',encoding='utf-8')
        manager.worker_event(task['id'],dict(event='complete',paths=[str(output)]));self.assertNotEqual(task['state'],'completed')
        manager.finished(task['id'],0,False);self.assertEqual(task['state'],'completed')
        return manager,task,project,directory
    def test_complete_verifies_exports_and_project_before_success(self):
        result,_=self.start();manager=self.w.companion_transcriptions;task=manager.tasks[result['task_id']]
        manager.worker_event(task['id'],dict(event='complete',paths=['missing.txt']));manager.finished(task['id'],0,False)
        self.assertEqual(task['state'],'failed');self.assertIsNone(task['percent']);self.assertFalse(manager.snapshot(task)['actions'])
    def test_full_unicode_copy_has_snapshot_and_bounded_frames(self):
        manager,task,project,directory=self.result()
        projects.edit_text(project,'1','fala 🙂 \n' * 20000)
        projects.save(project,directory/'project.json');expected=projects.render(project,True,True)[0]
        cursor=0;token=None;parts=[]
        while True:
            r=dict(cursor=cursor,**({'copy_token':token} if token else {}));chunk=manager.text_chunk(task,r)
            self.assertLess(len(encode(chunk)),65540);parts.append(chunk['text']);token=chunk['copy_token'];cursor=chunk['next_cursor']
            if cursor is None:break
        self.assertEqual(''.join(parts),expected);self.assertEqual(chunk['sha256'],hashlib.sha256(expected.encode()).hexdigest());self.assertGreater(len(parts),10)
        with self.assertRaisesRegex(ValueError,'COPY_EXPIRED'):manager.text_chunk(dict(task,id='f'*32),dict(cursor=0,copy_token=token))
    def test_open_result_loads_correct_project_without_starting(self):
        manager,task,_,_=self.result()
        with patch('app.companion_bridge.focus_window'),patch.object(self.w.transcription_page,'start') as start:
            result=manager.handle(request('transcript_open',task_id=task['id']),{})
        self.assertTrue(result['ok']);self.assertEqual(self.w.transcription_page.project['id'],task['id']);start.assert_not_called()
    def test_protocol_options_are_strict_and_command_specific(self):
        for values in (dict(command='ping',speakers=True),dict(command='transcribe',url='https://example.invalid',speakers=1,timecodes=False),dict(command='transcript_text',task_id='a'*32,cursor=True),dict(command='status',task_id='a'*32,copy_token='b'*32)):
            with self.assertRaises(ValueError):request(**values)

    def test_switching_advanced_to_simple_discards_old_speaker_controls(self):
        manager,task,project,directory=self.result();page=self.w.transcription_page
        page.load_project(directory/'project.json');page.focus_identifiers(['4'])
        self.assertTrue(page.assignment_buttons)
        document=project['document'];document['speakers']={};document['diarization']=dict(turns=[],exclusive_turns=[])
        for row in document['segments']:row.update(speaker_id=None,candidates=[],words=[],ambiguous=False,overlap=False)
        simple=projects.create(document,dict(file='local.wav'),dict(speakers=False,timecodes=False))
        target=Path(self.temp.name)/'simple.json';projects.save(simple,target);page.load_project(target);page.update_layout_size()
        self.assertFalse(page.assignment_buttons);self.assertEqual(page.project['id'],simple['id'])
