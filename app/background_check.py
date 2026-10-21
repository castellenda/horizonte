"""Opt-in observation/control of a QA installation; never a fake IPC endpoint."""
import json,os,sys
from pathlib import Path
from PySide6.QtCore import QTimer
from .paths import data_dir,root
from .companion_tasks import task_snapshot


def attach(window):
    if '--qa-observe' not in sys.argv:return
    if getattr(sys,'frozen',False):
        config=json.loads((root()/'companion/host_config.json').read_text(encoding='utf-8'))
        if config.get('qa') is not True:raise ValueError('QA installation required')
    elif not os.environ.get('DOWNLOADER_DATA'):raise ValueError('Isolated source QA state required')
    base=data_dir();control=base/'qa-control.json'
    last=control.read_text(encoding='utf-8') if control.is_file() else None
    def observe():
        nonlocal last
        q=window.download_queue;control=base/'qa-control.json'
        if control.is_file():
            value=control.read_text(encoding='utf-8')
            if value!=last:
                last=value;item=json.loads(value)
                if 'destination' in item:window.destination.setText(item['destination']);window.save_settings_destination()
                if 'auto' in item:window.companion_auto.setChecked(bool(item['auto']))
                if 'pause' in item and bool(item['pause'])!=q.user_paused:
                    q.auto_run=bool(item['pause']);q.toggle()
                if item.get('hide'):window.close()
                if item.get('restore'):window.lifecycle.restore()
                if 'resize' in item:window.resize(*item['resize'])
                if item.get('settings'):window.navigate('settings')
                if 'capture' in item:
                    name=item['capture']
                    if Path(name).name!=name:raise ValueError('QA capture name')
                    window.grab().save(str(base/name))
                if item.get('exit'):
                    if window.process or window.transcription_page.process:return
                    window.lifecycle.request_exit();return
        state=dict(pid=os.getpid(),visible=window.isVisible(),window_id=int(window.winId()),
            tray_visible=window.lifecycle.tray.isVisible(),tray_geometry=[window.lifecycle.tray.geometry().x(),window.lifecycle.tray.geometry().y(),window.lifecycle.tray.geometry().width(),window.lifecycle.tray.geometry().height()],
            active=q.active_id,phase=q.phase,auto=window.companion_auto.isChecked(),paused=q.user_paused,
            history=window.store.history_count(),url=window.url.text(),tasks=[task_snapshot(window,i) for i in q.model.items])
        temporary=base/'qa-observed.tmp';temporary.write_text(json.dumps(state),encoding='utf-8');os.replace(temporary,base/'qa-observed.json')
    timer=QTimer(window);timer.setInterval(120);timer.timeout.connect(observe);timer.start();window.qa_observer=timer
