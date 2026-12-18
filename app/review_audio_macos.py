"""Bounded PCM playback through Qt's native CoreAudio sink; no wall-clock model."""
import os, wave
from PySide6.QtCore import QIODevice
try:
    from PySide6.QtMultimedia import QtAudio as QAudio   # Qt 6.10+ name
except ImportError:                                      # Qt 6.9 (macOS 14 build): same enums
    from PySide6.QtMultimedia import QAudio
from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices

class PCMStream(QIODevice):
    def __init__(self, path, start_frame, end_frame, frame_bytes):
        super().__init__()
        self.stream=wave.open(path,'rb');self.stream.setpos(start_frame)
        self.remaining=(end_frame-start_frame)*frame_bytes;self.frame_bytes=frame_bytes;self.pending=b''
        self.open(QIODevice.OpenModeFlag.ReadOnly)
    def isSequential(self):return True
    def bytesAvailable(self):return self.remaining+super().bytesAvailable()
    def atEnd(self):return self.remaining==0
    def readData(self,maximum):
        count=min(maximum,self.remaining,65536)
        if count<=0:return b''
        if len(self.pending)<count:
            frames=(count-len(self.pending)+self.frame_bytes-1)//self.frame_bytes
            self.pending+=self.stream.readframes(frames)
        data,self.pending=self.pending[:count],self.pending[count:]
        self.remaining-=len(data)
        return data
    def writeData(self,data):return -1
    def close(self):
        if self.stream:self.stream.close();self.stream=None
        super().close()

class WaveDevice:
    def __init__(self):
        self.opened=False;self.sink=None;self.reader=None;self.state='stopped';self.last_position=0
    def open(self,path):
        self.close();self.path=os.fspath(path)
        with wave.open(self.path,'rb') as stream:
            self.channels=stream.getnchannels();self.rate=stream.getframerate();self.width=stream.getsampwidth();self.frames=stream.getnframes()
            if stream.getcomptype()!='NONE' or self.width!=2:raise OSError('Review playback requires PCM signed 16-bit audio')
        self.opened=True;self.last_position=0
    def _reset(self):
        if self.sink:
            self.sink.stop();self.sink.deleteLater();self.sink=None
        if self.reader:
            self.reader.close();self.reader.deleteLater();self.reader=None
        self.state='stopped'
    def play(self,position=0,end=None):
        if not self.opened:raise OSError('Audio is not open')
        self._reset()
        self.start_frame=min(self.frames,max(0,int(position*self.rate/1000)))
        self.end_frame=self.frames if end is None else min(self.frames,max(self.start_frame,int(end*self.rate/1000)))
        self.last_position=round(self.start_frame*1000/self.rate)
        if self.end_frame==self.start_frame:return
        fmt=QAudioFormat();fmt.setSampleRate(self.rate);fmt.setChannelCount(self.channels)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        device=QMediaDevices.defaultAudioOutput()
        if device.isNull():raise OSError('Nenhuma saída de áudio disponível no macOS.')
        if not device.isFormatSupported(fmt):raise OSError('A saída de áudio não suporta o PCM de revisão.')
        self.reader=PCMStream(self.path,self.start_frame,self.end_frame,self.channels*self.width)
        self.sink=QAudioSink(device,fmt);self.sink.setBufferSize(max(4096,self.rate*self.channels*self.width//10))
        self.sink.start(self.reader)
        if self.sink.error() not in (QAudio.Error.NoError, QAudio.Error.UnderrunError):
            error = str(self.sink.error())
            self._reset();raise OSError('Não foi possível iniciar a saída de áudio do macOS: '+error)
        self.state='playing'
    def pause(self):
        if self.sink and self.state=='playing':
            self.position();self.sink.suspend();self.state='paused'
    def position(self):
        if self.sink and self.state!='stopped':
            end=round(self.end_frame*1000/self.rate)
            self.last_position=min(end,round(self.start_frame*1000/self.rate+self.sink.processedUSecs()/1000))
            self.mode()
        return self.last_position
    def mode(self):
        if self.sink and self.state=='playing':
            error=self.sink.error()
            if error not in (QAudio.Error.NoError,QAudio.Error.UnderrunError):
                raise OSError('A saída de áudio foi interrompida pelo macOS.')
            if self.sink.state()==QAudio.State.IdleState and self.reader.atEnd():
                self.state='stopped';self.last_position=round(self.end_frame*1000/self.rate)
        return self.state
    def close(self):
        self._reset();self.opened=False
