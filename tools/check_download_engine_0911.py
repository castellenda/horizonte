"""Real existing download worker over owned localhost media, separate Store/queue."""
import os,sys,time,json,threading,http.server,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
base=ROOT/'data/download-0911/real-source';base.mkdir(parents=True,exist_ok=True)
os.environ.update(DOWNLOADER_DATA=str(base/'state'),QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts')
payload=(ROOT/'data/companion-0910/source-parallel/video.mp4').read_bytes();retry_ready=False
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_HEAD(self):self.serve(False)
    def do_GET(self):self.serve(True)
    def serve(self,body):
        if 'retry' in self.path and not retry_ready:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type','video/mp4');self.send_header('Content-Length',str(len(payload)));self.end_headers()
        if body:
            try:
                for n in range(0,len(payload),2048):self.wfile.write(payload[n:n+2048]);self.wfile.flush();time.sleep(.015)
            except (ConnectionError,OSError):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QEventLoop,QTimer
from app.ui import Window,STYLE
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);w=Window();q=w.download_queue;p=w.download_workspace
p.defaults.destination.setText(str(base/'exports'));p.save_defaults();p.defaults.container.setCurrentIndex(p.defaults.container.findData('mkv'))
report={'passed':False,'checks':[],'media':'owned localhost MP4','engine':'existing Window QProcess and app.worker'}
def wait(fn,label,seconds=50):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        app.processEvents();loop=QEventLoop();QTimer.singleShot(30,loop.quit);loop.exec()
        if fn():report['checks'].append(label);return
    raise AssertionError(label+' timeout: '+str([(x['title'],x['status'],x.get('error')) for x in q.model.items]))
origin=f'http://127.0.0.1:{server.server_port}'
try:
    q.user_paused=False;w.url.setText(origin+'/one.mp4');w.add_url_button.click();first=q.model.items[-1]['id']
    wait(lambda:q.phase=='downloading','Real direct download resolves metadata and transfers')
    w.url.setText(origin+'/two.mp4');w.add_url_button.click();second=q.model.items[-1]['id']
    assert q.active_id==first and q.model.get(second)['status']=='pending'
    q.toggle();assert q.user_paused and not q.auto_run
    wait(lambda:q.model.get(first)['status']=='completed','Manual queue pause allows current transfer to finish')
    assert q.model.get(second)['status']=='pending';report['checks'].append('New links accepted during active transfer; manual pause preserves FIFO pending task')
    q.toggle();wait(lambda:q.model.get(second)['status']=='completed','Resume downloads the next FIFO task')
    for identity in (first,second):
        item=q.model.get(identity);assert item.get('verified') and Path(item['path']).suffix=='.mkv' and Path(item['path']).is_file()
    report['checks'].append('Both MKV outputs verified by existing FFprobe/FFmpeg and recorded in history')
    w.url.setText(origin+'/retry.mp4');w.add_url_button.click();failed=q.model.items[-1]['id']
    wait(lambda:q.model.get(failed)['status']=='failed','Failed metadata is recoverable')
    retry_ready=True;p.show_item(failed);p.action('retry');q.toggle() if not q.auto_run else q.schedule()
    wait(lambda:q.model.get(failed)['status']=='completed','Retry succeeds with same task ID')
    w.url.setText(origin+'/cancel.mp4');w.add_url_button.click();cancelled=q.model.items[-1]['id']
    wait(lambda:q.phase=='downloading','Cancellation target is transferring');w.cancel()
    wait(lambda:q.model.get(cancelled)['status']=='cancelled','Cancellation persists without corrupting prior results')
    w.hide();w.url.setText(origin+'/hidden.mp4');w.add_url_button.click();hidden=q.model.items[-1]['id']
    wait(lambda:q.model.get(hidden)['status']=='completed','Real download finishes with the main window hidden')
    assert len(w.store.history())>=4
    report.update(passed=True,tasks=[{k:i.get(k) for k in ('id','title','status','path','resolution','verified')} for i in q.model.items],history_count=len(w.store.history()))
except Exception:report['error']=traceback.format_exc()
finally:
    if w.process:w.cancel();wait(lambda:not w.busy(),'Test worker cleanup',15)
    q.auto_run=False;q.active_id=None;w._closing=True;w.close();server.shutdown()
    (base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
raise SystemExit(0 if report['passed'] else 1)
