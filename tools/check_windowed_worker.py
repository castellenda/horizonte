"""Actual Qt QProcess IPC, transfer and cancellation against a windowed worker.

Uses owned media and loopback HTTP, never an external platform.
"""
import functools
import datetime
import http.server
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pefile
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from app.ui import Window
from app.catalog import automatic_selection
from app.paths import media_tools

EXE = ROOT/'dist/HorizonteDownloader-0.7/HorizonteDownloader-0.7.exe'
reports = ROOT/'data/windowed-worker-check'
base = reports/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
base.mkdir(parents=True, exist_ok=True)
os.environ.update(QT_QPA_PLATFORM='offscreen', DOWNLOADER_DATA=str(base/'state'))
assert pefile.PE(str(EXE), fast_load=True).OPTIONAL_HEADER.Subsystem == 2
ffmpeg, _ = media_tools()
source = base/'owned.mp4'
result = subprocess.run([str(ffmpeg),'-nostdin','-v','error','-y','-i',str(ROOT/'data/validation-0.7/sources/v720-25.mp4'),
                         '-i',str(ROOT/'data/validation-0.7/sources/audio.m4a'),'-c','copy',str(source)],
                        capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60)
assert result.returncode == 0, result.stderr

slow = False
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def copyfile(self, source, outputfile):
        try:
            while block := source.read(256 if slow else 65536):
                outputfile.write(block); outputfile.flush()
                if slow: time.sleep(.08)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

server = http.server.ThreadingHTTPServer(('127.0.0.1',0), functools.partial(Handler, directory=str(base)))
thread = threading.Thread(target=server.serve_forever,daemon=True); thread.start()
url = f'http://127.0.0.1:{server.server_port}/owned.mp4'
app = QApplication([])
unexpected = []
def unhandled(kind, value, traceback):
    unexpected.append(str(value))
    app.exit(3)
sys.excepthook = unhandled
window = Window()
events = []
original = window.handle_event
cancel_mode = False
cancel_scheduled = False


def handle(event):
    global cancel_scheduled
    events.append(event)
    original(event)
    if (cancel_mode and not cancel_scheduled and event['event']=='progress'
            and event.get('status')=='downloading' and event.get('downloaded',0)>0):
        cancel_scheduled = True
        QTimer.singleShot(0, window.cancel)


window.handle_event = handle


def run(job):
    events.clear()
    window.pending_url = job['url']
    # Same Window.start_job code as the packaged GUI, pointing at the actual
    # windowed executable. QProcess owns the redirected Windows pipes.
    with patch.object(sys,'frozen',True,create=True), patch.object(sys,'executable',str(EXE)):
        window.start_job(job)
    deadline = time.monotonic()+60
    poll = QTimer()
    def check():
        if not window.busy(): app.quit()
        elif time.monotonic()>deadline:
            window.cancel(); app.exit(2)
    poll.timeout.connect(check); poll.start(20)
    code = app.exec(); poll.stop()
    assert code == 0 and not unexpected, f'Worker timed out or UI exception: {unexpected}'
    return list(events)


try:
    invalid = run({'action':'analyze','url':'invalid'})
    assert any(e['event']=='error' and e.get('detail') for e in invalid)
    analysis = run({'action':'analyze','url':url,'scope':'video'})
    catalog = next(e['catalog'] for e in analysis if e['event']=='catalog')
    _, plan = automatic_selection(catalog,'video','mp4')
    download = dict(action='download',url=url,kind='video',container='mp4',plan=plan,destination=str(base/'complete'))
    transfer = run(download)
    complete = next(e for e in transfer if e['event']=='complete')
    assert complete['verification']['decoded_without_errors']
    assert complete['verification']['video'] and complete['verification']['audio']
    assert window.open_button.isEnabled() and window.folder_button.isEnabled()
    assert any(e['event']=='progress' for e in transfer)
    assert any(e['event']=='stage' and 'Verificando' in e['message'] for e in transfer)
    slow = True; cancel_mode = True
    cancelled = run(dict(download,destination=str(base/'cancelled')))
    assert cancel_scheduled and window.cancelled
    assert not any(e['event']=='complete' for e in cancelled)
    assert 'Cancelado' in window.stage.text()
    report = dict(windows_gui_pe_subsystem=2, qt_qprocess_redirected_worker=True,
                  structured_error_and_traceback=True, real_loopback_transfer=True,
                  progress_and_postprocessing_events=True, verification=complete['verification'],
                  open_actions_enabled=True, cancel_during_actual_transfer=True,
                  cancellation_reports_no_success=True, external_download=False)
    (reports/'report.json').write_text(json.dumps(report,indent=2), encoding='utf-8')
    print(json.dumps(report,indent=2))
finally:
    if window.busy(): window.cancel()
    window.close(); server.shutdown(); server.server_close(); thread.join()
