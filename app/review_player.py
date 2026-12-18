"""Local, asynchronous audio review. Existing FFmpeg + asynchronous Windows PCM audio."""
from .theme import C, qss
import array,os,uuid,wave
from pathlib import Path
from PySide6.QtCore import QProcess,QTimer,Qt,Signal,QPointF,QRectF,QSignalBlocker,QEvent
from PySide6.QtGui import QPainter,QColor,QPen
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QSlider,QCheckBox,QSizePolicy,QFrame,QPushButton,QButtonGroup,QMenu,QToolButton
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


from .review_audio import WaveDevice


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
    scrubStarted=Signal();scrubMoved=Signal(float);scrubFinished=Signal(float)
    # r6 revisão: the drawing uses the same horizontal span as the timeline handle's centre
    # (the slider handle is 12 px wide), so mouse, waveform, cursor and slider line up.
    INSET=6
    CENTRED=True   # c034 (canvas "Formas de onda", approved 29/11): the playhead stays in the middle, the wave scrolls under it
    STEP=4.0       # px per peak when centred (c035: worked out from the clip's length - see step())
    SLOW=10.0      # c035: px per second for long clips (c034 ran at ~80 px/s on a 30 s clip: "corre muito rápido")
    BAR=4.0        # c035: one bar every 4 px (3 px wide), whatever the zoom
    def __init__(self,parent=None):
        super().__init__(parent);self.peaks=[];self.position=0;self.region=(0,1);self.setMinimumHeight(44);self.setMaximumHeight(58)
        self.dragging=False;self.setCursor(Qt.CursorShape.SizeHorCursor if self.CENTRED else Qt.CursorShape.PointingHandCursor)
        # c034: the player reports its position every 80 ms; the wave glides between reports (60 frames a second)
        self.shown=0.;self.anchor=(0.,0.);self.rate=0.;self.running=False;self.seconds=0.
        self.is_playing=lambda:self.running   # c035: the player tells the truth (pausing stops the wave where it is)
        self.glide=QTimer(self);self.glide.setInterval(16);self.glide.timeout.connect(self.glide_step)
    def follow(self,ratio,playing,rate):
        import time
        self.position=ratio;self.anchor=(ratio,time.monotonic());self.rate=rate if playing else 0.;self.running=playing
        if not self.CENTRED:self.update();return
        if not playing and not self.dragging:self.shown=ratio
        if playing and not self.glide.isActive():self.glide.start()
        if not playing:self.glide.stop()
        self.update()
    def step(self):
        """c035: px per peak. A short clip nearly fits the card (calm); a long one moves at SLOW px per second."""
        count=max(1,len(self.peaks));seconds=self.seconds or count/20.
        per_second=max(self.SLOW,min(40.,self.width()*.85/max(.5,seconds)))
        return per_second*seconds/count
    def glide_step(self):
        import time
        if not self.running or not self.is_playing() or not self.isVisible():
            self.glide.stop();self.running=False;self.shown=self.position;self.update();return
        ratio,at=self.anchor;goal=min(1.,ratio+(time.monotonic()-at)*self.rate)
        gap=goal-self.shown;self.shown=goal if abs(gap)*max(1,len(self.peaks))*self.step()>40 else self.shown+gap*.35
        self.update()
    def ratio_per_px(self):
        return 1./max(1.,len(self.peaks)*(self.step() if self.CENTRED else self.STEP))
    def span(self):
        return self.INSET,max(1.0,self.width()-2*self.INSET)
    def x_of(self,ratio):
        left,width=self.span();return left+ratio*width
    def ratio_at(self,x):
        left,width=self.span();return max(0.0,min(1.0,(x-left)/width))
    def load(self,path,duration,region):
        peaks=[]
        with wave.open(str(path),'rb') as stream:
            count=stream.getnframes();step=max(1,(count+599)//600)
            # Bounded real amplitude samples, including for long continuous
            # playback: never scan hours of PCM on the GUI thread.
            for start in range(0,count,step):
                stream.setpos(start);samples=array.array('h',stream.readframes(min(step,2048)))
                peaks.append(max(map(abs,samples),default=0)/32768)
        self.peaks=peaks;self.position=0;self.shown=0.;self.region=region;self.update()
    def paint_centred(self,painter):
        from .theme import T
        w=self.width();h=self.height();cx=w/2;count=len(self.peaks);a,b=self.region
        if self.dragging or not self.running:self.shown=self.position if not self.dragging else self.shown
        step=self.step();total=count*step;at=self.shown*total   # px from the start of the clip to the playhead
        accent=QColor(T('accent'));rest=QColor(T('text_ter'));faint=QColor(T('border_strong'))
        painter.setPen(Qt.PenStyle.NoPen);fade=max(1.,w*.14);bar=self.BAR
        first=max(0,int((at-cx)/bar)-1);last=min(int(total/bar)+1,int((at+cx)/bar)+2)
        for n in range(first,last):
            x0=n*bar;x=cx+(x0-at)+bar/2;edge=max(0.,min(1.,min(x,w-x)/fade))
            if edge<=0:continue
            i0=int(x0/step);i1=max(i0+1,int((x0+bar)/step))
            if i0>=count:break
            level=max(self.peaks[i0:min(count,i1)] or [0.])
            ratio=(x0+bar/2)/max(1.,total);inside=a<=ratio<=b;played=x<=cx
            c=QColor(accent if played else rest if inside else faint)
            if played and not inside:c.setAlpha(110)
            c.setAlphaF(c.alphaF()*edge);painter.setBrush(c)
            height=max(2.,level*(h-6));painter.drawRoundedRect(QRectF(x-1.5,(h-height)/2,3.,height),1,1)
        ink=QColor(T('text'));painter.setPen(QPen(ink,2));painter.drawLine(QPointF(cx,1),QPointF(cx,h-1))
        from PySide6.QtGui import QPolygonF
        painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(ink)
        painter.drawPolygon(QPolygonF([QPointF(cx-5,0),QPointF(cx+5,0),QPointF(cx,6)]))
    def paintEvent(self,event):
        # v1.0.4 (redesign A): the waveform is the timeline - rounded bars, played part in the
        # accent color, the +2 s context dimmed, a light playhead. No background box.
        from .theme import T
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        h=self.height();left,span=self.span()
        if not self.peaks:
            painter.setPen(QPen(QColor(T('border')),2));painter.drawLine(QPointF(left,h/2),QPointF(left+span,h/2));return
        if self.CENTRED:self.paint_centred(painter);return
        a,b=self.region;cursor=self.x_of(self.position)
        count=len(self.peaks);bars=max(1,min(count,int(span/3)))
        width=max(1.0,span/bars-1.2)
        accent=QColor(T('accent'));rest=QColor(T('text_ter'));faint=QColor(T('border_strong'));soft=QColor(accent);soft.setAlpha(110)
        painter.setPen(Qt.PenStyle.NoPen)
        for n in range(bars):
            chunk=self.peaks[n*count//bars:max(n*count//bars+1,(n+1)*count//bars)]
            peak=max(chunk);x=left+(n+.5)*span/bars;ratio=(n+.5)/bars
            inside=a<=ratio<=b;played=x<=cursor
            painter.setBrush(soft if played and not inside else accent if played else rest if inside else faint)
            bar=max(2.0,peak*(h-4));painter.drawRoundedRect(QRectF(x-width/2,(h-bar)/2,width,bar),1,1)
        painter.setPen(QPen(QColor(T('text')),2));painter.drawLine(QPointF(cursor,1),QPointF(cursor,h-1))
    # Click = jump; press-and-drag = scrub through the audio (released = seek there).
    def centred_at(self,x):
        """c034: centred, dragging pulls the wave (left = forward); a click without moving jumps to that bar."""
        moved=x-self.press_x
        if abs(moved)<3:goal=self.press_ratio+(x-self.width()/2)*self.ratio_per_px()
        else:goal=self.press_ratio-moved*self.ratio_per_px()
        return max(0.,min(1.,goal))
    def mousePressEvent(self,event):
        if not self.peaks or event.button()!=Qt.MouseButton.LeftButton:return
        self.dragging=True;self.press_x=event.position().x();self.press_ratio=self.shown if self.CENTRED else self.position
        self.scrubStarted.emit()
        if not self.CENTRED:self.scrubMoved.emit(self.ratio_at(self.press_x))
    def mouseMoveEvent(self,event):
        if not self.dragging:return
        if self.CENTRED:
            ratio=self.centred_at(event.position().x())
            if abs(event.position().x()-self.press_x)>=3:self.shown=ratio;self.update();self.scrubMoved.emit(ratio)
            return
        self.scrubMoved.emit(self.ratio_at(event.position().x()))
    def mouseReleaseEvent(self,event):
        if not self.dragging:return
        ratio=self.centred_at(event.position().x()) if self.CENTRED else self.ratio_at(event.position().x())
        self.dragging=False;self.shown=ratio
        self.scrubFinished.emit(ratio);self.seekRequested.emit(ratio)


class ContextSwitch(QFrame):
    currentIndexChanged=Signal(int)
    def __init__(self):
        super().__init__();self._index=0;self.buttons=[];self.group=QButtonGroup(self)
        row=QHBoxLayout(self);row.setContentsMargins(0,0,0,0);row.setSpacing(6)
        for index,text in enumerate(('Sem contexto','Contexto +2s')):
            control=QPushButton(tr(text));control.setCheckable(True);control.setMinimumWidth(0)
            control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);control.setFixedHeight(28)  # r6: same height as play/speed
            control.setStyleSheet(qss('QPushButton{padding:4px 6px;font-size:12px;font-weight:500;border:1px solid #304B5B;border-radius:4px;} QPushButton:checked{background:#1B493F;color:#55E2AB;border-color:#55E2AB;}'))
            self.group.addButton(control,index);self.buttons.append(control);row.addWidget(control,1)
        self.buttons[0].setChecked(True);self.group.idClicked.connect(self.setCurrentIndex)
    def currentData(self):return (0,2)[self._index]
    def currentIndex(self):return self._index
    def setCurrentIndex(self,index):
        if index not in (0,1):return
        self.buttons[index].setChecked(True)
        if self._index!=index:self._index=index;self.currentIndexChanged.emit(index)


class ReviewPlayer(QWidget):
    positionChanged=Signal(float)
    prepared=Signal(str)
    def __init__(self,parent=None):
        super().__init__(parent);self.setMinimumWidth(0);self.device=WaveDevice();self.context=None
        self.process=None;self.clip=None;self.loaded_key=None;self.playing=False
        from .review_tempo import TempoCache
        self.tempo=TempoCache(self);self.rate=1.;self.device_scale=1.;self.play_clip=None;self.rate_ready=None;self.rate_resume=False
        self.begin=0;self.duration=0;self.start_position=0;self.generation=0;self.prepare_only=False;self.selection_playable=True;self.scrub_resume=False
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Maximum)
        box=QVBoxLayout(self);box.setContentsMargins(0,0,0,0);box.setSpacing(5);box.setAlignment(Qt.AlignmentFlag.AlignTop)
        # r6 (item 5): compact header - title, clock and a fold button share one row.
        header=QHBoxLayout();header.setSpacing(8)
        self.title_label=label(tr('Revisão do trecho'),'sectionLabel');header.addWidget(self.title_label)
        header.addStretch(1)
        self.clock=label('00:00:00.000','muted');header.addWidget(self.clock)
        self.fold_button=QToolButton();self.fold_button.setCheckable(True);self.fold_button.setChecked(True)
        self.fold_button.setArrowType(Qt.ArrowType.DownArrow);self.fold_button.setAutoRaise(True)
        self.fold_button.setToolTip(tr('Mostrar ou ocultar a forma de onda e as opções'));self.fold_button.setAccessibleName(tr('Mostrar ou ocultar a forma de onda e as opções'))
        self.fold_button.toggled.connect(self.set_details_visible);header.addWidget(self.fold_button)
        box.addLayout(header)
        self.caption=label(tr('Áudio local e prévia sincronizada.'),'muted');self.caption.setWordWrap(True);box.addWidget(self.caption)
        from .review_timeline import SeekSlider
        self.timeline=SeekSlider();self.timeline.setEnabled(False);box.addWidget(self.timeline)
        self.timeline.setStyleSheet(qss('QSlider::groove:horizontal{height:5px;background:#283C49;border-radius:2px;}QSlider::handle:horizontal{width:12px;margin:-5px 0;background:#55E2AB;border-radius:6px;}QSlider::sub-page:horizontal{background:#55E2AB;}QSlider::handle:horizontal:disabled{background:#667382;}'))
        self.waveform=Waveform();self.waveform.setMinimumHeight(48);self.waveform.setMaximumHeight(56)  # r6: was 72-88 px
        box.insertWidget(box.indexOf(self.caption)+1,self.waveform);self.waveform.seekRequested.connect(self.wave_seek)
        self.waveform.scrubStarted.connect(self.wave_scrub_start);self.waveform.scrubMoved.connect(self.wave_scrub_move)
        actions=QHBoxLayout();self.play_button=compact(button(tr('Ouvir trecho'),'play',self.toggle),34)
        self.speed_button=compact(QPushButton('1×'),34);self.speed_button.setProperty('i18n_verbatim',True);self.speed_button.setFixedWidth(76)
        self.speed_menu=QMenu(self.speed_button);self.speed_button.setMenu(self.speed_menu)
        self.speed_menu.setStyleSheet(qss('QMenu{background:#192635;color:#E8F1FA;border:1px solid #304B5B;padding:4px;}QMenu::item{padding:5px 18px;}QMenu::item:selected,QMenu::item:checked{background:#1B493F;color:#55E2AB;}'))
        self.speed_menu.aboutToShow.connect(self.populate_speeds)
        for control in (self.play_button,self.speed_button):
            control.setMinimumWidth(0);control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            control.setStyleSheet(qss('padding:4px 6px;font-size:12px;font-weight:500;'))
        self.speed_button.setFixedWidth(76);self.speed_button.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed)
        actions.addWidget(self.play_button,1);actions.addWidget(self.speed_button)
        box.addLayout(actions)
        self.context_options=ContextSwitch();box.addWidget(self.context_options)
        self.continuous=QCheckBox(tr('Continuar após o intervalo'));box.addWidget(self.continuous)
        self.details=(self.waveform,self.timeline,self.context_options,self.continuous)
        self.continuous.setStyleSheet(qss('font-size:12px;'))
        self.browser_button=compact(button(tr('Abrir na origem'),'link',self.open_browser),28);box.addWidget(self.browser_button);self.browser_button.hide()
        self.browser_button.setToolTip(tr('O navegador controla a reprodução; não há parada automática no fim da seleção.'))
        self.context_note=label('','muted');self.context_note.setWordWrap(True);box.addWidget(self.context_note)
        self.context_note.hide()
        self.caption.hide()
        self.caption.setStyleSheet(qss('font-size:11px;'));self.clock.setStyleSheet(qss('font-size:12px;'));self.context_note.setStyleSheet(qss('font-size:11px;'))
        self.continuous.setToolTip(tr('A reprodução contínua vai até o fim da mídia disponível.'))
        box.setSpacing(5)
        self.arrange_strip(box,header,actions)
        self.context_options.currentIndexChanged.connect(self.refresh_interval);self.continuous.toggled.connect(self.refresh_interval)
        self.timer=QTimer(self);self.timer.setInterval(80);self.timer.timeout.connect(self.tick)
        self.preview_delay=QTimer(self);self.preview_delay.setSingleShot(True);self.preview_delay.setInterval(220);self.preview_delay.timeout.connect(self.prepare_selection)
        self.timeline.sliderPressed.connect(self.begin_scrub)
        self.timeline.previewRequested.connect(self.preview_scrub)
        self.timeline.sliderReleased.connect(self.finish_scrub)
        self.timeline.keyboardSeek.connect(self.seek)
        self.play_button.setEnabled(False);self.speed_button.setEnabled(False);self.play_control('Ouvir trecho')

    def arrange_strip(self,box,header,actions):
        """v1.0.4 (redesign, option A): one line - round play · waveform (the timeline) · clock ·
        speed · +2 s · continuar · abrir na origem · recolher. Same widgets, signals and behavior;
        the old two-button context switch and the slider stay as hidden, synchronized models."""
        from .visuals import icon
        for layout,widgets in ((header,(self.title_label,self.clock,self.fold_button)),(actions,(self.play_button,self.speed_button))):
            for widget in widgets:layout.removeWidget(widget)
            box.removeItem(layout);layout.setParent(None)
        for widget in (self.caption,self.waveform,self.timeline,self.context_options,self.continuous,self.browser_button,self.context_note):box.removeWidget(widget)
        row=QHBoxLayout();row.setSpacing(10)
        side=36  # play, speed and the (hidden) context buttons share one height, as before
        self.play_button.setFixedSize(side,side);self.speed_button.setFixedHeight(side)
        # macOS: push buttons have native layout margins, so the widget rect grew past its cell and the
        # round button was drawn over the waveform. Lay the strip out by the real widget rects.
        for control in (self.play_button,self.speed_button,self.browser_button,self.fold_button,self.continuous):
            control.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect,True)
        self.play_button.setStyleSheet(qss('padding:0px;font-size:12px;font-weight:500;'));self.play_button.setFixedSize(side,side)
        self.play_button.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed)  # was Ignored: the layout gave it 0 px and the waveform slid under it
        for control in self.context_options.buttons:control.setFixedHeight(side);self.play_button.round=True;self.play_button.setAttribute(Qt.WidgetAttribute.WA_Hover,True)
        self.play_button.installEventFilter(self)
        row.addWidget(self.play_button,0,Qt.AlignmentFlag.AlignVCenter)
        self.waveform.setFocusPolicy(Qt.FocusPolicy.StrongFocus);self.waveform.installEventFilter(self)
        self.waveform.setToolTip(tr('Arraste para os lados para avançar ou voltar') if Waveform.CENTRED else tr('Clique ou arraste para ir a um ponto'))
        row.addWidget(self.waveform,1)
        self.timeline.setParent(self);self.timeline.hide()  # the waveform is the timeline (keys are forwarded)
        self.clock.setWordWrap(False);self.clock.setObjectName('strip_clock')
        row.addWidget(self.clock,0,Qt.AlignmentFlag.AlignVCenter)
        line=QFrame();line.setObjectName('separator');line.setFixedSize(1,22);row.addWidget(line,0,Qt.AlignmentFlag.AlignVCenter)
        self.speed_button.setObjectName('flatStrip')
        row.addWidget(self.speed_button,0,Qt.AlignmentFlag.AlignVCenter)
        self.context_chip=QPushButton('+2 s');self.context_chip.setObjectName('stripChip');self.context_chip.setCheckable(True)
        self.context_chip.setCursor(Qt.CursorShape.PointingHandCursor);self.context_chip.setFixedHeight(28)
        self.context_chip.setToolTip(tr('Contexto +2s'));self.context_chip.setAccessibleName(tr('Contexto +2s'))
        self.context_chip.toggled.connect(lambda on:self.context_options.setCurrentIndex(1 if on else 0))
        self.context_options.currentIndexChanged.connect(lambda index:self.context_chip.setChecked(index==1))
        self.context_options.setParent(self);self.context_options.hide()
        row.addWidget(self.context_chip,0,Qt.AlignmentFlag.AlignVCenter)
        self.continuous.setText('');self.continuous.setObjectName('stripToggle');self.continuous.setIcon(icon('continue'))
        self.continuous.setAccessibleName(tr('Continuar após o intervalo'))
        self.continuous.setToolTip(tr('Continuar após o intervalo')+' — '+tr('A reprodução contínua vai até o fim da mídia disponível.'))
        self.continuous.setCursor(Qt.CursorShape.PointingHandCursor);self.continuous.setFixedSize(32,28)
        row.addWidget(self.continuous,0,Qt.AlignmentFlag.AlignVCenter)
        self.browser_button.setText('');self.browser_button.setObjectName('flatStrip');self.browser_button.setFixedSize(32,28)
        self.browser_button.setAccessibleName(tr('Abrir na origem'))
        self.browser_button.setToolTip(tr('Abrir na origem')+' — '+tr('O navegador controla a reprodução; não há parada automática no fim da seleção.'))
        row.addWidget(self.browser_button,0,Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(self.fold_button,0,Qt.AlignmentFlag.AlignVCenter)
        self.title_label.setParent(self);self.title_label.hide()
        box.addLayout(row);box.addWidget(self.caption);box.addWidget(self.context_note)
        self.details=(self.waveform,self.clock,self.context_chip,self.continuous)
        self.strip_rows=(row,);self.strip_wrapped=False

    def reflow_strip(self):
        """Narrow strip: the clock steps aside so the waveform keeps room (never under 0 px)."""
        if not hasattr(self,'strip_rows'):return
        narrow=self.width()<620
        if narrow!=getattr(self,'strip_narrow',False):
            self.strip_narrow=narrow
            self.clock.setVisible(not narrow and self.fold_button.isChecked())

    def eventFilter(self,watched,event):
        if watched is getattr(self,'waveform',None) and event.type()==QEvent.Type.KeyPress and self.timeline.isEnabled():
            from PySide6.QtWidgets import QApplication
            QApplication.sendEvent(self.timeline,event);return True
        if watched is getattr(self,'play_button',None) and event.type()==QEvent.Type.Paint and getattr(watched,'round',False):
            self.paint_round(watched);return True
        return super().eventFilter(watched,event)

    def paint_round(self,control):
        """Round play/pause: accent disc + glyph (the text stays for accessibility and tests)."""
        from .theme import T
        painter=QPainter(control);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side=min(control.width(),control.height(),36);rect=QRectF(1,(control.height()-side)/2+1,side-2,side-2)  # left-aligned: never over the waveform
        enabled=control.isEnabled();fill=QColor(T('accent') if enabled else T('raised'))
        if enabled and control.underMouse():fill=QColor(T('accent_hover'))
        painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(fill);painter.drawEllipse(rect)
        painter.setBrush(QColor(T('on_accent') if enabled else T('text_disabled')))
        c=rect.center();g=side*.17
        if control.property('playback_icon')=='pause':
            painter.drawRoundedRect(QRectF(c.x()-g*.95,c.y()-g,g*.7,g*2),1,1);painter.drawRoundedRect(QRectF(c.x()+g*.25,c.y()-g,g*.7,g*2),1,1)
        else:
            from PySide6.QtGui import QPolygonF
            painter.drawPolygon(QPolygonF([QPointF(c.x()-g*.7,c.y()-g*1.05),QPointF(c.x()-g*.7,c.y()+g*1.05),QPointF(c.x()+g*1.1,c.y())]))

    def set_context(self,source,start,end):
        self.project_source=dict(source)
        audio,offset,video=source_media(source)
        key=(str(audio),offset,float(start),float(end),str(video),self.context_options.currentData(),self.continuous.isChecked())
        if self.context and self.context['key']==key:return
        self.stop();self.generation+=1;self.context=dict(key=key,audio=audio,offset=offset,start=float(start),end=float(end),video=video)
        self.source_stamp=(audio.stat().st_size,audio.stat().st_mtime_ns) if audio.is_file() else None
        self.play_button.setEnabled(audio.is_file());self.speed_button.setEnabled(audio.is_file());self.timeline.setEnabled(False)
        self.loaded_key=None;self.waveform.peaks=[];self.waveform.update()
        from .transcription_review import short_time as timestamp_short
        self.clock.setText(timestamp_short(start)+' → '+timestamp_short(end))   # c036: 0:21 → 0:30
        self.caption.setText(tr('Forma de onda do intervalo selecionado.') if audio.is_file() else tr('Áudio de origem indisponível para ouvir.'))
        self.caption.setVisible(not audio.is_file())
        self.context_note.hide();self.waveform.setToolTip(tr('Arraste para os lados para avançar ou voltar') if Waveform.CENTRED else tr('Clique ou arraste na forma de onda para navegar.'));self.timeline.setToolTip(tr('Clique ou arraste para navegar no intervalo disponível.'))
        self.browser_button.setVisible(browser_url(source,start) is not None);self.reflow_strip()
        self.preview_delay.start()

    def prepare_selection(self):
        if not self.context:return
        # r6: continuous mode is prepared too (asynchronously, in FFmpeg) so the waveform of the
        # whole media appears as soon as the option is ticked; peaks are sampled with a bound.
        if not self.playing and self.process is None and self.loaded_key!=self.context['key']:self.prepare(False)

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

    def toggle(self):
        if not self.selection_playable:return
        if self.playing:
            try:
                self.device.pause();position=self.media_position();self.playing=False;self.timer.stop()   # c035: stopped first, so the wave stops too
                with QSignalBlocker(self.timeline):self.timeline.setValue(position)
                self.display_position(position);self.play_control('Continuar')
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
        self.stop();self.tempo.reset();self.rate_ready=None;self.play_clip=None;self.generation+=1;generation=self.generation;c=self.context
        extra=self.context_options.currentData() or 0
        whole=self.continuous.isChecked()
        # Continuous: the whole available media (from its first second), starting at the selection.
        self.begin=c['offset'] if whole else max(c['offset'],c['start']-extra);end=max(self.begin+.001,c['end']+extra)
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
                    self.start_position=round(max(0,c['start']-self.begin)*1000) if whole else 0
                    self.clip=target;self.loaded_key=c['key'];self.timeline.setRange(0,round(self.duration*1000))
                    with QSignalBlocker(self.timeline):self.timeline.setValue(self.start_position)
                    self.timeline.setEnabled(True)
                    self.waveform.load(target,self.duration,((c['start']-self.begin)/self.duration,min(1,(c['end']-self.begin)/self.duration)))
                    from .transcription_project import timestamp
                    from .transcription_review import short_time
                    self.context_note.setText(tr('Reprodução')+': '+short_time(self.begin)+' → '+short_time(actual_end))
                    self.context_note.setVisible(bool(extra or self.continuous.isChecked()))
                    self.display_position(self.start_position);self.caption.setText(tr('Forma de onda real · horários do arquivo original.'));self.caption.hide();self.prepared.emit(str(target))
                    if play:self.play_loaded()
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
            if self.rate_ready!=(self.clip,self.rate):self.prepare_rate(True);return
            if not self.device.opened:self.device.open(self.play_clip)
            position=self.timeline.value()
            if position>=self.timeline.maximum():position=getattr(self,'start_position',0)
            self.device.play(round(position/self.device_scale),round(self.timeline.maximum()/self.device_scale));self.playing=True;self.timer.start();self.play_control('Pausar')
        except OSError as exc:self.fail(exc)
    def rate_label(self,value):
        from .i18n import locale
        return ('1.5' if locale()=='en' else '1,5')+'×' if value==1.5 else str(int(value))+'×'

    def populate_speeds(self):
        self.speed_menu.clear()
        for value in (1.,1.5,2.):
            action=self.speed_menu.addAction(self.rate_label(value));action.setCheckable(True);action.setChecked(value==self.rate)
            action.triggered.connect(lambda checked=False,value=value:self.set_rate(value))
        self.speed_button.setToolTip(tr('Velocidade de reprodução'))

    def media_position(self):return round(self.device.position()*self.device_scale)

    def set_rate(self,value):
        if value not in (1.,1.5,2.) or value==self.rate:return
        resume=self.playing or self.rate_resume
        if self.device.opened:
            try:
                position=self.media_position();self.device.close()
                with QSignalBlocker(self.timeline):self.timeline.setValue(position)
                self.display_position(position)
            except OSError as exc:self.fail(exc);return
        self.timer.stop();self.playing=False;self.rate=value;self.rate_ready=None
        self.speed_button.setText(self.rate_label(value));self.play_control('Continuar' if self.timeline.value() else 'Ouvir trecho')
        if self.clip and self.context and self.loaded_key==self.context['key']:self.prepare_rate(resume)

    def prepare_rate(self,resume):
        self.rate_resume=resume;original=self.clip;value=self.rate;key=self.context['key']
        self.play_button.setEnabled(False);self.timeline.setEnabled(False)
        def ready(path,duration,error):
            if self.clip!=original or not self.context or self.context['key']!=key or self.rate!=value:return
            play=self.rate_resume;self.rate_resume=False
            self.timeline.setEnabled(True)
            if error:
                self.rate_ready=None;self.fail(error);return
            self.play_clip=path;self.device_scale=1. if value==1 else self.duration/duration
            self.rate_ready=(original,value);self.play_button.setEnabled(self.selection_playable)
            if play and self.selection_playable:self.play_loaded()
        self.tempo.request(original,value,self.cache,ready)

    def play_control(self,text):
        from .visuals import icon
        self.play_caption=text;self.fit_controls();self.play_button.setIcon(icon('pause' if self.playing else 'play',template='#E8F1FA'))
        self.play_button.setProperty('playback_icon','pause' if self.playing else 'play');self.play_button.update()

    def fit_controls(self):
        if not hasattr(self,'play_caption'):return
        self.speed_button.setText(self.rate_label(self.rate));self.speed_button.setToolTip(tr('Velocidade de reprodução'))
        text=tr(self.play_caption);self.play_button.setToolTip(text);self.play_button.setAccessibleName(text)
        width=max(40,self.play_button.width())
        if not getattr(self.play_button,'round',False) and not self.playing and self.play_button.fontMetrics().horizontalAdvance(text)+self.play_button.iconSize().width()+16>width:text=tr('Reproduzir')
        self.play_button.setText(text)

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.LanguageChange and hasattr(self,'play_caption'):self.fit_controls()

    def resizeEvent(self,event):
        super().resizeEvent(event);self.fit_controls();self.reflow_strip()

    def display_position(self,position):
        position=max(0,min(self.timeline.maximum(),round(position)))
        from .transcription_project import timestamp
        seconds=self.begin+position/1000
        from .transcription_review import short_time
        self.clock.setText(short_time(seconds)+' / '+short_time(self.begin+self.duration))   # c036
        total=max(1,self.timeline.maximum())
        self.waveform.seconds=total/1000.;self.waveform.is_playing=lambda:bool(self.playing)
        self.waveform.follow(position/total,bool(self.playing),self.rate*1000./total);self.positionChanged.emit(seconds)   # c034: glides between reports

    def begin_scrub(self):
        self.scrub_resume=self.playing
        if self.playing:
            try:self.device.pause();self.playing=False;self.timer.stop();self.play_control('Ouvir trecho')
            except OSError as exc:self.fail(exc)

    def preview_scrub(self,position):
        if self.context and self.loaded_key==self.context['key']:self.display_position(position)

    def finish_scrub(self):
        resume=self.scrub_resume;self.scrub_resume=False
        if not self.selection_playable:return
        self.playing=resume;self.seek()

    def seek(self):
        if not self.clip or not self.context or self.loaded_key!=self.context['key'] or self.timeline.isSliderDown():return
        self.display_position(self.timeline.value())
        if self.device.opened and not self.playing:self.device.close()
        if self.playing:
            # A seek at the right edge is the end, never an implicit replay.
            if self.timeline.value()>=self.timeline.maximum():
                self.device.close();self.playing=False;self.timer.stop();self.play_control('Ouvir trecho')
            else:self.play_loaded()

    def wave_scrub_start(self):
        if not self.timeline.isEnabled():return
        self.wave_resume=self.playing
        if self.playing:
            try:self.device.pause();self.playing=False;self.timer.stop()
            except OSError as exc:self.fail(exc)

    def wave_scrub_move(self,ratio):
        if not self.timeline.isEnabled():return
        position=round(max(0,min(1,ratio))*self.timeline.maximum())
        with QSignalBlocker(self.timeline):self.timeline.setValue(position)
        self.display_position(position)

    def wave_seek(self,ratio):
        if not self.timeline.isEnabled():return
        resume=getattr(self,'wave_resume',None);self.wave_resume=None
        if resume is not None:self.playing=resume
        self.timeline.setValue(round(max(0,min(1,ratio))*self.timeline.maximum()));self.seek()

    def tick(self):
        if self.timeline.isSliderDown():return
        try:
            position=max(0,min(self.timeline.maximum(),self.media_position()))
            with QSignalBlocker(self.timeline):self.timeline.setValue(position)
            self.display_position(position)
            if self.device.mode()!='playing':self.playing=False;self.timer.stop();self.play_control('Ouvir trecho')
        except OSError as exc:self.fail(exc)
    def fail(self,error):
        self.stop();self.play_button.setEnabled(bool(self.selection_playable and self.context and self.context['audio'].is_file()))
        self.caption.setText(tr('Não foi possível reproduzir o trecho.')+' '+str(error))
        self.caption.show()
    def stop(self):
        self.tempo.cancel();self.rate_resume=False;self.timer.stop();self.device.close();self.playing=False;self.scrub_resume=False;self.play_control('Ouvir trecho')
        with QSignalBlocker(self.timeline):self.timeline.setSliderDown(False)

        if self.process:self.process.kill();self.process=None;self.generation+=1
    def set_details_visible(self,shown):
        """r6: fold the waveform, timeline and context options away; play/speed stay."""
        self.fold_button.setArrowType(Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow)
        for widget in self.details:widget.setVisible(shown)
        if shown and getattr(self,'strip_narrow',False):self.clock.hide()

    def close_player(self):
        self.stop();self.tempo.reset();self.rate_ready=None;self.play_clip=None;self.generation+=1;self.preview_delay.stop()
        for path in (self.clip,):
            if path:path.unlink(missing_ok=True)
        self.clip=None;self.loaded_key=None;self.context=None
        self.browser_button.hide();self.speed_button.setEnabled(False)
        self.waveform.peaks=[];self.waveform.update();self.context_note.hide()
        self.selection_playable=True

    def allow_playback(self,allowed):
        self.selection_playable=bool(allowed)
        self.speed_button.setEnabled(bool(allowed and self.context and self.context['audio'].is_file()))
        if not allowed and self.playing:self.stop()
        self.play_button.setEnabled(bool(allowed and self.context and self.context['audio'].is_file() and self.process is None and self.tempo.process is None))
