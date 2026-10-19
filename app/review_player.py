"""Local, asynchronous frame/audio preview. Existing FFmpeg + Windows MCI only."""
import ctypes,os,uuid,wave
from pathlib import Path
from PySide6.QtCore import QProcess,QTimer,Qt,Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QSlider
from .interface import label,button,compact
from .paths import data_dir,media_tools
from .i18n import tr


class WaveDevice:
    def __init__(self):self.alias='hd'+uuid.uuid4().hex;self.opened=False;self.api=None
    def command(self,text):
        if os.name!='nt':raise OSError('Windows audio is unavailable')
        if self.api is None:
            self.api=ctypes.WinDLL('winmm');self.api.mciSendStringW.argtypes=[ctypes.c_wchar_p,ctypes.c_wchar_p,ctypes.c_uint,ctypes.c_void_p]
        result=ctypes.create_unicode_buffer(512);error=self.api.mciSendStringW(text,result,512,None)
        if error:
            self.api.mciGetErrorStringW(error,result,512);raise OSError(result.value or str(error))
        return result.value
    def open(self,path):
        self.close();filename=str(Path(path).resolve())
        # The legacy waveaudio string parser rejects some deep long paths.
        # This is another name for the same file, never a copy or system change.
        kernel=ctypes.WinDLL('kernel32');kernel.GetShortPathNameW.argtypes=[ctypes.c_wchar_p,ctypes.c_wchar_p,ctypes.c_uint]
        short=ctypes.create_unicode_buffer(32768);length=kernel.GetShortPathNameW(filename,short,len(short))
        if 0<length<len(short):filename=short.value
        self.command(f'open "{filename}" type waveaudio alias {self.alias}');self.opened=True
        self.command(f'set {self.alias} time format milliseconds')
    def play(self,position=0):self.command(f'play {self.alias} from {max(0,int(position))}')
    def pause(self):self.command(f'pause {self.alias}')
    def position(self):return int(self.command(f'status {self.alias} position'))
    def mode(self):return self.command(f'status {self.alias} mode')
    def close(self):
        if self.opened:
            try:self.command(f'close {self.alias}')
            except OSError:pass
        self.opened=False


