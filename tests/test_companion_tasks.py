import json
import time
from pathlib import Path
import unittest
from unittest.mock import patch
import test_companion_queue as base
request=base.request
from companion.protocol import validate
from app.companion_tasks import task_snapshot,handle_task
from app.download_queue import DownloadQueue

class CompanionTasks(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    setUp=base.CompanionQueue.setUp
    tearDown=base.CompanionQueue.tearDown
    def task_request(self,command,identity,request_id='d'*32):
        return validate(dict(v=1,id=request_id,created=int(time.time()),command=command,task_id=identity))
    def add_task(self):return self.bridge.handle(request(url='https://example.invalid/owned'))['task_ids'][0]
    def test_auto_default_idle_and_minimized_uses_existing_worker(self):
        q=self.w.download_queue;q.user_paused=False;self.w.showMinimized()
        with patch.object(self.w,'start_job') as worker:
            identity=self.add_task();self.app.processEvents()
        self.assertEqual(q.active_id,identity);worker.assert_called_once()
        self.assertEqual(worker.call_args.args[0]['action'],'analyze')
        self.assertTrue(self.w.isMinimized())
    def test_disabled_and_manual_pause_do_not_start(self):
        # r6 revisão: the "auto start" preference no longer holds tasks (the queue always starts);
        # only a programmatic pause (user_paused, no longer reachable from the interface) still waits.
        for enabled,paused in (('1',True),):
            self.w.store.set('companion_auto_start',enabled);q=self.w.download_queue;q.user_paused=paused
            with patch.object(self.w,'start_job') as worker:
                self.bridge.handle(request(url='https://example.invalid/held',identity=('e' if enabled=='0' else 'f')*32));self.app.processEvents()
            worker.assert_not_called();self.assertFalse(q.auto_run)
        self.assertFalse(any(i.get('companion_hold') for i in q.model.items))
    def test_disabled_add_does_not_stop_active_worker_or_bypass_hold(self):
        q=self.w.download_queue;first=self.add_task();q.model.update(first,companion_hold=False);q.model.begin();q.active_id=first;q.auto_run=True;q.user_paused=False
        self.w.store.set('companion_auto_start','0')
        second=self.bridge.handle(request(identity='e'*32))['task_ids'][0]
        self.assertTrue(q.auto_run);self.assertEqual(q.active_id,first)
        q.model.update(first,status='completed');q.active_id=None
        # r6 revisão: nothing is held any more - the next task starts after the active one
        self.assertEqual(q.model.begin()['id'],second)
    def test_start_releases_hold_in_fifo_order_and_persists_preference(self):
        q=self.w.download_queue;first=self.add_task();self.w.companion_auto.setChecked(False)
        self.assertEqual(self.w.store.get('companion_auto_start'),'0')
        q.user_paused=True;q.toggle()
        self.assertEqual(q.model.begin()['id'],first)
        self.assertEqual(self.w.store.get('queue_user_paused'),'0')
        restored=DownloadQueue(q.model.path);self.assertEqual(len(restored.items),1)
    def test_status_matches_worker_phases_and_indeterminate_values(self):
        identity=self.add_task();q=self.w.download_queue;q.model.update(identity,status='running');q.active_id=identity
        for phase,state in [('analyzing','analyzing'),('prepared','waiting'),('downloading','downloading'),('processing','processing')]:
            q.phase=phase;q.model.get(identity)['percent']=37.8
            result=task_snapshot(self.w,q.model.get(identity));self.assertEqual(result['state'],state)
            self.assertEqual(result['percent'],37.8 if state=='downloading' else None)
        q.phase='downloading';q.model.get(identity)['percent']=float('nan');self.assertIsNone(task_snapshot(self.w,q.model.get(identity))['percent'])
    def test_analysis_never_exposes_complete_actions(self):
        identity=self.add_task();q=self.w.download_queue;q.active_id=identity;q.phase='analyzing';q.model.update(identity,status='running')
        snapshot=task_snapshot(self.w,q.model.get(identity));self.assertFalse(snapshot['available']);self.assertNotIn('play',snapshot['actions'])
    def completed(self):
        identity=self.add_task();file=Path(self.temp.name)/'owned.mp4';file.write_bytes(b'own media')
        verification=dict(decoded_without_errors=True,bytes=file.stat().st_size)
        self.w.store.record_verified('owned','Owned title',file,verification,dict(source_url='https://example.invalid/owned',content_type='video',format='mp4'))
        self.w.download_queue.model.update(identity,status='completed',path=str(file),size_bytes=file.stat().st_size)
        return identity,file
    def test_verified_actions_use_only_registered_media_and_missing_files(self):
        identity,file=self.completed()
        with patch('app.companion_tasks.reveal_file') as reveal,patch('app.companion_tasks.QDesktopServices.openUrl',return_value=True) as play:
            for command in ('reveal','play'):self.assertTrue(self.bridge.handle(self.task_request(command,identity))['ok'])
        self.assertEqual(reveal.call_args.args[0],file);play.assert_called_once()
        file.unlink()
        self.assertEqual(self.bridge.handle(self.task_request('play',identity))['code'],'FILE_UNAVAILABLE')
        self.assertNotIn('play',task_snapshot(self.w,self.w.download_queue.model.get(identity))['actions'])
    def test_no_arbitrary_path_or_program_can_be_opened(self):
        identity=self.add_task();file=Path(self.temp.name)/'not-media.exe';file.write_bytes(b'x')
        self.w.download_queue.model.update(identity,status='completed',path=str(file))
        self.assertEqual(self.bridge.handle(self.task_request('play',identity))['code'],'FILE_UNAVAILABLE')
        with self.assertRaises(ValueError):validate(dict(self.task_request('play',identity),path=str(file)))
    def test_verified_playlist_folder_has_reveal_but_no_play_action(self):
        identity,file=self.completed();q=self.w.download_queue
        q.model.update(identity,path=str(file.parent),manifest=str(Path(self.temp.name)/'playlist.json'))
        snapshot=task_snapshot(self.w,q.model.get(identity))
        self.assertTrue(snapshot['available']);self.assertFalse(snapshot['missing'])
        self.assertIn('reveal',snapshot['actions']);self.assertNotIn('play',snapshot['actions'])
        self.assertIsNone(snapshot['size_bytes'])
        with patch('app.explorer.reveal',return_value=dict(opened=True,focused=False)) as opened:
            self.assertTrue(self.bridge.handle(self.task_request('reveal',identity))['ok'])
        opened.assert_called_once_with(file.parent)
    def test_retry_is_durable_idempotent_and_reextracts(self):
        identity=self.add_task();self.w.download_queue.model.update(identity,status='failed')
        req=self.task_request('retry',identity);one=self.bridge.handle(req);two=self.bridge.handle(req)
        self.assertEqual(one['task_ids'],two['task_ids']);self.assertTrue(two['duplicate'])
        self.assertEqual(self.w.download_queue.model.get(one['task_ids'][0])['job']['action'],'queued_download')
    def test_cancel_pending_persists_without_deleting_task(self):
        identity=self.add_task();self.assertTrue(self.bridge.handle(self.task_request('cancel',identity))['ok'])
        self.assertEqual(self.w.download_queue.model.get(identity)['status'],'cancelled')
    def test_existing_tasks_do_not_start_when_window_reopens(self):
        self.add_task();self.assertFalse(self.w.download_queue.auto_run)
        self.w.download_queue.model=DownloadQueue(self.w.download_queue.model.path)
        with patch.object(self.w,'start_job') as worker:self.app.processEvents()
        worker.assert_not_called()
