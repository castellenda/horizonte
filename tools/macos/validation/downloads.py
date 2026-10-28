"""Local integration checks against the real RC6 Qt window and QProcess workers."""
import os, sys, json, time, threading, subprocess, traceback
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path('/Users/castellen/Developer/Horizonte-Downloader')
SOURCE = Path(sys._MEIPASS)
BASE = ROOT / 'logs/macos-v1-tests/downloads'
BASE.mkdir(exist_ok=True)
os.environ['DOWNLOADER_DATA'] = str(BASE / 'state')
os.environ['PATH'] = str(SOURCE/'bin')+':/usr/bin:/bin:/usr/sbin:/sbin'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.path.insert(0, str(SOURCE))
from PySide6.QtWidgets import QApplication
from app.ui import Window, STYLE
from app.storage import Store
from app.runtime import diagnostics

results = {}
fixture = BASE / 'owned-fixture.mp4'
if not fixture.exists():
    subprocess.run([str(SOURCE/'bin/ffmpeg'), '-v', 'error', '-f', 'lavfi', '-i',
                    'testsrc2=size=640x360:rate=24:duration=4', '-f', 'lavfi', '-i',
                    'sine=frequency=440:duration=4', '-c:v', 'libx264', '-preset', 'ultrafast',
                    '-c:a', 'aac', '-movflags', '+faststart', str(fixture)], check=True)
payload = fixture.read_bytes()
subprocess.run([str(SOURCE/'bin/ffmpeg'),'-v','error','-i',str(fixture),'-c','copy',
                '-hls_time','1','-hls_list_size','0',str(BASE/'stream.m3u8')],check=True)
(BASE/'master.m3u8').write_text('#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=2000000,RESOLUTION=640x360,CODECS="avc1.42c01e,mp4a.40.2"\nstream.m3u8\n')

class MediaHandler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_HEAD(self): self.respond(False)
    def do_GET(self): self.respond(True)
    def respond(self, body):
        name=self.path.split('?')[0].lstrip('/')
        if '/' in name or '..' in name:
            self.send_error(404); return
        if name.endswith('.mp4'): data=payload; kind='video/mp4'
        elif name.endswith(('.m3u8','.ts')) and (BASE/name).is_file():
            data=(BASE/name).read_bytes(); kind='application/vnd.apple.mpegurl' if name.endswith('.m3u8') else 'video/mp2t'
        else: self.send_error(404); return
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if body:
            try:
                for offset in range(0, len(data), 4096):
                    self.wfile.write(data[offset:offset+4096]); self.wfile.flush()
                    if self.path.startswith('/slow'): time.sleep(.04)
            except (BrokenPipeError, ConnectionResetError): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), MediaHandler)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'
app = QApplication([]); app.setStyle('Fusion'); app.setStyleSheet(STYLE)
window = None

def wait_for(predicate, timeout=60):
    end = time.monotonic()+timeout
    while time.monotonic() < end:
        app.processEvents()
        if predicate(): return
        time.sleep(.02)
    raise TimeoutError('Timed out waiting for real Qt/worker condition')

def new_job(kind='video', container='mp4'):
    return dict(action='queued_download', kind=kind, container=container, height=None,
                destination=str(BASE/'outputs'))

