"""Explicit, bounded visible-GUI QA. Own loopback only; never normal startup."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

def run(config_path):
    from companion.windows import pipe_name
    production_name=pipe_name()
    config=json.loads(Path(config_path).read_text(encoding='utf-8-sig'))
    if set(config)!={'base','port'} or type(config['port']) is not int or not 1024<=config['port']<=65535:raise ValueError('Invalid local QA config')
    base=Path(config['base']).resolve();base.mkdir(parents=True,exist_ok=True)
    os.environ['DOWNLOADER_DATA']=str(base/'state')
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from .ui import Window,STYLE
    from .companion_bridge import CompanionServer
    from .companion_tasks import task_snapshot
    app=QApplication(sys.argv);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    window=Window();window.setWindowTitle('Horizonte Downloader 0.9.3 — teste HTTP local')
    window.destination.setText(str(base/'exports'));q=window.download_queue
    class LocalQA(CompanionServer):
        def handle(self,request):
            if request['command'] in ('open','enqueue'):
                parsed=urlsplit(request['url'])
                if parsed.scheme!='http' or parsed.hostname!='127.0.0.1' or parsed.port!=config['port']:
                    from companion.protocol import response
                    return response(request,False,'LOCAL_TEST_ONLY',connected=False)
            return super().handle(request)
    bridge=LocalQA(window,name=production_name);window.companion_server=bridge;window.show()
    control=base/'control.json';seen=None
    def observe():
        nonlocal seen
        if control.is_file():
            try:
                value=control.read_text();item=json.loads(value)
                if value!=seen:
                    seen=value
                    if 'auto' in item:window.companion_auto.setChecked(bool(item['auto']))
                    if 'pause' in item:
                        q.auto_run=not bool(item['pause']);q.user_paused=bool(item['pause'])
                        window.store.set('queue_user_paused','1' if q.user_paused else '0');q.refresh()
                    if 'minimize' in item:
                        if item['minimize']:window.showMinimized()
                        else:window.showNormal()
                    if item.get('close') and not window.busy():window.close();app.quit();return
            except (OSError,ValueError):pass
        state=dict(pid=os.getpid(),rows=q.table.rowCount(),pending=sum(i['status']=='pending' for i in q.model.items),
            active=q.active_id,phase=q.phase,busy=window.busy(),minimized=window.isMinimized(),
            auto=window.companion_auto.isChecked(),paused=q.user_paused,url=window.url.text(),
            history=window.store.history_count(),tasks=[task_snapshot(window,i) for i in q.model.items])
        temporary=base/'observed.tmp';temporary.write_text(json.dumps(state),encoding='utf-8');os.replace(temporary,base/'observed.json')
    timer=QTimer();timer.timeout.connect(observe);timer.start(150)
    def expire():
        q.auto_run=False
        if window.busy():window.cancel()
        QTimer.singleShot(2000,app.quit)
    QTimer.singleShot(240000,expire)
    app.aboutToQuit.connect(lambda:window.cancel() if window.busy() else None)
    result=app.exec();bridge.server.close();return result
