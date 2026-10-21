"""Opt-in 0.9.6 local QA: real PCM/clock boundaries, text ranges and geometry."""
import array,copy,hashlib,json,math,os,shutil,sys,time,traceback,wave
from pathlib import Path


def run(config):
    cfg=json.loads(Path(config).read_text(encoding='utf-8-sig'));base=Path(cfg['output']);base.mkdir(parents=True,exist_ok=True)
    os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(base/'state'))
    from PySide6.QtCore import QEventLoop,QTimer,QPoint
    from PySide6.QtGui import QTextCursor
    from PySide6.QtWidgets import QApplication
    from .ui import Window,STYLE
    from . import transcription_project as data,review_selection as ranges
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    w=Window();w.resize(1672,1040);w.show();w.navigate('transcribe');p=w.transcription_page;player=p.review_player
    report=dict(passed=False,frozen=bool(getattr(sys,'frozen',False)),executable=sys.executable,pcm=[],native=[],screens=[])
    def settle(ms=30):
        loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec();app.processEvents()
    def wait(condition,seconds=30):
        deadline=time.monotonic()+seconds
        while not condition():
            if time.monotonic()>deadline:raise TimeoutError(player.caption.text())
            settle()
    def prepare(source,start,end):
        player.set_context(source,start,end);player.prepare(False)
        wait(lambda:player.process is None)
        assert player.loaded_key==player.context['key'],player.caption.text()
        assert player.clip and player.clip.is_file()
    try:
        # Quiet deterministic PCM with different samples at each source instant.
        fixture=base/'timing.wav';rate=16000
        pcm=array.array('h',(int(400*math.sin(2*math.pi*(170+i/(rate*3))*i/rate)) for i in range(rate*20)))
        with wave.open(str(fixture),'wb') as stream:stream.setparams((1,2,rate,0,'NONE',''));stream.writeframes(pcm.tobytes())
        source=dict(kind='local',file=str(fixture),sample_audio=str(fixture),sample_audio_offset=300)
        for start,end in ((300,300.25),(300.25,312.25),(310.2,311.3),(319,320)):
            prepare(source,start,end)
            with wave.open(str(player.clip),'rb') as stream:actual=stream.readframes(stream.getnframes())
            expected=pcm[round((start-300)*rate):round((end-300)*rate)].tobytes()
            assert actual==expected,(start,end,len(actual),len(expected))
            report['pcm'].append(dict(start=start,end=end,begin=player.begin,duration=player.duration,sha256=hashlib.sha256(actual).hexdigest()))
        # Full 12s native playback, beginning at exactly the displayed interval.
        prepare(source,300.25,312.25);player.play_loaded();settle(100);player.tick()
        first=player.device.position();assert 0<first<250
        player.toggle();paused=player.device.position();settle(120);assert abs(player.device.position()-paused)<5
        player.toggle();settle(100);assert player.device.position()>=paused
        wait(lambda:player.device.mode()!='playing',15);player.tick();last=player.device.position()
        assert abs(last-12000)<=2,(last,player.caption.text());assert not player.playing
        report['native'].append(dict(interval=[300.25,312.25],initial_ms=first,paused_ms=paused,final_ms=last,stop_error_ms=last-12000))
        # Seek near each edge and ensure native stop, not a GUI timer cutoff.
        for start,end in ((300,300.25),(310.2,311.3),(319,320)):
            prepare(source,start,end);player.timeline.setValue(max(0,player.timeline.maximum()-100));player.play_loaded()
            wait(lambda:player.device.mode()!='playing',3);player.tick()
            pos=player.device.position();assert abs(pos-player.timeline.maximum())<=2
            report['native'].append(dict(interval=[start,end],final_ms=pos))
        player.stop();player.context_options.setCurrentIndex(1);prepare(source,301,302)
        assert player.begin==300 and abs(player.duration-4)<.001
        player.context_options.setCurrentIndex(0);player.continuous.setChecked(True);prepare(source,317,318)
        assert player.begin==317 and abs(player.duration-3)<.001
        assert player.waveform.peaks and max(player.waveform.peaks)>0
        player.wave_seek(.5);assert abs(player.timeline.value()-1500)<=1
        report['optional_context_continuous_waveform_seek']=True
        player.continuous.setChecked(False)
        # Result source with an absolute offset, then edit the second repeated word.
        rows=[]
        for n,(a,b) in enumerate(((300.25,306.25),(306.25,312.25),(315,319))):
            words=['Olá,','café','café!','final.'];length=(b-a)/4
            rows.append(dict(id=str(n),start=a,end=b,text=' '.join(words),speaker_id='A' if n<2 else 'B',
                overlap=n==2,ambiguous=n==2,candidates=[],words=[dict(text=word,start=a+i*length,end=a+(i+1)*length,
                alignment_status='aligned',alignment_score=.9) for i,word in enumerate(words)]))
        project=data.create(dict(metadata={},speakers=dict(A={},B={}),segments=rows,diarization={}),source,dict(speakers=True,timecodes=True))
        target=base/'project.json';data.save(project,target);p.load_project(target);original=copy.deepcopy(p.project['document'])
        header=p.review_headers[0];cursor=p.preview.textCursor();cursor.setPosition(header['start']+1);p.preview.setTextCursor(cursor)
        assert (player.context['start'],player.context['end'])==(300.25,312.25)
        span=p.review_spans[0];start=span['start']+ranges.units('Olá, café ');end=start+ranges.units('café!')
        cursor.setPosition(start);cursor.setPosition(end,QTextCursor.MoveMode.KeepAnchor);p.preview.setTextCursor(cursor)
        assert p.active_range['precise'] and p.revision_text.toPlainText()=='café!'
        assert (player.context['start'],player.context['end'])==(303.25,304.75)
        p.revision_text.setPlainText('chá!');p.save_project();p.load_project(target)
        assert p.project['document']==original and data.text_for(p.project,p.project['document']['segments'][0])=='Olá, café chá! final.'
        for kind in ('txt','srt','vtt','json'):data.export(p.project,base/('revised.'+kind),kind)
        p.undo_review();assert data.text_for(p.project,p.project['document']['segments'][0])=='Olá, café café! final.'
        bound=player.context['key'];p.url.setText('https://example.invalid/unrelated');assert player.context['key']==bound
        report['exact_ranges_save_reopen_exports_undo_project_binding']=True
        if cfg.get('ux097'):
            from .review_check_097 import selection_checks
            selection_checks(w,p,base,report,settle,wait)
        if cfg.get('ux0981'):
            from .review_check_0981 import correction_checks
            correction_checks(w,p,base,report,settle)
        if cfg.get('ux0982'):
            from .review_check_0982 import usability_checks
            usability_checks(w,p,base,report,settle)
        if cfg.get('ux0983'):
            from .review_check_0983 import refinement_checks
            refinement_checks(w,p,base,report,settle,wait)
        if cfg.get('ux0985'):
            from .review_check_0985 import speed_checks
            speed_checks(w,p,base,report,settle,wait)
        # Existing real podcast result is read-only; inspect media/timing without ML.
        if cfg.get('project'):
            existing=data.load(cfg['project']);copy_path=base/'existing-project.json';data.save(existing,copy_path);p.load_project(copy_path)
            group=next(g for g in data.groups(existing) if 10<=g['end']-g['start']<=25)
            p.focus_identifiers(group['ids']);prepare(existing['source'],group['start'],group['end'])
            assert abs(player.begin-group['start'])<.001
            sample=Path(existing['source']['sample_audio']);offset=existing['source']['sample_audio_offset']
            with wave.open(str(sample),'rb') as original_stream:
                original_stream.setpos(round((group['start']-offset)*original_stream.getframerate()))
                expected=original_stream.readframes(round((group['end']-group['start'])*original_stream.getframerate()))
            with wave.open(str(player.clip),'rb') as clipped:actual=clipped.readframes(clipped.getnframes())
            assert expected==actual,'Actual podcast crop differs from aligned source'
            assert player.waveform.peaks and not hasattr(player,'image')
            report['existing_podcast_exact_pcm']=dict(start=group['start'],end=group['end'],offset=offset,sha256=hashlib.sha256(actual).hexdigest())
        if cfg.get('alignment_project'):
            # Read the user's saved result without changing it or rerunning ML.
            real_path=Path(cfg['alignment_project']);before_hash=hashlib.sha256(real_path.read_bytes()).hexdigest()
            existing=data.load(real_path);copy_path=base/'alignment-project.json';data.save(existing,copy_path);p.load_project(copy_path)
            spans={s['id']:s for s in p.review_spans}
            start=spans['utterance-52']['start'];end=spans['utterance-54']['end']
            cursor=p.preview.textCursor();cursor.setPosition(start);cursor.setPosition(end,QTextCursor.MoveMode.KeepAnchor);p.preview.setTextCursor(cursor)
            value=p.active_range;assert value['precise'] and value['partial']
            assert (value['start'],value['end'])==(103.711,108.909)
            prepare(existing['source'],value['start'],value['end'])
            with wave.open(str(existing['source']['sample_audio']),'rb') as original_stream:
                rate=original_stream.getframerate();offset=existing['source'].get('sample_audio_offset',0)
                original_stream.setpos(round((value['start']-offset)*rate));expected=original_stream.readframes(round((value['end']-value['start'])*rate))
            with wave.open(str(player.clip),'rb') as stream:actual=stream.readframes(stream.getnframes())
            assert actual==expected
            assert hashlib.sha256(real_path.read_bytes()).hexdigest()==before_hash
            p.preview.ensureCursorVisible();settle();w.grab().save(str(base/'real-partial-alignment.png'))
            report['real_partial_alignment']=dict(start=value['start'],end=value['end'],pcm_matches=True,original_sha256=before_hash)
        for language in ('pt_BR','en','es','de'):
            w.interface_language.setCurrentIndex(w.interface_language.findData(language))
            for width,height in ((1672,1040),(1448,1000),(1100,800),(850,600)):
                w.resize(width,height);settle();p.update_layout_size();settle()
                if p.tabbed:p.compact_tabs.setCurrentWidget(p.text_card);settle()
                assert p.horizontalScrollBar().maximum()==0,(language,width,p.horizontalScrollBar().maximum())
                for control in (p.selection_kind,p.revision_text,player.context_options,p.preview):
                    x=control.mapTo(p.widget(),QPoint()).x();assert x>=0 and x+control.width()<=p.widget().width()
                if p.tabbed:p.compact_tabs.setCurrentWidget(p.review_scroller);settle()
                p.review_scroller.verticalScrollBar().setValue(0);p.ensureWidgetVisible(p.review_scroller);settle();w.grab().save(str(base/f'{language}-{width}-review.png'))
                if p.tabbed:
                    before=copy.deepcopy(p.project);text_widget=p.preview
                    p.compact_tabs.setCurrentWidget(p.input_scroller);settle();p.update_layout_size();settle();w.grab().save(str(base/f'{language}-{width}-settings.png'))
                    p.compact_tabs.setCurrentWidget(p.text_card);settle()
                    assert p.project==before and p.preview is text_widget
                    report['compact_tabs_preserve_project_and_widgets']=True
                p.verticalScrollBar().setValue(0);settle();w.grab().save(str(base/f'{language}-{width}.png'))
                report['screens'].append(dict(language=language,width=width,mode=p.layout_mode,status_height=p.operation.height(),input_scroll=p.input_scroller.verticalScrollBar().maximum(),review_scroll=p.review_scroller.verticalScrollBar().maximum(),outer_scroll=p.verticalScrollBar().maximum()))
        # No media: no stale clip or previous source can be played.
        player.set_context(dict(file=str(base/'missing.wav')),1,2);assert not player.play_button.isEnabled() and player.loaded_key is None
        report['missing_media_disabled']=True;report['passed']=True
    except Exception:report['error']=traceback.format_exc();report['player']=player.caption.text()
    finally:
        player.close_player();w._closing=True;w.close();app.processEvents()
        (base/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0 if report['passed'] else 1
