"""Opt-in, offline integration QA through actual page controls and workers."""
import copy,json,os,sys,time,traceback
from pathlib import Path


def run(config):
    cfg=json.loads(Path(config).read_text(encoding='utf-8'));base=Path(cfg['output']);base.mkdir(parents=True,exist_ok=True)
    os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(base/'state'))
    from PySide6.QtCore import QEventLoop,QTimer,Qt,QPoint
    from PySide6.QtWidgets import QApplication,QInputDialog,QFileDialog
    from unittest.mock import patch
    from .ui import Window,STYLE
    from . import transcription_project as project
    from .advanced_runtime import configuration
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    w=Window();w.resize(1448,1000);w.show();w.navigate('transcribe');p=w.transcription_page
    report=dict(frozen=bool(getattr(sys,'frozen',False)),executable=sys.executable,cases=[],passed=False)
    events=[];handler=p.handle_event;heartbeats=[];last=[time.monotonic()];server=None
    def beat():
        now=time.monotonic();heartbeats.append(now-last[0]);last[0]=now
    timer=QTimer();timer.setInterval(50);timer.timeout.connect(beat);timer.start()
    def event(value):
        events.append(copy.deepcopy(value));handler(value)
        if cfg.get('capture_states') and value['event'] in ('download_progress','transcription_progress','advanced_progress'):
            stage=value.get('stage',value['event'])
            if stage not in captured_states:
                captured_states.add(stage);target=base/('processing-'+stage+'.png');w.grab().save(str(target))
                report.setdefault('processing_screens',[]).append(str(target))
        if cfg.get('cancel') and value['event']=='advanced_progress' and value['stage']=='alignment' and value.get('percent') is None and not p.cancelled:
            p.cancel()
    captured_states=set();p.handle_event=event
    def settle(ms=50):
        loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec();app.processEvents()
    def wait_until(predicate,seconds=900):
        end=time.monotonic()+seconds
        while not predicate():
            if time.monotonic()>end:raise TimeoutError(p.status.text())
            settle(30)
    def checkpoint():
        (base/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    try:
        runtime=configuration();workspace=Path(runtime['workspace']);exports=base/'exports';exports.mkdir(exist_ok=True)
        if cfg.get('local_http'):
            import functools,http.server,threading
            class Handler(http.server.SimpleHTTPRequestHandler):
                def log_message(self,*args):pass
            server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(workspace/'data/diarization-095/fixtures')))
            threading.Thread(target=server.serve_forever,daemon=True).start()
            local_url=f'http://127.0.0.1:{server.server_port}/two.wav'
        p.destination.setText(str(exports));p.source.setCurrentIndex(p.source.findData('local'))
        for spec in cfg.get('cases',[]):
            name=spec['name'];events.clear();start=time.monotonic();before_ticks=len(heartbeats)
            audio=Path(cfg.get('fixtures',workspace/'data/diarization-095/fixtures'))/f"{spec.get('fixture','two')}.wav"
            if spec.get('podcast'):audio=Path(cfg['podcast'])
            p.local_path=str(audio);p.local_file.setText(audio.name)
            p.source.setCurrentIndex(p.source.findData('url' if spec.get('url') else 'local'))
            if spec.get('url'):p.url.setText(local_url)
            p.device.setCurrentIndex(p.device.findData(spec.get('device','cuda')))
            p.language.setCurrentIndex(p.language.findData(spec.get('language')))
            p.identify_speakers.setChecked(spec.get('speakers',True));p.include_timecodes.setChecked(spec.get('timecodes',True))
            p.expected_speakers.setValue(spec.get('expected',0));p.range_enabled.setChecked(bool(spec.get('podcast')))
            p.range_start.setText('00:05:00');p.range_end.setText('00:10:00')
            p.start('analyze');wait_until(lambda:not p.busy())
            assert any(e['event']=='analyzed' for e in events),(name,p.status.text(),p.log.toPlainText())
            assert not any(e['event'] in ('complete','advanced_progress') for e in events),'Analysis started inference'
            events.clear();cfg['cancel']=bool(spec.get('cancel'));p.start_button.click();wait_until(lambda:not p.busy())
            task=Path(os.environ['DOWNLOADER_DATA'])/'transcription/tasks'/p.task_id
            if spec.get('cancel'):
                assert p.cancelled and p.pending and not (task/'done').exists(),p.status.text()
                cached=task/'advanced/asr.json';before=cached.read_bytes();stamp=cached.stat().st_mtime_ns
                cfg['cancel']=False;p.resume_button.click();wait_until(lambda:not p.busy())
                assert cached.read_bytes()==before and cached.stat().st_mtime_ns==stamp,'Resume recomputed ASR'
            completed=[e for e in events if e['event']=='complete']
            assert completed,(name,p.status.text(),p.log.toPlainText())
            if spec.get('url') and spec.get('speakers',True):
                dependency=[e for e in events if e['event']=='runtime_dependency']
                assert len(dependency)==1 and dependency[0]['python']==runtime['asr_python'],dependency
            advanced=spec.get('speakers',True) or spec.get('timecodes',True)
            row=dict(name=name,seconds=round(time.monotonic()-start,3),advanced=advanced,ui_ticks=len(heartbeats)-before_ticks,
                project=str(p.project_path) if p.project_path else None,paths=p.paths)
            assert p.copy_text() and app.clipboard().text()==p.preview.toPlainText()
            if advanced:
                assert p.project and p.project_path.is_file()
                doc=p.project['document'];row.update(speakers=len(doc['speakers']),segments=len(doc['segments']),words=sum(len(s.get('words',[])) for s in doc['segments']),metrics=doc['metadata'].get('metrics'))
                if spec.get('count') is not None:assert row['speakers']==spec['count'],(name,row)
                stages={e['stage'] for e in events if e['event']=='advanced_progress'}
                required={'extraction','transcription','alignment','association','export'}
                if spec.get('speakers',True):required.add('diarization')
                assert required<=stages,(name,stages)
                assert any(e.get('percent') is None for e in events if e['event']=='advanced_progress')
                if spec.get('podcast'):
                    assert doc['metadata']['analyzed_start']==300 and all(s['start']>=300 for s in doc['segments'])
                if spec.get('review'):
                    raw=copy.deepcopy(doc)
                    with patch.object(QInputDialog,'getText',return_value=('Participante de teste',True)):p.rename_button.click()
                    assert 'Participante de teste' in p.preview.toPlainText()
                    with patch.object(QInputDialog,'getItem',side_effect=lambda *a,**k:(a[3][-1],True)):p.correct_speaker()
                    assert p.project['edits']['assignments']
                    with patch.object(QInputDialog,'getItem',side_effect=lambda *a,**k:(a[3][0],True)):p.merge_button.click()
                    assert len(project.active_speakers(p.project))==1
                    p.undo_button.click();assert len(project.active_speakers(p.project))==2
                    assert p.project['document']==raw
                    p.save_result_button.click();saved=p.project_path
                    with patch.object(QFileDialog,'getOpenFileName',return_value=(str(saved),'')),patch.object(p,'start',side_effect=AssertionError('Unexpected inference')):p.reopen_button.click()
                    assert p.project['document']==raw and p.project['edits']['names']
                    for kind in ('txt','json','srt','vtt'):
                        target=exports/f'review-{name}.{kind}'
                        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(target),f'{kind.upper()} (*.{kind})')):p.export_result_button.click()
                        assert target.is_file(),(kind,p.status.text())
                    p.view_speakers.setChecked(False);p.view_timecodes.setChecked(False);assert p.copy_text()
                    plain=app.clipboard().text();assert 'Participante de teste' not in plain and '→' not in plain
                    p.view_speakers.setChecked(True);p.view_timecodes.setChecked(True)
                    p.review_player.prepare(play=False)
                    wait_until(lambda:p.review_player.process is None and p.review_player.clip is not None,30)
                    assert p.review_player.clip.is_file(),'In-app preview audio not prepared'
                    row['review_save_reopen_copy_exports_sample']=True
            else:
                assert p.project and not p.project['options']['speakers'] and not p.project['options']['timecodes']
                assert not any(e['event']=='advanced_progress' for e in events),'Simple mode invoked advanced pipeline'
            (base/f'{name}-events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf-8')
            report['cases'].append(row);checkpoint()
        if cfg.get('dependency_failure'):
            events.clear();p.source.setCurrentIndex(p.source.findData('url'));p.url.setText(local_url)
            p.identify_speakers.setChecked(True);p.include_timecodes.setChecked(True)
            wrong=dict(runtime,asr_python=runtime['python'])
            with patch('app.advanced_runtime.configuration',return_value=wrong):p.start_button.click()
            wait_until(lambda:not p.busy())
            assert any(e['event']=='error' for e in events)
            assert (p.audio.property('taskState'),p.transcription.property('taskState'))==('failed','waiting')
            assert p.audio.value()==0 and p.transcription.value()==0
            assert 'No module named' in p.log.toPlainText() and 'No module named' not in p.status.text()
            w.grab().save(str(base/'dependency-failure.png'));report['dependency_failure_states_verified']=True
        if cfg.get('download'):
            w.navigate('download');w.destination.setText(str(exports/'download'))
            w.url.setText(local_url)
            w.start_job(dict(action='queued_download',url=local_url,destination=str(exports/'download'),kind='audio',container='original',height=None))
            wait_until(lambda:not w.busy(),60)
            assert w.last_path and Path(w.last_path).is_file(),w.stage.text()
            report['normal_download']=dict(path=w.last_path,bytes=Path(w.last_path).stat().st_size)
            w.navigate('transcribe')
        if cfg.get('project'):p.load_project(cfg['project'])
        if cfg.get('visual',True):
            for language in ('pt_BR','en','es','de'):
                w.interface_language.setCurrentIndex(w.interface_language.findData(language))
                for width,height in ((1448,1000),(850,600)):
                    w.resize(width,height);settle();p.update_layout_size();settle()
                    assert p.horizontalScrollBar().maximum()==0
                    for control in (p.identify_speakers,p.expected_speakers,p.preview,p.open_result_button):
                        x=control.mapTo(p.widget(),QPoint(0,0)).x()
                        assert 0<=x and x+control.width()<=p.widget().width(),(language,width,control)
                    p.verticalScrollBar().setValue(0);settle();w.grab().save(str(base/f'{language}-{width}.png'))
                    p.ensureWidgetVisible(p.preview);settle();w.grab().save(str(base/f'{language}-{width}-result.png'))
            report['visual_languages_sizes']=8
        report.update(passed=True,ui_tick_max_gap_seconds=round(max(heartbeats or [0]),3));checkpoint()
    except Exception:
        report['error']=traceback.format_exc();report['status']=p.status.text();report['log']=p.log.toPlainText();checkpoint()
        return 1
    finally:
        if server:server.shutdown();server.server_close()
        timer.stop()
        if p.busy():p.cancel();wait_until(lambda:not p.busy(),30)
        w.close();app.processEvents()
    return 0
