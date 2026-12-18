"""v1.0.6.1: analysing a link while a download runs.

The worker process of the window is busy with the queue's download, so a second worker runs only the
analysis ("analyze" job, same code, same options). Its result is given to the window as if it came
from the main worker (catalog / playlist / error), so the options, the queue and everything after it
are the ones that already exist. Nothing here downloads."""
import json, sys, uuid
from pathlib import Path

from PySide6.QtCore import QObject, QProcess

from .paths import data_dir, root


class SideAnalysis(QObject):
    def __init__(self, window, job):
        super().__init__(window); self.window = window; self.job = dict(job); self.buffer = ''; self.received = False
        jobs = data_dir() / 'jobs'; jobs.mkdir(exist_ok=True)
        self.path = jobs / ('side-' + uuid.uuid4().hex + '.json'); self.path.write_text(json.dumps(self.job), encoding='utf-8')
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self.read)
        self.process.readyReadStandardError.connect(lambda: self.window.log.appendPlainText(bytes(self.process.readAllStandardError()).decode('utf-8', 'replace')))
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(lambda error: error == QProcess.ProcessError.FailedToStart and self.finished(-1))
        args = ['--worker', str(self.path)]
        if not getattr(sys, 'frozen', False): args.insert(0, str(root() / 'main.py'))
        self.process.start(sys.executable, args)

    def running(self):
        return self.process is not None and self.process.state() != QProcess.ProcessState.NotRunning

    def read(self):
        if self.process is None: return
        self.buffer += bytes(self.process.readAllStandardOutput()).decode('utf-8', 'replace')
        while '\n' in self.buffer:
            line, self.buffer = self.buffer.split('\n', 1)
            try: event = json.loads(line)
            except ValueError: continue
            if event.get('event') in ('catalog', 'playlist', 'error'): self.received = True
            self.window.side_event(self, event)

    def finished(self, code, *unused):
        if self.process is None: return
        self.read(); process = self.process; self.process = None; process.deleteLater()
        self.path.unlink(missing_ok=True)
        self.window.side_finished(self, self.received)

    def cancel(self):
        if self.process is not None: self.process.kill()
