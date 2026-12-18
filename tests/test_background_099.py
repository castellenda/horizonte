import copy,json,time
from pathlib import Path
from unittest.mock import patch
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QSystemTrayIcon,QMessageBox
from app.background import BackgroundController
from app.download_queue import DownloadQueue
from companion.native_host import verified_exchange
import test_companion_queue as base


class Background099(base.CompanionQueue):
    def lifecycle(self):
        if not hasattr(self.w,'lifecycle'):self.w.lifecycle=BackgroundController(self.w)
        return self.w.lifecycle
    def tearDown(self):
        if hasattr(self.w,'lifecycle'):self.w.lifecycle.dispose()
        super().tearDown()

    def test_close_hides_without_touching_workers_or_persisted_queue(self):
        q=self.w.download_queue;self.bridge.handle(base.request());before=copy.deepcopy(q.model.items)
        life=self.lifecycle();self.w.show()
        with patch.object(QSystemTrayIcon,'isSystemTrayAvailable',return_value=True),patch.object(self.w,'cancel') as cancel:
            event=QCloseEvent();life.close_request(event)
        self.assertFalse(event.isAccepted());self.assertFalse(self.w.isVisible());cancel.assert_not_called()
        self.assertEqual(q.model.items,before);self.assertFalse(self.w._closing);self.assertTrue(life.tray.isVisible())
        self.assertEqual(len(self.w.findChildren(QSystemTrayIcon)),1)

    def test_restore_pause_and_session_preferences(self):
        life=self.lifecycle();q=self.w.download_queue;q.auto_run=False;q.user_paused=True
        life.activated(QSystemTrayIcon.ActivationReason.DoubleClick);self.assertTrue(self.w.isVisible())
        life.toggle_queue();self.assertTrue(q.auto_run);self.assertFalse(q.user_paused)
        life.toggle_queue();self.assertFalse(q.auto_run);self.assertTrue(q.user_paused)
        self.assertEqual(self.w.store.get('queue_user_paused'),'1')
        self.w.background_close.setChecked(False);self.assertEqual(self.w.store.get('background_on_close'),'0')

    def test_hidden_enqueue_auto_disabled_and_manual_pause_never_restore(self):
        life=self.lifecycle();self.w.hide();self.w.store.set('companion_auto_start','0')
        result=self.bridge.handle(base.request());self.assertTrue(result['persisted']);self.assertFalse(self.w.isVisible())
        self.assertIsNone(self.w.download_queue.active_id)
        self.w.store.set('companion_auto_start','1');self.w.download_queue.user_paused=True
        result=self.bridge.handle(base.request(identity='c'*32));self.assertEqual(result['queue_state'],'paused')
        self.assertFalse(self.w.isVisible());self.assertEqual(len(DownloadQueue(self.w.download_queue.model.path).items),2)

    @__import__('unittest').skipUnless(__import__('sys').platform=='win32','r6: Windows-only (ctypes.windll)')
    def test_background_identity_accepted_only_for_real_application_capability(self):
        path=Path('HorizonteDownloader-0.9.9.exe').resolve()
        identity=dict(ok=True,connected=True,main_application=True,visible=False,application=str(path),pid=123,capabilities=['background'])
        request=base.request()
        with patch('companion.native_host.exchange',side_effect=[identity,dict(ok=True,code='ACCEPTED')]),patch('ctypes.windll.user32.AllowSetForegroundWindow') as focus:
            result=verified_exchange(request,path)
        self.assertTrue(result['ok']);focus.assert_not_called()

    def test_exit_cancel_confirmation_does_not_destroy_queue_or_ipc(self):
        life=self.lifecycle();self.w.process=object()
        try:
            with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.No),patch.object(self.w,'cancel') as cancel:
                life.request_exit()
            self.assertFalse(life.exiting);self.assertFalse(self.w._closing);cancel.assert_not_called()
        finally:self.w.process=None

    def test_startup_keeps_old_pending_and_pause_without_scheduling(self):
        q=self.w.download_queue;self.bridge.handle(base.request());loaded=DownloadQueue(q.model.path)
        self.assertEqual(loaded.items[0]['status'],'pending');self.assertIsNone(loaded.active)
        self.assertFalse(q.auto_run)
