"""Real mouse/native audio and speaker edits, shared by source and frozen QA."""
import copy
from pathlib import Path
from PySide6.QtCore import Qt,QPoint,QPointF,QEvent
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication,QCheckBox
from . import transcription_project as data
from .i18n import tr


def refinement_checks(w,p,base,report,settle,wait):
    player=p.review_player;w.resize(1672,1040);settle();p.update_layout_size();settle()
    def mouse(widget,kind,point):
        move=kind==QEvent.Type.MouseMove;held=kind!=QEvent.Type.MouseButtonRelease
        event=QMouseEvent(kind,QPointF(point),QPointF(widget.mapToGlobal(point)),Qt.MouseButton.NoButton if move else Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton if held else Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(widget,event)
    def point(ratio):
        slider=player.timeline;handle=slider.handle_rect().width()
        return QPoint(round(handle/2+ratio*(slider.width()-handle)),slider.height()//2)
    def prepare(start,end,context=0,continuous=False):
        player.context_options.setCurrentIndex(context);player.continuous.setChecked(continuous)
        player.set_context(source,start,end);player.prepare(False);wait(lambda:player.process is None)
        assert player.loaded_key==player.context['key']
    def click(ratio):
        at=point(ratio);mouse(player.timeline,QEvent.Type.MouseButtonPress,at);mouse(player.timeline,QEvent.Type.MouseButtonRelease,at)
    source=dict(kind='local',file=str(base/'timing.wav'),sample_audio=str(base/'timing.wav'),sample_audio_offset=300)
    p.focus_identifiers(data.groups(p.project)[0]['ids'])
    prepare(300.25,312.25)
    for ratio in (.1,.5,.85):
        click(ratio);expected=round(player.timeline.maximum()*ratio)
        assert abs(player.timeline.value()-expected)<50
        assert player.clock.text().startswith(data.timestamp(player.begin+player.timeline.value()/1000,True))
        assert abs(player.waveform.position-ratio)<.01
    click(.2);player.play_loaded();settle(90);player.tick()
    assert player.playing and player.play_button.property('playback_icon')=='pause' and player.play_button.text()==tr('Pausar')
    w.grab().save(str(base/'player-playing-pause.png'))
    mouse(player.timeline,QEvent.Type.MouseButtonPress,point(.3));paused=player.device.position()
    mouse(player.timeline,QEvent.Type.MouseMove,point(.6));preview=player.clock.text();settle(100)
    assert abs(player.device.position()-paused)<5 and player.clock.text()==preview
    mouse(player.timeline,QEvent.Type.MouseButtonRelease,point(.6));target=player.timeline.value();settle(100)
    actual=player.device.position();assert target<=actual<target+250,(target,actual)
    player.tick();assert abs(player.waveform.position-actual/player.timeline.maximum())<.02
    player.toggle();assert not player.playing and player.play_button.property('playback_icon')=='play'
    mouse(player.timeline,QEvent.Type.MouseButtonPress,point(.5));mouse(player.timeline,QEvent.Type.MouseMove,point(.9))
    assert player.clock.text()!=preview
    mouse(player.timeline,QEvent.Type.MouseButtonRelease,point(.9));assert not player.playing and not player.device.opened
    player.toggle();settle(80);assert player.device.position()>=player.timeline.value()
    # Seeking to the end while playing must stop there, never restart at zero.
    click(1);assert player.timeline.value()==player.timeline.maximum() and not player.playing
    player.stop();assert player.play_button.property('playback_icon')=='play' and not hasattr(player,'stop_button')
    prepare(301,302,context=1);click(.5);assert abs(player.begin+player.timeline.value()/1000-302)<.05
    prepare(317,318,continuous=True);click(.8);assert abs(player.begin+player.timeline.value()/1000-319.4)<.05
    player.stop();player.context_options.setCurrentIndex(0);player.continuous.setChecked(False)
    report['ux0983_native_click_drag_pause_resume_clock_offset_context']=dict(seek_target_ms=target,native_position_ms=actual,paused_drift_limit_ms=5)
    # Manual attribution uses the existing immutable utterance IDs, never text
    # matching or an operation on all unidentified segments.
    project=copy.deepcopy(p.project);row=next(r for r in project['document']['segments'] if r.get('ambiguous'))
    another=copy.deepcopy(row);another.update(id='qa-unresolved-other',start=318,end=319);project['document']['segments'].append(another)
    ids=data.active_speakers(project);data.rename(project,ids[0],'Participante α');data.rename(project,ids[1],'Participante β')
    target_path=base/'speaker-project.json';data.save(project,target_path);p.load_project(target_path);original=copy.deepcopy(p.project['document'])
    p.focus_identifiers([row['id']]);assert not p.assignment_apply.isEnabled()
    assert not hasattr(p,'full_range_button') and p.selection_kind.isHidden()
    assert None not in p.assignment_buttons and '(' not in p.selection_speaker.text()
    visual=p.preview.toPlainText()
    assert ']\n'+tr('Locutor indefinido')+' ['+tr('Sobreposição')+']: ' in visual
    for header in p.review_headers:
        if header['kind']=='timecode':
            raw=visual.encode('utf-16-le');assert raw[header['end']*2:(header['end']+1)*2].decode('utf-16-le')=='\n'
    assert len(p.block_segments)==p.preview.document().blockCount()
    report['ux0984_separate_timecode_neutral_unknown_overlap_no_redundant_controls']=True

    assert p.assignment_buttons[ids[0]].toolTip()=='Participante α'
    p.assignment_buttons[ids[0]].click();assert row['id'] not in p.project['edits']['assignments']
    p.assignment_apply.click();assert p.project['edits']['assignments']=={row['id']:ids[0]}
    assert p.project['document']==original and tr('Sobreposição') in p.preview.toPlainText()
    p.save_project();p.reset_project();p.load_project(target_path);p.focus_identifiers([row['id']])
    assert p.project['edits']['assignments'][row['id']]==ids[0]
    for kind in ('txt','srt','vtt','json'):
        target_file=base/('speaker-correction.'+kind);data.export(p.project,target_file,kind)
        assert 'Participante α' in target_file.read_text(encoding='utf-8')
    p.undo_review();p.focus_identifiers([row['id']]);p.assignment_buttons[ids[1]].click();p.assignment_apply.click();assert p.project['edits']['assignments'][row['id']]==ids[1]
    assert None not in p.assignment_buttons
    p.undo_review();assert row['id'] not in p.project['edits']['assignments']
    assert another['id'] not in p.project['edits']['assignments'] and p.project['document']==original
    assert p.selection_timecode.text()=='['+data.timestamp(row['start'],True)+' → '+data.timestamp(row['end'],True)+']'
    assert '#62C5E8' in p.selection_timecode.styleSheet() and 'italic' in p.selection_timecode.styleSheet()
    assert p.preview.extraSelections() and not hasattr(p,'internal_button') and p.utterance_select.isHidden()
    assert p.advanced_group.findChildren(QCheckBox)==[]
    report['ux0983_explicit_assignment_names_exports_undo_overlap_scoped']=True
    p.advanced_fold.setChecked(True)
    for language in ('pt_BR','en','es','de'):
        w.interface_language.setCurrentIndex(w.interface_language.findData(language))
        for width,height in ((1672,1000),(1100,800),(850,650)):
            w.resize(width,height);settle();p.update_layout_size();settle()
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.review_scroller);settle()
            p.review_scroller.verticalScrollBar().setValue(0);w.grab().save(str(base/f'ux0983-{language}-{width}-review.png'))
            for control in (p.assignment_apply,player.play_button,player.speed_button):assert control.height()>=30
            assert player.play_button.height()==player.speed_button.height() and abs(player.context_options.buttons[0].width()-player.context_options.buttons[1].width())<=1
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.input_scroller);settle()
            p.input_scroller.verticalScrollBar().setValue(0);w.grab().save(str(base/f'ux0983-{language}-{width}-settings.png'))
            assert p.input_panel.width()<=p.input_scroller.viewport().width()
            for switch in (p.identify_speakers,p.include_timecodes,p.range_enabled):
                assert switch.width()>=80 and switch.height()>=switch.heightForWidth(switch.width())
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.text_card);settle()
    report['ux0983_four_languages_three_windows_switches_timecode_neutral_panel']=True
