"""Offline screenshots and geometry assertions, also available in the frozen EXE."""
import json,os
from pathlib import Path

def run(config):
    cfg=json.loads(Path(config).read_text(encoding='utf-8'))
    base=Path(cfg['output']);base.mkdir(parents=True,exist_ok=True)
    os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(base/'state'))
    from PySide6.QtCore import QPoint,QEventLoop,QTimer
    from PySide6.QtWidgets import QApplication,QBoxLayout
    from .ui import Window,STYLE
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    def settle():
        loop=QEventLoop();QTimer.singleShot(100,loop.quit);loop.exec();app.processEvents()
    w=Window();w.show();w.navigate('transcribe');p=w.transcription_page
    results=[]
    for language in cfg.get('languages',['pt_BR','en','es','de']):
        w.interface_language.setCurrentIndex(w.interface_language.findData(language))
        for width,height in cfg.get('sizes',[[1448,1000],[1100,800],[850,600]]):
            w.resize(width,height);settle();p.update_layout_size();settle()
            p.handle_event(dict(event='metadata',title='Mídia local de teste — conteúdo de QA',platform='Arquivo local',duration=120))
            p.handle_event(dict(event='stage',message='Transcrevendo bloco 1/2…'))
            p.handle_event(dict(event='transcription_progress',percent=68,eta=88));p.started=__import__('time').monotonic()-192;p.tick();settle()
            wide=p.columns.direction()==QBoxLayout.Direction.LeftToRight
            assert wide==(p.viewport().width()>=1030)
            assert p.horizontalScrollBar().maximum()==0
            assert p.ring.value==68 and p.ring.state=='processing'
            ring_y=p.ring.mapTo(p.operation,QPoint(0,p.ring.height()//2)).y()
            row=p.progress_row.geometry();assert abs(ring_y-row.center().y())<=2,(ring_y,row)
            for widget in (p.url,p.analyze_button,p.language,p.device,p.output,p.destination,p.cancel_button,p.folder_button,p.preview,p.details_button):
                pos=widget.mapTo(p.widget(),QPoint(0,0))
                assert pos.x()>=0 and pos.x()+widget.width()<=p.widget().width(),(language,width,widget.objectName(),pos.x(),widget.width(),p.widget().width())
            if wide:
                assert p.result_panel.x()>p.input_panel.x()+p.input_panel.width()
                assert p.preview.height()>=300
            else:assert p.result_panel.y()>p.input_panel.y()
            p.verticalScrollBar().setValue(0);settle();w.grab().save(str(base/f'{language}-{width}-processing.png'))
            p.ensureWidgetVisible(p.preview);settle();w.grab().save(str(base/f'{language}-{width}-result.png'))
            results.append(dict(language=language,width=w.width(),height=w.height(),viewport=p.viewport().width(),wide=wide,ring_center_delta=ring_y-row.center().y(),preview_height=p.preview.height(),horizontal_scroll=p.horizontalScrollBar().maximum()))
    w.resize(1448,1000);settle()
    for name,event in [('unknown',dict(event='transcription_progress',percent=None)),('failed',dict(event='error',message='Falha local de teste — QA')),('cancelled',dict(event='cancelled',message='Transcrição cancelada. Use Retomar para continuar os blocos salvos.')),('completed',dict(event='complete',paths=[],preview='Texto local de teste de apresentação.\n\n'*50))]:
        p.handle_event(event);settle();w.grab().save(str(base/(name+'.png')))
        if name=='unknown':assert p.ring.value is None
        if name=='completed':assert p.ring.value==100 and p.ring.state=='completed' and p.copy_text()
    p.details_button.setChecked(False);w.navigate('history');settle();w.grab().save(str(base/'history.png'))
    assert w.history_page.clear_button.y()>=w.history_page.caption.y()
    w.navigate('download');settle();w.grab().save(str(base/'download.png'))
    assert not hasattr(w.download_queue,'history_button')
    w.close();app.processEvents()
    (base/'validation.json').write_text(json.dumps(dict(passed=True,frozen=bool(getattr(__import__('sys'),'frozen',False)),cases=results),indent=2),encoding='utf-8')
    return 0
