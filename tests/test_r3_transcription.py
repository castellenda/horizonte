"""r3: ETA during the advanced pipeline and a cancel that always stops the engine tree."""
import os, sys, tempfile, time, unittest, uuid
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QProcess
from PySide6.QtTest import QTest


class TranscriptionR3(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'DOWNLOADER_DATA': self.temp.name}); self.env.start()
        from app.ui import Window
        self.w = Window(); self.p = self.w.transcription_page

    def tearDown(self):
        self.w._closing = True; self.w.thumbnails.close(); self.w.store.db.close(); self.w.deleteLater()
        self.app.processEvents(); self.env.stop(); self.temp.cleanup()

    def test_eta_from_stage_start_not_zero_with_bursty_events(self):
        p = self.p; p.started = 1.0; p.result = False; clock = [100.0]
        with patch('app.transcription_view.time.monotonic', lambda: clock[0]):
            p.handle_event(dict(event='advanced_progress', stage='transcription', percent=5))
            for percent in (6, 7, 8):          # burst: same instant (old code -> 0:00)
                p.handle_event(dict(event='advanced_progress', stage='transcription', percent=percent))
            clock[0] = 110.0                    # 10 s later at 20 %
            p.handle_event(dict(event='advanced_progress', stage='transcription', percent=20))
            clock[0] = 110.0                    # another burst at the same instant
            p.handle_event(dict(event='advanced_progress', stage='transcription', percent=21))
        self.assertIsNotNone(p.eta)
        # 15 % in 10 s -> ~53 s left for 79 %; must be a real, positive estimate
        self.assertGreater(p.eta, 30); self.assertLess(p.eta, 90)

    def test_cancel_stops_a_hung_engine_and_its_children(self):
        import psutil
        p = self.p; p.task_id = uuid.uuid4().hex
        from app.transcription import task_directory
        task_directory(p.task_id).mkdir(parents=True, exist_ok=True)
        p.job_path = Path(self.temp.name) / 'job.json'; p.job_path.write_text('{}')
        process = QProcess(p)
        # Engine that ignores the cancel marker and spawns a child that also hangs.
        process.start(sys.executable, ['-c', 'import subprocess,time,sys;subprocess.Popen([sys.executable,"-c","import time;time.sleep(120)"]);time.sleep(120)'])
        self.assertTrue(process.waitForStarted(5000))
        process.finished.connect(p.finished)
        p.process = process; p.lock(True)
        QTest.qWait(800)
        children = psutil.Process(process.processId()).children(recursive=True)
        self.assertTrue(children)
        p.cancel()
        deadline = time.monotonic() + 12
        while p.process is not None and time.monotonic() < deadline: QTest.qWait(100)
        self.assertIsNone(p.process, 'page still busy after cancel')
        QTest.qWait(300)
        self.assertFalse(any(child.is_running() and child.status() != psutil.STATUS_ZOMBIE for child in children))
        self.assertTrue(p.start_button.isEnabled())


if __name__ == '__main__':
    unittest.main()