class ReviewPlayer(QWidget):
    positionChanged=Signal(float)
    prepared=Signal(str)
    def __init__(self,parent=None):
        super().__init__(parent);self.setMinimumWidth(0);self.device=WaveDevice();self.context=None
        self.process=None;self.frame_process=None;self.clip=None;self.frame=None;self.loaded_key=None;self.playing=False
        self.begin=0;self.duration=0;self.generation=0;self.prepare_only=False
        box=QVBoxLayout(self);box.setContentsMargins(0,0,0,0);box.setSpacing(8)
        box.addWidget(label(tr('Revisão do trecho'),'title'))
        self.image=QLabel(tr('Selecione uma fala para revisar.'));self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setMinimumHeight(145);self.image.setMaximumHeight(180);self.image.setMinimumWidth(0)
        self.image.setStyleSheet('background:#0B1721;border:1px solid #304B5B;border-radius:8px;color:#A8BDD0;')
        box.addWidget(self.image)
        self.caption=label(tr('Áudio local e prévia sincronizada.'),'muted');self.caption.setWordWrap(True);box.addWidget(self.caption)
        self.timeline=QSlider(Qt.Orientation.Horizontal);self.timeline.setEnabled(False);box.addWidget(self.timeline)
        self.timeline.setStyleSheet('QSlider::groove:horizontal{height:5px;background:#283C49;border-radius:2px;}QSlider::handle:horizontal{width:12px;margin:-5px 0;background:#55E2AB;border-radius:6px;}QSlider::sub-page:horizontal{background:#55E2AB;}QSlider::handle:horizontal:disabled{background:#667382;}')
        self.clock=label('00:00:00.000','muted');box.addWidget(self.clock)
        actions=QHBoxLayout();self.play_button=compact(button(tr('Ouvir trecho'),'play',self.toggle),34)
        self.stop_button=compact(button(tr('Parar'),'close',self.stop),34);actions.addWidget(self.play_button);actions.addWidget(self.stop_button);box.addLayout(actions)
        self.context_note=label(tr('Contexto: até 2 segundos.'),'muted');self.context_note.setWordWrap(True);box.addWidget(self.context_note)
        self.timer=QTimer(self);self.timer.setInterval(80);self.timer.timeout.connect(self.tick)
        self.frame_delay=QTimer(self);self.frame_delay.setSingleShot(True);self.frame_delay.setInterval(180);self.frame_delay.timeout.connect(self.make_frame)
        self.timeline.sliderReleased.connect(self.seek);self.play_button.setEnabled(False);self.stop_button.setEnabled(False)

    def set_context(self,source,start,end):
        audio=Path(source.get('sample_audio') or '');offset=float(source.get('sample_audio_offset') or 0)
        if not audio.is_file():audio=Path(source.get('file') or '');offset=0
        video=Path(source.get('file') or '')
        key=(str(audio),offset,float(start),float(end),str(video))
        if self.context and self.context['key']==key:return
        self.stop();self.generation+=1;self.context=dict(key=key,audio=audio,offset=offset,start=float(start),end=float(end),video=video)
        self.frame_time=float(start)
        if self.frame:self.frame.unlink(missing_ok=True)
        self.frame=None;self.image.clear();self.image.setText(tr('Prévia do ponto selecionado'))
        self.play_button.setEnabled(audio.is_file());self.stop_button.setEnabled(False);self.timeline.setEnabled(False)
        from .transcription_project import timestamp
        self.clock.setText(timestamp(start,True)+' → '+timestamp(end,True))
        self.caption.setText(tr('Áudio local e prévia sincronizada.') if audio.is_file() else tr('Áudio de origem indisponível para ouvir.'))
        self.frame_delay.start()

    def cache(self,suffix):
        folder=data_dir()/'review-player';folder.mkdir(parents=True,exist_ok=True)
        return folder/(uuid.uuid4().hex+suffix)

    def make_frame(self,audio_only=False):
        if not self.context:return
        if self.frame_process:self.frame_process.kill()
        c=self.context;video=c['video'];is_video=not audio_only and video.is_file() and video.suffix.lower() in ('.mp4','.mkv','.mov','.webm','.avi','.m4v')
        source=video if is_video else c['audio']
        if not source.is_file():return
        target=self.cache('.png');process=QProcess(self);self.frame_process=process;generation=self.generation
        args=['-nostdin','-v','error','-n','-ss',str(max(0,self.frame_time-(0 if is_video else c['offset']))),'-i',str(source)]
        if is_video:args+=['-vf','scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2','-frames:v','1']
        else:args+=['-t',str(max(.1,min(10,c['end']-c['start']))),'-filter_complex','showwavespic=s=640x220:colors=0x55E2AB','-frames:v','1']
        def finish(code,*unused):
            current=self.frame_process is process
            if current:self.frame_process=None
            if current and generation==self.generation and code==0 and target.is_file():
                if self.frame:self.frame.unlink(missing_ok=True)
                self.frame=target;self.repaint_frame()
            else:
                self.last_frame_error=bytes(process.readAllStandardError()).decode('utf-8','replace')
                target.unlink(missing_ok=True)
                if current and generation==self.generation:
                    if is_video:self.make_frame(True)
                    else:self.image.setText(tr('Prévia de imagem indisponível. O áudio continua disponível.'))
            process.deleteLater()
        process.finished.connect(finish);process.start(media_tools()[0],args+['-threads','1',str(target)])

    def repaint_frame(self):
        if self.frame and self.frame.is_file():
            pixmap=QPixmap(str(self.frame));self.image.setPixmap(pixmap.scaled(max(100,self.image.width()-4),self.image.height()-4,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,event):super().resizeEvent(event);self.repaint_frame()

    def toggle(self):
        if self.playing:
            try:self.device.pause();self.playing=False;self.timer.stop();self.play_button.setText(tr('Reproduzir'))
            except OSError as exc:self.fail(exc)
            return
        if self.context and self.loaded_key==self.context['key'] and self.clip and self.clip.is_file():self.play_loaded();return
        self.prepare()

    def prepare(self,play=True):
        if not self.context or not self.context['audio'].is_file():
            self.caption.setText(tr('Áudio de origem indisponível para ouvir.'));self.play_button.setEnabled(False);return
        self.stop();self.generation+=1;generation=self.generation;c=self.context
        self.begin=max(c['offset'],c['start']-2);end=max(self.begin+.1,c['end']+2)
        target=self.cache('.wav');process=QProcess(self);self.process=process;self.play_button.setEnabled(False)
        self.caption.setText(tr('Preparando prévia local…'))
        def finish(code,*unused):
            if self.process is process:self.process=None
            if generation!=self.generation:target.unlink(missing_ok=True);process.deleteLater();return
            self.play_button.setEnabled(True)
            if code or not target.is_file():self.fail(tr('Não foi possível preparar a prévia.'));target.unlink(missing_ok=True)
            else:
                try:
                    with wave.open(str(target),'rb') as stream:self.duration=stream.getnframes()/stream.getframerate()
                    if self.clip:self.clip.unlink(missing_ok=True)
                    self.clip=target;self.loaded_key=c['key'];self.timeline.setRange(0,round(self.duration*1000));self.timeline.setValue(0);self.timeline.setEnabled(True)
                    self.caption.setText(tr('Prévia pronta. Os horários referem-se ao arquivo original.'));self.prepared.emit(str(target))
                    if play:self.device.open(target);self.play_loaded()
                except (OSError,wave.Error) as exc:self.fail(exc)
            process.deleteLater()
        process.finished.connect(finish)
        process.errorOccurred.connect(lambda error:self.fail(process.errorString()) if error==QProcess.ProcessError.FailedToStart else None)
        process.start(media_tools()[0],['-nostdin','-v','error','-n','-ss',str(max(0,self.begin-c['offset'])),'-i',str(c['audio']),'-t',str(end-self.begin),'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(target)])

    def play_loaded(self):
        try:
            if not self.device.opened:self.device.open(self.clip)
            position=self.timeline.value()
            if position>=self.timeline.maximum():position=0
            self.device.play(position);self.playing=True;self.timer.start();self.stop_button.setEnabled(True);self.play_button.setText(tr('Pausar'))
        except OSError as exc:self.fail(exc)
    def seek(self):
        if not self.clip:return
        seconds=self.begin+self.timeline.value()/1000;self.positionChanged.emit(seconds);self.update_frame_at(seconds,True)
        if self.playing:self.play_loaded()
    def tick(self):
        try:
            position=self.device.position();self.timeline.setValue(position)
            from .transcription_project import timestamp
            seconds=self.begin+position/1000;self.clock.setText(timestamp(seconds,True));self.positionChanged.emit(seconds);self.update_frame_at(seconds)
            if self.device.mode()!='playing':self.playing=False;self.timer.stop();self.play_button.setText(tr('Reproduzir'))
        except OSError as exc:self.fail(exc)
    def update_frame_at(self,seconds,force=False):
        if self.context and self.context['video'].is_file() and self.context['video'].suffix.lower() in ('.mp4','.mkv','.mov','.webm','.avi','.m4v'):
            if force or abs(seconds-self.frame_time)>=2:self.frame_time=seconds;self.frame_delay.start()
    def fail(self,error):
        self.stop();self.play_button.setEnabled(bool(self.context and self.context['audio'].is_file()))
        self.caption.setText(tr('Não foi possível reproduzir o trecho.')+' '+str(error))
    def stop(self):
        self.timer.stop();self.device.close();self.playing=False;self.play_button.setText(tr('Ouvir trecho'))
        self.stop_button.setEnabled(False)
        if self.process:self.process.kill();self.process=None;self.generation+=1
    def close_player(self):
        self.stop();self.generation+=1;self.frame_delay.stop()
        if self.frame_process:self.frame_process.kill();self.frame_process=None
        for path in (self.clip,self.frame):
            if path:path.unlink(missing_ok=True)
        self.clip=None;self.frame=None;self.loaded_key=None;self.context=None
