"""Full public TikTok test using the supplied reference URL and compiled worker."""
import datetime
import json
import os
import sys
import time
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ.setdefault('QT_QPA_FONTDIR',str(Path(os.environ.get('SystemRoot','C:/Windows'))/'Fonts'))
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE

base=ROOT/'data/public-ui-0.5'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S'); base.mkdir(parents=True)
os.environ['DOWNLOADER_DATA']=str(base/'state')
EXE=ROOT/'dist/HorizonteDownloader-0.5/HorizonteDownloader-0.5.exe'
url='https://www.tiktok.com/@brunavisconti/video/7697388470813150516?is_from_webapp=1&sender_device=pc'
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
window=Window();window.resize(1448,1048);window.show()
events=[]; original_event=window.handle_event; original_start=window.start_job
def handle(event): events.append(event); original_event(event)
window.handle_event=handle
def start(job):
    with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(EXE)):
        original_start(job)
window.start_job=start
def wait(seconds):
    deadline=time.monotonic()+seconds
    while window.busy() and time.monotonic()<deadline:
        app.processEvents();time.sleep(.02)
    if window.busy():
        window.cancel()
        deadline=time.monotonic()+15
        while window.busy() and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
        raise TimeoutError('Limite do teste de rede atingido.')

report=dict(platform='TikTok',original_url=url,metadata_fixture=False,compiled_worker=True,
            full_download=False,history_recorded=False,public_screenshot=None)
try:
    window.url.setText(url);window.auto_timer.stop();window.analyze();wait(90)
    assert window.catalog,window.log.toPlainText()[-4000:]
    window.destination.setText(str(base/'downloads'))
    window.download();wait(180)
    complete=next(e for e in events if e['event']=='complete')
    assert complete['verification']['audio'] and complete['verification']['video']
    assert complete['verification']['decoded_without_errors']
    assert window.store.history_count()==1
    record=window.store.history()[0]
    assert record['source_url']==url and record['platform']=='TikTok'
    assert record['path']==complete['path'] and record['resolution']==complete['verification']['height']
    # Allow an already running optional preview request to settle; it remains bounded.
    deadline=time.monotonic()+5.5
    while window.thumbnails.pending and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
    path=ROOT/'qa/0.5/public-tiktok-complete.png';app.processEvents();assert window.grab().save(str(path))
    window.navigate('history');app.processEvents()
    history=ROOT/'qa/0.5/public-history.png';assert window.grab().save(str(history))
    report.update(full_download=True,history_recorded=True,verification=complete['verification'],
                  path=complete['path'],public_screenshot=str(path),history_screenshot=str(history),
                  thumbnail_loaded=not window.thumbnail.image.isNull())
except Exception as exc:
    report['error']=str(exc)
finally:
    if window.busy(): window.cancel();wait(15)
    window.close();app.processEvents()
    (base/'events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'data/public-ui-report-0.5.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