try:
    results['runtime_diagnostics'] = diagnostics()
    window = Window(); window.show(); app.processEvents()
    results['ui_visible'] = window.isVisible()
    results['navigation'] = {}
    for page, expected in [('download',0),('history',1),('settings',2),('about',3),('transcribe',4)]:
        window.navigate(page); app.processEvents()
        assert window.pages.currentIndex() == expected
        assert window.grab().save(str(BASE/f'RC6-{page}.png'))
        results['navigation'][page] = 'PASS'
    window.navigate('download')
    window.settings_destination.setText(str(BASE/'outputs'))
    window.save_settings_destination()
    store = Store()
    assert store.get('destination') == str(BASE/'outputs')
    store.db.close()
    results['settings_sqlite_roundtrip'] = 'PASS'
    q = window.download_queue
    ids = []
    for kind, container in [('video','mp4'),('video','mkv'),('audio','mp3'),('audio','m4a')]:
        path=f'/owned-{container}.mp4' if kind=='video' else '/master.m3u8?target='+container
        ids.extend(q.model.add([url+path], new_job(kind,container)))
    q.refresh(); q.auto_run=True; q.user_paused=False; q.schedule()
    wait_for(lambda: not window.busy() and not q.active_id and all(q.model.get(i)['status'] in ('completed','failed') for i in ids), 100)
    results['real_downloads'] = []
    for identity in ids:
        item = q.model.get(identity)
        results['real_downloads'].append(dict(id=identity,status=item['status'],path=item.get('path'),error=item.get('error')))
        assert item['status'] == 'completed', item
        file = Path(item['path']); assert file.is_file() and file.stat().st_size > 0
        subprocess.run([str(SOURCE/'bin/ffmpeg'),'-v','error','-i',str(file),'-f','null','-'],check=True)
    assert window.store.history_count() == 4
    results['history_four_verified_outputs'] = 'PASS'
    window.navigate('history'); app.processEvents()
    window.grab().save(str(BASE/'RC6-history-completed.png'))
    # Pause keeps a new task pending; cancellation interrupts the real worker.
    q.auto_run=False; q.user_paused=True
    cancel_id = q.model.add([url+'/slow.mp4'],new_job())[0]
    q.refresh(); app.processEvents()
    assert q.model.get(cancel_id)['status']=='pending' and not window.busy()
    results['queue_pause_pending'] = 'PASS'
    q.auto_run=True; q.user_paused=False; q.schedule()
    wait_for(lambda: q.phase=='downloading' and window.busy(), 40)
    window.cancel()
    wait_for(lambda: not window.busy() and q.model.get(cancel_id)['status']=='cancelled', 15)
    assert window.store.history_count()==4
    results['real_transfer_cancel_no_history'] = 'PASS'
    # Actual HTTP error, not a fake extractor result.
    error_id=q.model.add([url+'/missing'],new_job())[0]
    q.auto_run=True; q.user_paused=False; q.schedule()
    wait_for(lambda: not window.busy() and q.model.get(error_id)['status']=='failed',40)
    results['http_404_error'] = dict(status=q.model.get(error_id)['status'],message=q.model.get(error_id)['error'])
    assert window.store.history_count()==4
    try: q.model.add(['file:///private/tmp/should-not-run'],new_job())
    except ValueError: results['invalid_url_rejected']='PASS'
    else: raise AssertionError('Invalid URL accepted')
    results['queue_statuses']=[item['status'] for item in q.model.items]
    results['fixture_unchanged']=fixture.read_bytes()==payload
    q.auto_run=False; window._closing=True; window.close(); app.processEvents()
    window.thumbnails.close(); window.store.db.close(); window=None
    # Real recreation of the Qt window and Store reads persisted history/settings.
    window=Window(); window.show(); app.processEvents()
    assert window.store.history_count()==4
    assert window.store.get('destination')==str(BASE/'outputs')
    results['reopen_history_settings']='PASS'
    results['ok']=True
except Exception:
    results['ok']=False; results['failure']=traceback.format_exc()
    print(results['failure'],flush=True)
finally:
    if window:
        window.download_queue.auto_run=False
        if window.busy():
            window.cancel()
            try: wait_for(lambda:not window.busy(),15)
            except Exception: pass
        window._closing=True; window.close(); app.processEvents()
        window.thumbnails.close()
    server.shutdown(); server.server_close()
    (BASE/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in results.items() if k!='runtime_diagnostics'},ensure_ascii=False,indent=2),flush=True)
sys.exit(0 if results.get('ok') else 1)
