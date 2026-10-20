"""Additional real Qt mouse/geometry checks; shared native PCM QA stays reused."""
from pathlib import Path


def run(config):
    from .review_check_096 import run as shared
    return shared(config)


def selection_checks(w,p,base,report,settle,wait):
    from PySide6.QtCore import Qt,QPoint,QPointF,QEvent
    from PySide6.QtGui import QTextCursor,QMouseEvent
    from PySide6.QtWidgets import QApplication
    from . import transcription_project as data
    w.resize(1672,1040);settle()
    # QtTest is installed only in development and intentionally absent from
    # the reused shipping payload. Send real widget events with existing QtGui.
    def mouse(widget,kind,pos,held=False):
        move=kind==QEvent.Type.MouseMove
        event=QMouseEvent(kind,QPointF(pos),QPointF(widget.mapToGlobal(pos)),Qt.MouseButton.NoButton if move else Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton if held else Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(widget,event)
    first=p.review_spans[0];c=QTextCursor(p.preview.document());c.setPosition(first['start']);p.preview.setTextCursor(c);p.preview.ensureCursorVisible();settle()
    def point(position):
        cursor=QTextCursor(p.preview.document());cursor.setPosition(position);return p.preview.cursorRect(cursor).center()
    a=first['start']+len('Olá, café ');b=a+len('café!')
    p.preview.setFocus(Qt.FocusReason.MouseFocusReason)
    mouse(p.preview.viewport(),QEvent.Type.MouseButtonPress,point(a),True)
    mouse(p.preview.viewport(),QEvent.Type.MouseMove,point(b),True)
    mouse(p.preview.viewport(),QEvent.Type.MouseButtonRelease,point(b));settle()
    assert p.preview.textCursor().selectedText()=='café!',p.preview.textCursor().selectedText()
    assert p.active_range and p.active_range['precise']
    assert p.review_player.context['start']==303.25
    # This plain click used to carry the previous selection mode and select an
    # internal segment instead of the entire displayed 12s block.
    mouse(p.preview.viewport(),QEvent.Type.MouseButtonPress,point(first['start']+2),True)
    mouse(p.preview.viewport(),QEvent.Type.MouseButtonRelease,point(first['start']+2));settle()
    assert p.active_range is None and p.review_ids==first['group_ids']
    assert (p.review_player.context['start'],p.review_player.context['end'])==(300.25,312.25)
    mouse(p.preview.viewport(),QEvent.Type.MouseButtonPress,point(p.review_headers[0]['start']+2),True)
    mouse(p.preview.viewport(),QEvent.Type.MouseButtonRelease,point(p.review_headers[0]['start']+2));settle()
    assert p.review_ids==first['group_ids'] and p.review_player.context['start']==300.25
    wait(lambda:p.review_player.loaded_key==p.review_player.context['key'])
    assert p.review_player.waveform.peaks and p.review_player.image.isHidden()
    assert p.review_mode.isHidden() and p.utterance_select.isHidden()
    report['real_mouse_drag_then_block_and_timecode_click']=True
    report['waveform_auto_prepared_without_playback']=True
    name='Participante com nome completo bastante longo para conferir quebra de linha e leitura integral'
    data.rename(p.project,'speaker_01',name);p.render_project();p.advanced_fold.setChecked(True);settle();p.update_layout_size();settle()
    assert p.participant_name.text()==name and not p.participant_name.isHidden()
    assert p.speaker_select.toolTip()==name
    rect=p.participant_name.fontMetrics().boundingRect(p.participant_name.rect(),Qt.TextFlag.TextWordWrap,name)
    assert p.participant_name.height()>=rect.height(),(p.participant_name.height(),rect.height())
    box=p.input_panel.layout();gap=p.start_button.y()-(p.undo_button.y()+p.undo_button.height()) if p.undo_button.isVisible() else 0
    assert gap<30,gap
    report['wrapped_participant_name_and_no_action_gap']=dict(name_fits=True,gap=gap)
    # Only an explicit secondary request enables the 2s context.
    p.review_player.context_options.setCurrentIndex(1)
    wait(lambda:p.review_player.loaded_key==p.review_player.context['key'])
    assert abs(p.review_player.begin-300)<.001
    p.review_player.context_options.setCurrentIndex(0)
    # Preserve the origin action without making a public request.
    from unittest.mock import patch
    from PySide6.QtGui import QDesktopServices
    p.review_player.set_context(dict(p.project['source'],url='https://vimeo.com/123?h=keep'),300.25,312.25)
    with patch.object(QDesktopServices,'openUrl',return_value=True) as opened:
        p.review_player.browser_button.click();assert opened.call_args.args[0].toString()=='https://vimeo.com/123?h=keep#t=300s'
    report['open_origin_kept_and_dispatched_locally']=True
    # Optional video frame is genuine and only requested by its disclosure.
    from PySide6.QtCore import QProcess
    from .paths import media_tools
    video=Path(base)/'local-test-frame.mp4';process=QProcess(w)
    process.start(media_tools()[0],['-nostdin','-v','error','-n','-f','lavfi','-i','testsrc2=size=160x90:rate=2:duration=3','-an','-c:v','mpeg4',str(video)])
    wait(lambda:process.state()==QProcess.ProcessState.NotRunning)
    assert process.exitCode()==0,bytes(process.readAllStandardError())
    player=p.review_player;player.set_context(dict(file=str(video),sample_audio=p.project['source']['sample_audio'],sample_audio_offset=0),1,2)
    assert player.has_video and player.image.isHidden()
    player.frame_button.click();wait(lambda:player.frame is not None)
    assert not player.image.pixmap().isNull() and not player.image.isHidden()
    player.frame_button.click();assert player.image.isHidden()
    report['real_optional_video_frame']=True
