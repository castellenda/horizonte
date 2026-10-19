"""Opt-in review/player QA over a copied existing result; never public media."""
import copy,json,os,shutil,sys,time,traceback
from pathlib import Path


def run(config):
    cfg=json.loads(Path(config).read_text(encoding='utf-8-sig'));base=Path(cfg['output']);base.mkdir(parents=True,exist_ok=True)
    os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(base/'state'))
    from PySide6.QtCore import QEventLoop,QTimer,QPoint
    from PySide6.QtWidgets import QApplication,QInputDialog,QFileDialog,QBoxLayout
    from unittest.mock import patch
    from .ui import Window,STYLE
    from . import transcription_project as data
    from .i18n import tr
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    w=Window();w.resize(1672,1040);w.show();w.navigate('transcribe');p=w.transcription_page
    report=dict(passed=False,frozen=bool(getattr(sys,'frozen',False)),executable=sys.executable)
    def settle(ms=40):
        loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec();app.processEvents()
    def wait(condition,seconds=30):
        end=time.monotonic()+seconds
        while not condition():
            if time.monotonic()>end:raise TimeoutError(p.review_player.caption.text()+' '+str(getattr(p.review_player,'last_frame_error','')))
            settle()
    try:
        target=base/'working-project.json';shutil.copy2(cfg['project'],target);p.load_project(target)
        original=copy.deepcopy(p.project['document']);first=original['segments'][0];p.focus_identifiers([first['id']])
        player=p.review_player;wait(lambda:player.frame is not None)
        assert player.frame.is_file() and not player.image.pixmap().isNull()
        shutil.copy2(player.frame,base/'selected-frame.png');report['real_local_frame']=True
        player.prepare(play=False);wait(lambda:player.process is None and player.clip is not None)
        assert player.clip.is_file();report['real_context_audio_seconds']=player.duration
        assert abs(player.begin-max(p.project['source'].get('sample_audio_offset',0),first['start']-2))<.01
        if cfg.get('native_audio',True):
            player.play_loaded();settle(180)
            assert player.device.opened and player.playing,player.caption.text()
            player.tick();position=player.device.position();assert position>0
            player.toggle();assert player.device.mode()=='paused'
            player.timeline.setValue(min(500,player.timeline.maximum()//2));player.play_loaded();settle(120);player.tick()
            report['native_audio']=dict(passed=True,position_ms=player.device.position(),absolute_begin=player.begin)
            player.stop();assert not player.device.opened
        group=next((s for s in p.review_spans if len(s['group_ids'])>1),None)
        if group:
            identifiers=group['group_ids'];second=next(s for s in p.review_spans if s['id']==identifiers[1])
            cursor=p.preview.textCursor();cursor.setPosition(second['start']+1);p.preview.setTextCursor(cursor)
            assert p.review_ids==[second['id']]
            row=next(r for r in original['segments'] if r['id']==second['id']);assert player.context['start']==row['start']
            index=next(i for i in range(p.utterance_select.count()) if p.utterance_select.itemData(i)==identifiers)
            p.utterance_select.setCurrentIndex(index);assert p.review_ids==identifiers and p.revision_text.isReadOnly()
            report['exact_group_and_utterance_selection']=True
        p.focus_identifiers([first['id']]);p.revision_text.setPlainText('Correção local para testar a revisão contextual.');p.apply_text_button.click()
        assert p.project['document']==original and 'Correção local' in p.preview.toPlainText()
        p.undo_button.click();assert p.project['document']==original and first['id'] not in p.project['edits'].get('texts',{})
        p.focus_identifiers([first['id']]);p.revision_text.setPlainText('Correção local para testar a revisão contextual.');p.save_result_button.click()
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(target),'')),patch.object(p,'start',side_effect=AssertionError('ML invoked during reopen')):p.open_result_button.click()
        assert p.project['edits']['texts'][first['id']].startswith('Correção local') and p.project['document']==original
        if p.project['document']['speakers']:
            with patch.object(QInputDialog,'getText',return_value=('Participante com nome completo longo para revisar sem cortar',True)):p.rename_button.click()
            assert p.participant_name.text()=='Participante com nome completo longo para revisar sem cortar'
            with patch.object(QInputDialog,'getItem',side_effect=lambda *a,**k:(a[3][-1],True)):p.correct_button.click()
            assert p.project['edits']['assignments'] and p.project['document']==original
            if len(data.active_speakers(p.project))>1:
                with patch.object(QInputDialog,'getItem',side_effect=lambda *a,**k:(a[3][0],True)):p.merge_button.click()
                assert len(data.active_speakers(p.project))<len(original['speakers']);p.undo_button.click()
        for kind in ('txt','srt','vtt','json'):
            path=base/('revised.'+kind)
            with patch.object(QFileDialog,'getSaveFileName',return_value=(str(path),f'{kind.upper()} (*.{kind})')):p.export_result_button.click()
            assert path.is_file()
            if kind!='json':assert 'Correção local' in path.read_text(encoding='utf-8')
        exported=data.load(base/'revised.json');assert exported['document']==original
        p.view_speakers.setChecked(False);p.view_timecodes.setChecked(False);assert p.copy_text()
        assert 'Correção local' in app.clipboard().text() and '→' not in app.clipboard().text()
        p.search_text.setText('Correção local');p.find_in_text();assert p.review_ids==[first['id']]
        p.view_speakers.setChecked(bool(original['speakers']));p.view_timecodes.setChecked(True)
        report['review_edit_undo_names_assign_merge_copy_exports_save_reopen']=True
        source=p.project['source'];p.source.setCurrentIndex(p.source.findData('local'))
        if source.get('file'):p.local_path=source['file'];p.local_file.setText(Path(source['file']).name)
        p.metadata_event=dict(title=source.get('title','Resultado local'),duration=original['metadata'].get('duration'),platform='Arquivo local');p.render_metadata()
        p.identify_speakers.setChecked(bool(original['speakers']));p.include_timecodes.setChecked(True)
        p.handle_event(dict(event='complete',paths=[str(target)],preview=p.preview.toPlainText()))
        p.status.setText(tr('Resultado aberto sem reprocessamento.'));p.details_button.setChecked(False)
        report['screens']=[]
        for language in ('pt_BR','en','es','de'):
            w.interface_language.setCurrentIndex(w.interface_language.findData(language))
            for width,height in ((1672,1040),(1448,1000),(1100,800),(850,600)):
                w.resize(width,height);settle();p.update_layout_size();settle()
                assert p.horizontalScrollBar().maximum()==0,(language,width,p.horizontalScrollBar().maximum())
                assert (p.results_row.direction()==QBoxLayout.Direction.LeftToRight)==(p.layout_mode=='three')
                for control in (p.input_panel,p.text_card,p.review_panel,p.preview,p.participant_name):
                    if not control.isVisibleTo(p):continue
                    x=control.mapTo(p.widget(),QPoint(0,0)).x();assert 0<=x and x+control.width()<=p.widget().width(),(language,width,x,control.width(),p.widget().width())
                p.verticalScrollBar().setValue(0);settle();w.grab().save(str(base/f'{language}-{width}.png'))
                p.ensureWidgetVisible(player.play_button);settle();w.grab().save(str(base/f'{language}-{width}-review.png'))
                report['screens'].append(dict(language=language,width=width,mode=p.layout_mode))
        report['passed']=True
    except Exception:report['error']=traceback.format_exc();report['status']=p.status.text();report['player']=p.review_player.caption.text()
    finally:
        p.review_player.close_player();w.close();app.processEvents()
        (base/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0 if report['passed'] else 1
