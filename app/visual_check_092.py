"""Explicit offline visual QA, shared by source and frozen executable."""
import json,os,time
from pathlib import Path

def run(output):
    base=Path(output).resolve();base.mkdir(parents=True,exist_ok=True)
    os.environ.update(DOWNLOADER_DATA=str(base/'state'),QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts')
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QEventLoop,QTimer
    def wait(milliseconds):
        loop=QEventLoop();QTimer.singleShot(milliseconds,loop.quit);loop.exec()
    from .ui import Window,STYLE
    from .status_palette import COLORS,colorize
    from .i18n import set_locale
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    window=Window();window.resize(1366,1000);q=window.download_queue;q.auto_run=False;q.user_paused=True
    ids=q.model.add(['https://example.invalid/owned/'+str(i) for i in range(5)],q.policy())
    for identity,status in zip(ids,['pending','running','completed','failed','cancelled']):
        q.model.update(identity,status=status,title='Owned visual sample — '+status,percent=38,error='Owned failure' if status=='failed' else '')
    q.active_id=ids[1];window.show();app.processEvents()
    checks={}
    for phase in ['analyzing','downloading','processing']:
        q.phase=phase;q.refresh();app.processEvents();wait(80)
        window.grab().save(str(base/(phase+'.png')))
        checks[phase]=dict(color=COLORS[q.active_badge.property('taskState')],bar_color=q.active_bar.property('taskState'),maximum=q.active_bar.maximum(),value=q.active_bar.value())
    q.active_id=None;q.auto_run=False
    window.navigate('transcribe');page=window.transcription_page
    page.preview.setPlainText('Owned local transcript');page.preview.show();page.copy_button.show()
    app.processEvents();page.ensureWidgetVisible(page.copy_button,0,24)
    for language in ['pt_BR','en','es','de']:
        set_locale(language);assert page.copy_text();app.processEvents()
        page.grab().save(str(base/('copy-'+language+'.png')))
        page.copy_feedback.grab().save(str(base/('copy-notice-'+language+'.png')))
        checks[language]=page.copy_feedback.text()
    start=time.monotonic();wait(1200);checks['fade_started']=0<page.copy_feedback.effect.opacity()<1
    wait(700);checks['hidden_after_fade']=page.copy_feedback.isHidden();checks['elapsed']=time.monotonic()-start
    assert checks['fade_started'] and checks['hidden_after_fade']
    window._closing=True;window.close();app.processEvents()
    (base/'validation.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    return 0
