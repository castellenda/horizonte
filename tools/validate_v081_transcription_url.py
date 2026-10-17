"""Exercise the actual page, QProcess, cancellation and recovery with local audio."""
import argparse,functools,http.server,json,os,sys,threading,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ.setdefault('QT_QPA_FONTDIR','C:/Windows/Fonts')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from app.ui import Window,STYLE

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--frozen',action='store_true');parser.add_argument('--executable',type=Path);args=parser.parse_args()
    fixtures=sorted((ROOT/'data/transcription-validation').glob('*/http/podcast.wav'))[-1].parent
    base=ROOT/'data'/('transcription-ui-v081-r2-frozen' if args.frozen else 'transcription-ui-v081-r2-source');base.mkdir(exist_ok=True)
    os.environ['DOWNLOADER_DATA']=str(base/'state')
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
        def handle(self):
            try:super().handle()
            except (ConnectionResetError,BrokenPipeError):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(fixtures)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);window=Window();window.resize(1280,900);window.show();window.navigate('transcribe')
    page=window.transcription_page;events=[];heartbeats=[];cancelled_at=[];original=page.handle_event
    def handle(event):
        original(event);events.append(event)
        if event['event']=='transcription_progress' and event['percent']>=50 and not cancelled_at:
            cancelled_at.append(time.monotonic());page.cancel();window.navigate('history');window.navigate('transcribe')
    page.handle_event=handle
    timer=QTimer();timer.setInterval(100);timer.timeout.connect(lambda:heartbeats.append(time.monotonic()));timer.start()
    def wait(seconds):
        deadline=time.monotonic()+seconds
        while page.busy() and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
        if page.busy():page.cancel();raise TimeoutError('UI test timeout')
        for _ in range(5):app.processEvents()
    def start(callback):
        if args.frozen:
            with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(args.executable or ROOT/'dist/HorizonteDownloader-0.8.1-r2/HorizonteDownloader-0.8.1.exe')):callback()
        else:callback()
    report=dict(frozen_worker=args.frozen,passed=False)
    try:
        page.url.setText(f'http://127.0.0.1:{server.server_port}/podcast.wav');page.destination.setText(str(base/'exports'));page.language.setCurrentIndex(1)
        start(page.start);wait(120)
        assert cancelled_at and page.pending and not page.paths
        task=base/'state/transcription/tasks'/page.task_id
        saved=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'));assert saved['blocks'] and not (task/'media').exists()
        preserved=len(saved['blocks']);assert len(heartbeats)>10
        qa=ROOT/'qa/0.8.1-r2';qa.mkdir(parents=True,exist_ok=True)
        window.grab().save(str(qa/('transcription-cancelled-frozen.png' if args.frozen else 'transcription-cancelled.png')))
        page.handle_event=original;start(page.resume);wait(120)
        assert page.paths and all(Path(p).is_file() for p in page.paths)
        final=json.loads((task/'checkpoint.json').read_text(encoding='utf-8'))
        assert len(final['blocks'])==2 and len(set(final['blocks']))==2
        assert (task/'done').is_file() and not (task/'media').exists()
        page.copy_button.click();assert app.clipboard().text()==page.preview.toPlainText()
        for _ in range(5):app.processEvents()
        capture=qa/('transcription-complete-frozen.png' if args.frozen else 'transcription-complete.png');assert window.grab().save(str(capture))
        report.update(passed=True,cancelled_during_transcription=True,preserved_blocks=preserved,resumed_without_repeating_committed_blocks=True,temporary_media_cleaned=True,heartbeat_events=len(heartbeats),copy_text_passed=True,export_paths=page.paths,capture=str(capture))
        window.navigate('download');app.processEvents();window.grab().save(str(qa/'download-preserved.png'))
    except Exception as exc:report['error']=str(exc);raise
    finally:
        if page.busy():page.force_stop(page.process);wait(15)
        timer.stop();window.close();server.shutdown();server.server_close()
        (ROOT/('transcription-ui-v081-r2-frozen.json' if args.frozen else 'transcription-ui-v081-r2-source.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))
if __name__=='__main__':main()
