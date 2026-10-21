"""Opt-in real native playback of tempo variants; no inference or network."""
import array,math,time,wave
from pathlib import Path
from PySide6.QtCore import Qt,QPoint,QPointF,QEvent
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication
from .i18n import tr


def speed_checks(w,p,base,report,settle,wait):
    player=p.review_player;player.stop();player.preview_delay.stop();w.resize(1672,1040);settle()
    assert player.speed_button.width()==76 and player.speed_button.isVisibleTo(player)
    fixture=base/'speed-tone.wav';rate=16000
    samples=array.array('h',(int(400*math.sin(2*math.pi*220*i/rate)) for i in range(rate*16)))
    with wave.open(str(fixture),'wb') as stream:stream.setparams((1,2,rate,0,'NONE',''));stream.writeframes(samples.tobytes())
    source=dict(file=str(fixture),sample_audio=str(fixture),sample_audio_offset=300)
    def prepare(start,end,context=0):
        player.context_options.setCurrentIndex(context);player.continuous.setChecked(False)
        player.set_context(source,start,end);player.preview_delay.stop();player.prepare(False)
        wait(lambda:player.process is None)
        assert player.loaded_key==player.context['key'],player.caption.text()
    def ready(value):
        player.set_rate(value);player.prepare_rate(False)
        wait(lambda:player.tempo.process is None)
        assert player.rate_ready==(player.clip,value),player.caption.text()
    def play_to_end():
        start=time.monotonic();player.play_loaded();assert player.playing
        wait(lambda:not player.playing,seconds=16)
        elapsed=time.monotonic()-start
        assert abs(player.timeline.value()-player.timeline.maximum())<=30
        assert player.play_button.property('playback_icon')=='play'
        return elapsed
    report['speed0985']=dict(playback=[],context=[],transitions={})
    prepare(301,311);original_peaks=list(player.waveform.peaks)
    player.device.open(player.clip)
    try:
        player.device.command(f'set {player.device.alias} speed 1500')
        report['speed0985']['mci_direct_speed']='accepted'
    except OSError as exc:report['speed0985']['mci_direct_speed']=str(exc)
    player.device.close()
    for value in (1.,1.5,2.):
        ready(value)
        with wave.open(str(player.play_clip),'rb') as stream:
            count=stream.getnframes();pcm=array.array('h',stream.readframes(count));duration=count/stream.getframerate()
            frequency=sum(pcm[n-1]<=0<pcm[n] for n in range(1,len(pcm)))/duration
        assert abs(frequency-220)<5,(value,frequency)
        assert player.waveform.peaks==original_peaks
        elapsed=play_to_end();assert abs(elapsed-10/value)<.35,(value,elapsed)
        report['speed0985']['playback'].append(dict(rate=value,wall_seconds=elapsed,original_seconds=10,pcm_seconds=duration,pitch_hz=frequency))
        player.stop();player.timeline.setValue(0)
    # Actual position before and after live changes, including a paused change.
    ready(1.5);player.play_loaded();wait(lambda:player.timeline.value()>=1800)
    before=player.media_position();player.set_rate(2);wait(lambda:player.tempo.process is None)
    assert player.playing and abs(player.media_position()-before)<120
    start=player.media_position();settle(500);after=player.media_position();assert 850<after-start<1150
    player.toggle();paused=player.media_position();player.set_rate(1.5);wait(lambda:player.tempo.process is None)
    assert not player.playing and abs(player.timeline.value()-paused)<40
    assert player.play_button.text()==tr('Continuar')
    player.play_loaded();assert player.playing and player.media_position()>=paused-40
    report['speed0985']['transitions']=dict(before_change_ms=before,half_second_source_advance_ms=after-start,paused_source_ms=paused)
    player.stop()
    # Three real context durations, source-domain seek/drag and rate retention.
    def mouse(kind,ratio):
        slider=player.timeline;handle=slider.handle_rect().width();point=QPoint(round(handle/2+ratio*(slider.width()-handle)),slider.height()//2)
        event=QMouseEvent(kind,QPointF(point),QPointF(slider.mapToGlobal(point)),Qt.MouseButton.NoButton if kind==QEvent.Type.MouseMove else Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton if kind==QEvent.Type.MouseButtonRelease else Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(slider,event)
    for value in (1.,1.5,2.):
        prepare(304,306,1);assert player.begin==302 and player.duration==6
        ready(value);elapsed=play_to_end();assert abs(elapsed-6/value)<.35
        player.timeline.setValue(0);player.play_loaded();settle(80)
        mouse(QEvent.Type.MouseButtonPress,.2);mouse(QEvent.Type.MouseButtonRelease,.2)
        assert abs(player.media_position()-1200)<80
        mouse(QEvent.Type.MouseButtonPress,.2);mouse(QEvent.Type.MouseMove,.65)
        assert abs(player.waveform.position-.65)<.02
        mouse(QEvent.Type.MouseButtonRelease,.65);assert abs(player.media_position()-3900)<100
        player.tick();assert abs(player.waveform.position-player.media_position()/6000)<.02
        assert player.play_button.property('playback_icon')=='pause'
        w.grab().save(str(base/f'speed-{value:g}-playing.png'))
        player.stop();report['speed0985']['context'].append(dict(rate=value,wall_seconds=elapsed,original_interval=[302,308]))
    retained=player.rate;prepare(305,308);assert player.rate==retained
    ready(2);player.play_loaded();player.close_player();settle(100)
    assert not player.device.opened and not player.playing and player.tempo.process is None and not player.tempo.files
    prepare(302,314);player.set_rate(1.5);player.close_player();settle(100)
    assert not player.device.opened and player.tempo.process is None and not player.tempo.files
    report['speed0985']['cancel_pending_tempo_releases_media']=True
    assert not hasattr(player,'stop_button')
    player.populate_speeds();assert len(player.speed_menu.actions())==3
    assert [action.isChecked() for action in player.speed_menu.actions()]==[value==player.rate for value in (1.,1.5,2.)]
    for control in player.context_options.buttons:
        assert control.height()==player.play_button.height()==player.speed_button.height()
        assert 'font-size:12px' in control.styleSheet() and 'font-size:12px' in player.play_button.styleSheet()
    player.set_rate(1);player.context_options.setCurrentIndex(0)
    report['speed0985']['session_retention_cleanup_seek_pitch_and_controls']=True
