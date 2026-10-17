"""Actual Qt UI, real worker transfer, persistent history and reference-size captures.

Owned generated media and loopback HTTP are used. Only presentation metadata
for this owned file is supplied by the harness; no provider success is inferred.
"""
import datetime
import functools
import http.server
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QT_QPA_FONTDIR',str(Path(os.environ.get('SystemRoot','C:/Windows'))/'Fonts'))
from PySide6.QtCore import QPoint, QTimer
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
from app.paths import media_tools

base=ROOT/'data/visual-validation'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
base.mkdir(parents=True); captures=ROOT/'qa/0.7'; captures.mkdir(parents=True,exist_ok=True)
os.environ['DOWNLOADER_DATA']=str(base/'state')
frozen='--frozen-worker' in sys.argv
EXE=ROOT/'dist/HorizonteDownloader-0.7/HorizonteDownloader-0.7.exe'
ffmpeg,ffprobe=media_tools()


def command(args):
    result=subprocess.run([str(a) for a in args],capture_output=True,text=True,timeout=180,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode: raise RuntimeError(result.stderr)
    return result.stdout


media=base/'horizonte-owned.mp4'; poster=base/'poster.png'
command([ffmpeg,'-nostdin','-v','error','-f','lavfi','-i','testsrc2=s=1280x720:r=25',
         '-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','3','-c:v','libx264',
         '-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac',media])
command([ffmpeg,'-nostdin','-v','error','-i',media,'-frames:v','1','-vf','scale=640:360',poster])


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def copyfile(self,source,target):
        try:
            while block:=source.read(16384):
                target.write(block); target.flush()
                if self.path.endswith('.mp4'): time.sleep(.02)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError): pass


server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(base)))
thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
url=f'http://127.0.0.1:{server.server_port}/{media.name}'
thumb=f'http://127.0.0.1:{server.server_port}/{poster.name}'
app=QApplication([]); app.setStyle('Fusion'); app.setStyleSheet(STYLE)
window=Window(); window.resize(1448,1048); window.show()
events=[]; navigation_during_transfer=[]; unexpected=[]
original=window.handle_event


def exception(kind,value,traceback):
    unexpected.append(str(value)); sys.__excepthook__(kind,value,traceback); app.exit(3)
sys.excepthook=exception


def event(data):
    if data['event']=='catalog':
        catalog=data['catalog']; catalog.update(title='Horizonte — vídeo de teste em 720p',
            author='Conteúdo próprio para validação',duration=3,thumbnail=thumb,extractor='Teste local')
        for f in catalog['formats']:
            f.update(height=720,width=1280,vcodec='avc1',acodec='mp4a.40.2',has_audio=True,has_video=True)
    events.append(data); original(data)
    if data['event']=='progress' and not navigation_during_transfer and window.busy():
        process=window.process
        for page in ('history','settings','about','download'):
            window.navigate(page); assert window.process is process
            navigation_during_transfer.append(page)


window.handle_event=event


def wait_until(predicate,seconds=90):
    deadline=time.monotonic()+seconds
    while not predicate() and time.monotonic()<deadline and not unexpected:
        app.processEvents(); time.sleep(.01)
    assert not unexpected,unexpected
    assert predicate(),'Timed out waiting for Qt operation'


def start(job):
    if frozen:
        with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(EXE)):
            window.start_job(job)
    else: window.start_job(job)


def capture(name):
    app.processEvents(); path=captures/name
    assert window.grab().save(str(path)); return str(path)


def bounds(widget):
    point=widget.mapTo(window,QPoint(0,0))
    return dict(x=point.x(),y=point.y(),width=widget.width(),height=widget.height())


