import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from PySide6.QtWidgets import QApplication
from companion.protocol import fingerprint,validate
from app.download_queue import DownloadQueue
from app.ui import Window
from app.companion_bridge import CompanionServer

def request(command='enqueue',url='https://vimeo.com/826026805?fi=pl&fe=sh',identity='b'*32):
    return dict(v=1,id=identity,created=int(time.time()),command=command,url=url)

class CompanionQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,DOWNLOADER_DATA=self.temp.name);self.env.start()
        self.w=Window();self.w.download_queue.user_paused=True
        self.bridge=SimpleNamespace()
        # Call the pure command handler without opening a socket in unit tests.
        self.bridge.window=self.w;self.bridge.connections=0
        self.bridge.handle=lambda request:CompanionServer.handle(self.bridge,request)
    def tearDown(self):
        self.w.download_queue.auto_run=False;self.w.download_queue.active_id=None;self.w._closing=True;self.w.close();self.app.processEvents();self.env.stop();self.temp.cleanup()
    def test_atomic_receipt_survives_restart_and_clear_without_new_task(self):
        r=request();first=self.bridge.handle(validate(r));q=self.w.download_queue
        self.assertTrue(first['ok']);self.assertFalse(first['duplicate'])
        saved=json.loads(q.model.path.read_text());self.assertIn(r['id'],saved['external_receipts']);self.assertEqual(len(saved['items']),1)
        q.model=DownloadQueue(q.model.path);second=self.bridge.handle(validate(r))
        self.assertTrue(second['duplicate']);self.assertEqual(first['task_ids'],second['task_ids']);self.assertEqual(len(q.model.items),1)
        q.model.remove_records(first['task_ids']);third=self.bridge.handle(validate(r))
        self.assertTrue(third['duplicate']);self.assertFalse(q.model.items)
    def test_request_id_conflict_does_not_enqueue(self):
        r=request();self.bridge.handle(r)
        with self.assertRaisesRegex(ValueError,'REQUEST_CONFLICT'):self.bridge.handle(dict(r,url='https://example.invalid/different'))
        self.assertEqual(len(self.w.download_queue.model.items),1)
    def test_default_preferences_copied_and_add_during_active_is_serial(self):
        q=self.w.download_queue;self.w.download_workspace.defaults.destination.setText(str(Path(self.temp.name)/'chosen'))
        one=self.bridge.handle(request());q.model.update(one['task_ids'][0],companion_hold=False);q.model.begin();q.active_id=one['task_ids'][0]
        two=self.bridge.handle(request(identity='c'*32));self.assertTrue(two['ok'])
        self.assertEqual(sum(i['status']=='running' for i in q.model.items),1)
        self.assertEqual(q.model.items[1]['job']['destination'],self.w.download_workspace.defaults.destination.text())
        self.assertIsNone(q.model.begin())
    def test_open_never_extracts_or_downloads(self):
        with patch('app.companion_bridge.focus_window'),patch.object(self.w,'start_job') as start:
            result=self.bridge.handle(request('open'))
        self.assertEqual(result['code'],'OPENED');self.assertEqual(self.w.url.text(),request()['url'])
        self.assertEqual(self.w.pages.currentIndex(),0);self.assertFalse(self.w.auto_timer.isActive())
        self.assertFalse(self.w.download_queue.model.items);start.assert_not_called()
    def test_mixed_video_playlist_requires_explicit_choice(self):
        result=self.bridge.handle(request(url='https://www.youtube.com/watch?v=test&list=PLtest'))
        self.assertEqual(result['code'],'CHOICE_REQUIRED');self.assertFalse(self.w.download_queue.model.items)

    def test_external_enqueue_updates_visible_rows_without_starting_worker(self):
        q=self.w.download_queue;q.user_paused=False
        self.w.store.set('companion_auto_start','0')
        with patch.object(self.w,'start_job') as start:
            result=self.bridge.handle(request(url='https://example.invalid/visible-queue'))
            self.app.processEvents()
        self.assertTrue(result['ok']);self.assertEqual(result['pending'],1)
        self.assertEqual(q.table.rowCount(),1);self.assertFalse(q.user_paused)
        self.assertFalse(q.auto_run);self.assertIsNone(q.active_id)
        self.assertEqual(q.model.items[0]['status'],'pending');start.assert_not_called()
