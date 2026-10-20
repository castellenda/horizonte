"""Local, asynchronous frame/audio preview. Existing FFmpeg + Windows MCI only."""
import array,ctypes,os,uuid,wave
from pathlib import Path
from PySide6.QtCore import QProcess,QTimer,Qt,Signal,QPointF
from PySide6.QtGui import QPixmap,QPainter,QColor,QPen
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QSlider,QCheckBox,QSizePolicy
from .selectors import ComboBox
from .interface import label,button,compact
from .paths import data_dir,media_tools
from .i18n import tr


def browser_url(source,start):
    from urllib.parse import urlsplit,urlunsplit,unquote_plus
    value=source.get('url') or ''
    try:url=urlsplit(value)
    except ValueError:return None
    if url.scheme!='https' or url.username or url.password:return None
    host=(url.hostname or '').lower();seconds=max(0,int(start))
    if host in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be'):
        query='&'.join(p for p in url.query.split('&') if p and unquote_plus(p.split('=',1)[0])!='t')
        return urlunsplit(url._replace(query=query+('&' if query else '')+f't={seconds}s'))
    if host in ('vimeo.com','www.vimeo.com','player.vimeo.com'):
        fragment='&'.join(p for p in url.fragment.split('&') if p and not p.startswith('t='))
        return urlunsplit(url._replace(fragment=f't={seconds}s'+('&'+fragment if fragment else '')))
    return None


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
    def play(self,position=0,end=None):self.command(f'play {self.alias} from {max(0,int(position))}'+(f' to {int(end)}' if end is not None else ''))
    def pause(self):self.command(f'pause {self.alias}')
    def position(self):return int(self.command(f'status {self.alias} position'))
    def mode(self):return self.command(f'status {self.alias} mode')
    def close(self):
        if self.opened:
            try:self.command(f'close {self.alias}')
            except OSError:pass
        self.opened=False


def source_media(source):
    """Only the loaded project's references, never the current input URL/file."""
    original=Path(source.get('file') or '')
    identity=source.get('original_identity')
    if original.is_file() and identity:
        stat=original.stat()
        if stat.st_size!=identity.get('bytes') or stat.st_mtime_ns!=identity.get('mtime_ns'):original=Path()
    sample=Path(source.get('sample_audio') or '')
    if sample.is_file():return sample,float(source.get('sample_audio_offset') or 0),original
    return original,0,original