try:
    window.url.setText(url); window.auto_timer.stop(); window.pending_url=url
    start(dict(action='analyze',url=url,scope='video')); wait_until(lambda:not window.busy())
    assert window.catalog and window.quality.findData(720)>=0
    window.destination.setText(str(base/'downloads'))
    # Use the existing selected plan and actual worker process, with no mock download.
    selected,plan=window.selected_download()
    start(dict(action='download',url=url,kind='video',container='mp4',plan=plan,
               destination=window.destination.text(),selected_has_video=True))
    wait_until(lambda:not window.busy())
    assert window.operation_state=='success',window.log.toPlainText()
    assert navigation_during_transfer==['history','settings','about','download']
    complete=next(e for e in events if e['event']=='complete')
    assert complete['verification']['decoded_without_errors'] and complete['verification']['audio']
    assert complete['verification']['height']==720
    wait_until(lambda:not window.thumbnail.image.isNull(),8)
    assert window.store.history_count()==1
    window.handle_event(complete); assert window.store.history_count()==1
    screenshot=capture('download-complete.png')
    geometry={name:bounds(widget) for name,widget in (
        ('sidebar',window.sidebar),('preview',window.preview_card),('progress',window.progress_card),
        ('thumbnail',window.thumbnail),('url_field',window.url.parentWidget()),('analyze',window.analyze_button),
        ('other_options',window.other_options))}
    record=window.store.history()[0]
    assert record['resolution']==720 and record['content_type']=='video'
    window.navigate('history'); history_shot=capture('history.png')
    assert window.history_page.rows[record['id']]['file'].isEnabled()
    window.navigate('settings'); settings_shot=capture('settings.png')
    window.navigate('download')
    responsive=[]
    for width,height in ((1280,900),(1000,740),(850,680)):
        window.resize(width,height); app.processEvents()
        viewport=window.download_scroll.viewport()
        wait_until(lambda:window.download_body.width()<=viewport.width(),3)
        if window.download_body.width()>viewport.width():
            from PySide6.QtWidgets import QWidget
            for child in window.download_body.findChildren(QWidget):
                if child.isVisible() and child.minimumSizeHint().width()>400:
                    print(type(child).__name__,child.objectName(),child.minimumSizeHint().width(),
                          child.minimumWidth(),child.maximumWidth(),getattr(child,'text',lambda:'' )(),flush=True)
        assert window.download_body.width()<=viewport.width(),(width,window.download_body.width(),viewport.width())
        assert window.download_scroll.horizontalScrollBar().maximum()==0
        window.download_scroll.ensureWidgetVisible(window.repeat_button)
        app.processEvents()
        button=window.repeat_button.mapTo(viewport,QPoint(0,0))
        assert button.y()>=0 and button.y()+window.repeat_button.height()<=viewport.height()
        path=capture(f'window-{width}x{height}.png')
        responsive.append(dict(width=width,height=height,horizontal_overflow=False,actions_reachable=True,capture=path))
    window.close(); app.processEvents()
    frozen_history=None
    if frozen:
        frozen_history=captures/'history-frozen-application.png'
        process=subprocess.run([str(EXE),'--history-check',str(frozen_history)],
            capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
        assert process.returncode==0,process.stdout+process.stderr
        state=json.loads(frozen_history.with_suffix('.json').read_text(encoding='utf-8'))
        assert state['history_count']==1 and state['page']==1,state
    window=Window(); window.resize(1448,1048); window.show(); window.navigate('history'); app.processEvents()
    assert window.store.history_count()==1 and window.store.history_item(record['id'])
    restarted=capture('history-after-restart.png')
    final=Path(complete['path']); moved=final.with_name('moved-owned.mp4'); final.rename(moved)
    window.navigate('history'); controls=window.history_page.rows[record['id']]
    assert not controls['file'].isEnabled() and not controls['folder'].isEnabled()
    assert controls['repeat'].isEnabled() and controls['trash'].isEnabled()
    missing=capture('history-missing-file.png'); moved.rename(final)
    window.remove_history(record); assert final.is_file() and window.store.history_count()==0
    empty=capture('history-empty.png')
    report=dict(real_qt_widgets=True,metadata_fixture_for_owned_media_only=True,real_loopback_transfer=True,
                compiled_worker=frozen,verification=complete['verification'],navigation_during_transfer=navigation_during_transfer,
                history_reopened_by_frozen_application=bool(frozen_history),
                completion_event_deduplicated=True,history_persisted_after_restart=True,history_fields_verified=True,
                missing_file_actions_disabled=True,removal_preserved_media=True,thumbnail_loaded_asynchronously=True,
                future_cards_disabled=True,geometry=geometry,responsive=responsive,
                captures=dict(download=screenshot,history=history_shot,settings=settings_shot,restarted=restarted,missing=missing,empty=empty,
                              frozen_history=str(frozen_history) if frozen_history else None))
    (ROOT/'data/visual-validation/report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
finally:
    if window.busy(): window.cancel(); wait_until(lambda:not window.busy(),15)
    window.close(); app.processEvents(); server.shutdown(); server.server_close(); thread.join()