class Waveform(QWidget):
    seekRequested=Signal(float)
    def __init__(self,parent=None):
        super().__init__(parent);self.peaks=[];self.position=0;self.region=(0,1);self.setMinimumHeight(44);self.setMaximumHeight(58)
    def load(self,path,duration,region):
        peaks=[]
        with wave.open(str(path),'rb') as stream:
            count=stream.getnframes();step=max(1,(count+599)//600)
            # Bounded real amplitude samples, including for long continuous
            # playback: never scan hours of PCM on the GUI thread.
            for start in range(0,count,step):
                stream.setpos(start);samples=array.array('h',stream.readframes(min(step,2048)))
                peaks.append(max(map(abs,samples),default=0)/32768)
        self.peaks=peaks;self.position=0;self.region=region;self.update()
    def paintEvent(self,event):
        painter=QPainter(self);painter.fillRect(self.rect(),QColor('#0B1721'))
        if not self.peaks:return
        w,h=self.width(),self.height();a,b=self.region
        painter.fillRect(int(a*w),0,max(1,int((b-a)*w)),h,QColor('#213A46'))
        for i,peak in enumerate(self.peaks):
            x=(i+.5)*w/len(self.peaks);painter.setPen(QColor('#55E2AB' if x<=self.position*w else '#869AA9'))
            painter.drawLine(QPointF(x,h*(1-peak)/2),QPointF(x,h*(1+peak)/2))
        painter.setPen(QPen(QColor('#E6B65E'),2));painter.drawLine(QPointF(self.position*w,0),QPointF(self.position*w,h))
    def mousePressEvent(self,event):
        if self.peaks:self.seekRequested.emit(max(0,min(1,event.position().x()/max(1,self.width()))))


class ReviewPlayer(QWidget):
    positionChanged=Signal(float)
    prepared=Signal(str)
    def __init__(self,parent=None):
        super().__init__(parent);self.setMinimumWidth(0);self.device=WaveDevice();self.context=None
        self.process=None;self.frame_process=None;self.clip=None;self.frame=None;self.loaded_key=None;self.playing=False
        self.begin=0;self.duration=0;self.generation=0;self.prepare_only=False;self.selection_playable=True
        box=QVBoxLayout(self);box.setContentsMargins(0,0,0,0);box.setSpacing(8)
        box.addWidget(label(tr('Revisão do trecho'),'title'))
        self.image=QLabel(tr('Selecione uma fala para revisar.'));self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setMinimumHeight(145);self.image.setMaximumHeight(180);self.image.setMinimumWidth(0)
        self.image.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.image.setStyleSheet('background:#0B1721;border:1px solid #304B5B;border-radius:8px;color:#A8BDD0;')
        self.image.setFixedHeight(100);box.addWidget(self.image);self.image.hide()
        self.caption=label(tr('Áudio local e prévia sincronizada.'),'muted');self.caption.setWordWrap(True);box.addWidget(self.caption)
        self.timeline=QSlider(Qt.Orientation.Horizontal);self.timeline.setEnabled(False);box.addWidget(self.timeline)
        self.timeline.setStyleSheet('QSlider::groove:horizontal{height:5px;background:#283C49;border-radius:2px;}QSlider::handle:horizontal{width:12px;margin:-5px 0;background:#55E2AB;border-radius:6px;}QSlider::sub-page:horizontal{background:#55E2AB;}QSlider::handle:horizontal:disabled{background:#667382;}')
        self.clock=label('00:00:00.000','muted');box.addWidget(self.clock)
        self.waveform=Waveform();self.waveform.setMinimumHeight(72);self.waveform.setMaximumHeight(88)
        box.addWidget(self.waveform);self.waveform.seekRequested.connect(self.wave_seek)
        actions=QHBoxLayout();self.play_button=compact(button(tr('Ouvir trecho'),'play',self.toggle),34)
        self.stop_button=compact(button(tr('Parar'),'close',self.stop),34);actions.addWidget(self.play_button);actions.addWidget(self.stop_button);box.addLayout(actions)
        self.context_options=ComboBox();self.context_options.addItem(tr('Sem contexto'),0);self.context_options.addItem(tr('Contexto de 2 segundos'),2)
        self.context_options.setFixedHeight(30);self.context_options.setMinimumWidth(0)
        self.context_options.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        self.context_options.setStyleSheet('QComboBox{padding:4px 24px 4px 8px;font-size:12px;}')
        self.continuous=QCheckBox(tr('Continuar após o intervalo'));box.addWidget(self.continuous)
        self.continuous.setStyleSheet('font-size:12px;')
        self.browser_button=compact(button(tr('Abrir na origem'),'link',self.open_browser),28);box.addWidget(self.browser_button);self.browser_button.hide()
        self.browser_button.setToolTip(tr('O navegador controla a reprodução; não há parada automática no fim da seleção.'))
        self.context_note=label('','muted');self.context_note.setWordWrap(True);box.addWidget(self.context_note)
        options=QHBoxLayout();options.setSpacing(6);options.addWidget(self.context_options,1)
        self.frame_button=compact(button(tr('Quadro do vídeo'),'video',self.toggle_frame),28)
        self.frame_button.setCheckable(True);options.addWidget(self.frame_button);box.insertLayout(5,options)
        self.frame_button.hide();self.context_note.hide()
        box.removeWidget(self.waveform);box.insertWidget(2,self.waveform)
        box.removeItem(actions);box.insertLayout(6,actions)
        self.caption.hide()
        self.caption.setStyleSheet('font-size:11px;');self.clock.setStyleSheet('font-size:12px;');self.context_note.setStyleSheet('font-size:11px;')
        self.continuous.setToolTip(tr('A reprodução contínua vai até o fim da mídia disponível.'))
        box.setSpacing(5)
        self.context_options.currentIndexChanged.connect(self.refresh_interval);self.continuous.toggled.connect(self.refresh_interval)
        self.timer=QTimer(self);self.timer.setInterval(80);self.timer.timeout.connect(self.tick)
        self.frame_delay=QTimer(self);self.frame_delay.setSingleShot(True);self.frame_delay.setInterval(220);self.frame_delay.timeout.connect(self.prepare_selection)
        self.timeline.sliderReleased.connect(self.seek);self.play_button.setEnabled(False);self.stop_button.setEnabled(False)

    def set_context(self,source,start,end):
        self.project_source=dict(source)
        audio,offset,video=source_media(source)
        key=(str(audio),offset,float(start),float(end),str(video),self.context_options.currentData(),self.continuous.isChecked())
        if self.context and self.context['key']==key:return
        self.stop();self.generation+=1;self.context=dict(key=key,audio=audio,offset=offset,start=float(start),end=float(end),video=video)
        self.source_stamp=(audio.stat().st_size,audio.stat().st_mtime_ns) if audio.is_file() else None
        self.frame_time=float(start)
        if self.frame:self.frame.unlink(missing_ok=True)
        self.frame=None;self.image.clear();self.image.setText(tr('Quadro do vídeo'))
        self.has_video=video.is_file() and video.suffix.lower() in ('.mp4','.mkv','.mov','.webm','.avi','.m4v')
        self.frame_button.setVisible(self.has_video);self.image.setVisible(self.has_video and self.frame_button.isChecked())
        self.play_button.setEnabled(audio.is_file());self.stop_button.setEnabled(False);self.timeline.setEnabled(False)
        self.loaded_key=None;self.waveform.peaks=[];self.waveform.update()
        from .transcription_project import timestamp
        self.clock.setText(timestamp(start,True)+' → '+timestamp(end,True))
        self.caption.setText(tr('Forma de onda do intervalo selecionado.') if audio.is_file() else tr('Áudio de origem indisponível para ouvir.'))
        self.caption.setVisible(not audio.is_file())
        self.context_note.hide();self.waveform.setToolTip(tr('Clique na forma de onda para navegar no intervalo.'))
        self.browser_button.setVisible(browser_url(source,start) is not None)
        self.frame_delay.start()

    def prepare_selection(self):
        if not self.context:return
        # Continuous mode may cover hours; prepare it only on explicit Play.
        if not self.playing and self.process is None and self.loaded_key!=self.context['key'] and not self.continuous.isChecked():self.prepare(False)
        if self.has_video and self.frame_button.isChecked():self.make_frame()

    def toggle_frame(self):
        self.image.setVisible(self.has_video and self.frame_button.isChecked())
        if self.frame_button.isChecked():self.make_frame()

    def open_browser(self):
        if not self.context:return
        value=browser_url(self.project_source,self.context['start'])
        if value:
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl(value))

    def refresh_interval(self,*args):
        if self.context:self.set_context(self.project_source,self.context['start'],self.context['end'])

    def cache(self,suffix):
        folder=data_dir()/'review-player';folder.mkdir(parents=True,exist_ok=True)
        return folder/(uuid.uuid4().hex+suffix)

    def make_frame(self,audio_only=False):
        if not self.context:return
        if self.frame_process:self.frame_process.kill()
        c=self.context;video=c['video'];is_video=not audio_only and video.is_file() and video.suffix.lower() in ('.mp4','.mkv','.mov','.webm','.avi','.m4v')
        source=video if is_video else c['audio']
        if not source.is_file() or not is_video:return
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
                    self.image.setText(tr('Prévia de imagem indisponível. O áudio continua disponível.'))
            process.deleteLater()
        process.finished.connect(finish);process.start(media_tools()[0],args+['-threads','1',str(target)])

    def repaint_frame(self):
        if self.frame and self.frame.is_file():
            pixmap=QPixmap(str(self.frame));self.image.setPixmap(pixmap.scaled(max(100,self.image.width()-4),self.image.height()-4,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,event):super().resizeEvent(event);self.repaint_frame()

    def toggle(self):
        if not self.selection_playable:return
        if self.playing:
            try:self.device.pause();self.timeline.setValue(self.device.position());self.playing=False;self.timer.stop();self.play_button.setText(tr('Reproduzir'))
            except OSError as exc:self.fail(exc)
            return
        if self.context and self.loaded_key==self.context['key'] and self.clip and self.clip.is_file():self.play_loaded();return
        self.prepare()

    def prepare(self,play=True):
        if play and not self.selection_playable:return
        if not self.context or not self.context['audio'].is_file():
            self.caption.setText(tr('Áudio de origem indisponível para ouvir.'));self.play_button.setEnabled(False);return
        audio=self.context['audio'];stat=audio.stat()
        if source_media(self.project_source)[0]!=audio or self.source_stamp!=(stat.st_size,stat.st_mtime_ns):
            self.stop();self.loaded_key=None;self.caption.setText(tr('A mídia de origem foi alterada. Reabra o resultado com a mídia correta.'));self.play_button.setEnabled(False);return
        self.stop();self.generation+=1;generation=self.generation;c=self.context
        extra=self.context_options.currentData() or 0
        self.begin=max(c['offset'],c['start']-extra);end=max(self.begin+.001,c['end']+extra)
        self.loaded_key=None
        target=self.cache('.wav');process=QProcess(self);self.process=process;self.play_button.setEnabled(False)
        self.caption.setText(tr('Preparando prévia local…'))
        self.caption.show()
        def finish(code,*unused):
            if self.process is process:self.process=None
            if generation!=self.generation:target.unlink(missing_ok=True);process.deleteLater();return
            self.play_button.setEnabled(self.selection_playable)
            if code or not target.is_file():self.fail(tr('Não foi possível preparar a prévia.'));target.unlink(missing_ok=True)
            else:
                try:
                    with wave.open(str(target),'rb') as stream:self.duration=stream.getnframes()/stream.getframerate()
                    if self.clip:self.clip.unlink(missing_ok=True)
                    actual_end=self.begin+self.duration
                    if c['start']<c['offset']-.001 or actual_end<c['end']-.025:
                        raise OSError(tr('A mídia disponível não cobre o intervalo selecionado.'))
                    self.clip=target;self.loaded_key=c['key'];self.timeline.setRange(0,round(self.duration*1000));self.timeline.setValue(0);self.timeline.setEnabled(True)
                    self.waveform.load(target,self.duration,((c['start']-self.begin)/self.duration,min(1,(c['end']-self.begin)/self.duration)))
                    from .transcription_project import timestamp
                    self.context_note.setText(tr('Reprodução')+': '+timestamp(self.begin,True)+' → '+timestamp(actual_end,True))
                    self.context_note.setVisible(bool(extra or self.continuous.isChecked()))
                    self.caption.setText(tr('Forma de onda real · horários do arquivo original.'));self.caption.hide();self.prepared.emit(str(target))
                    if play:self.device.open(target);self.play_loaded()
                except (OSError,wave.Error) as exc:self.fail(exc)
            process.deleteLater()
        process.finished.connect(finish)
        process.errorOccurred.connect(lambda error:self.fail(process.errorString()) if error==QProcess.ProcessError.FailedToStart else None)
        args=['-nostdin','-v','error','-n','-ss',f'{max(0,self.begin-c["offset"]):.6f}','-i',str(c['audio'])]
        if not self.continuous.isChecked():args+=['-t',f'{end-self.begin:.6f}']
        process.start(media_tools()[0],args+['-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(target)])

    def play_loaded(self):
        if not self.selection_playable or not self.context or self.loaded_key!=self.context['key'] or not self.clip or not self.clip.is_file():return
        try:
            if not self.device.opened:self.device.open(self.clip)
            position=self.timeline.value()
            if position>=self.timeline.maximum():position=0
            self.device.play(position,self.timeline.maximum());self.playing=True;self.timer.start();self.stop_button.setEnabled(True);self.play_button.setText(tr('Pausar'))
        except OSError as exc:self.fail(exc)
    def seek(self):
        if not self.clip or not self.context or self.loaded_key!=self.context['key']:return
        seconds=self.begin+self.timeline.value()/1000;self.positionChanged.emit(seconds);self.update_frame_at(seconds,True)
        from .transcription_project import timestamp
        self.clock.setText(timestamp(seconds,True));self.waveform.position=self.timeline.value()/max(1,self.timeline.maximum());self.waveform.update()
        if self.device.opened and not self.playing:self.device.close()
        if self.playing:self.play_loaded()
    def wave_seek(self,ratio):
        self.timeline.setValue(round(ratio*self.timeline.maximum()));self.seek()
    def tick(self):
        try:
            position=self.device.position();self.timeline.setValue(position)
            from .transcription_project import timestamp
            seconds=self.begin+position/1000;self.clock.setText(timestamp(seconds,True)+' / '+timestamp(self.begin+self.duration,True));self.positionChanged.emit(seconds);self.update_frame_at(seconds)
            self.waveform.position=position/max(1,self.timeline.maximum());self.waveform.update()
            if self.device.mode()!='playing':self.playing=False;self.timer.stop();self.play_button.setText(tr('Reproduzir'))
        except OSError as exc:self.fail(exc)
    def update_frame_at(self,seconds,force=False):
        if self.context and self.context['video'].is_file() and self.context['video'].suffix.lower() in ('.mp4','.mkv','.mov','.webm','.avi','.m4v'):
            if force or abs(seconds-self.frame_time)>=2:
                self.frame_time=seconds
                if self.frame_button.isChecked():self.make_frame()
    def fail(self,error):
        self.stop();self.play_button.setEnabled(bool(self.selection_playable and self.context and self.context['audio'].is_file()))
        self.caption.setText(tr('Não foi possível reproduzir o trecho.')+' '+str(error))
        self.caption.show()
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
        self.browser_button.hide()
        self.image.clear();self.image.hide();self.frame_button.hide();self.waveform.peaks=[];self.waveform.update();self.context_note.hide()
        self.selection_playable=True

    def allow_playback(self,allowed):
        self.selection_playable=bool(allowed)
        if not allowed and self.playing:self.stop()
        self.play_button.setEnabled(bool(allowed and self.context and self.context['audio'].is_file() and self.process is None))
