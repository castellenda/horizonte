"""Bounded PCM playback through Windows waveOut; paths stay in Python Unicode I/O."""
import ctypes,os,wave
from ctypes import wintypes as W

class Format(ctypes.Structure):
    _fields_=[('tag',W.WORD),('channels',W.WORD),('rate',W.DWORD),('bytes_second',W.DWORD),('align',W.WORD),('bits',W.WORD),('extra',W.WORD)]
class Header(ctypes.Structure):
    _fields_=[('data',ctypes.c_void_p),('length',W.DWORD),('recorded',W.DWORD),('user',ctypes.c_size_t),('flags',W.DWORD),('loops',W.DWORD),('next',ctypes.c_void_p),('reserved',ctypes.c_size_t)]
class Clock(ctypes.Structure):
    _fields_=[('type',W.UINT),('value',W.DWORD),('padding',W.DWORD)]

class WaveDevice:
    def __init__(self):
        self.opened=False;self.api=None;self.handle=None;self.stream=None;self.buffers=[];self.state='stopped';self.start_frame=0;self.remaining=0;self.last_position=0
    def _api(self):
        if self.api is not None:return
        if os.name!='nt':raise OSError('Windows audio is unavailable')
        self.api=ctypes.WinDLL('winmm')
        signatures={'waveOutOpen':[ctypes.POINTER(W.HANDLE),W.UINT,ctypes.POINTER(Format),ctypes.c_size_t,ctypes.c_size_t,W.DWORD],
            'waveOutPrepareHeader':[W.HANDLE,ctypes.POINTER(Header),W.UINT],'waveOutWrite':[W.HANDLE,ctypes.POINTER(Header),W.UINT],
            'waveOutUnprepareHeader':[W.HANDLE,ctypes.POINTER(Header),W.UINT],'waveOutGetPosition':[W.HANDLE,ctypes.POINTER(Clock),W.UINT],
            'waveOutGetErrorTextW':[W.UINT,W.LPWSTR,W.UINT]}
        for name in ['waveOutReset','waveOutPause','waveOutRestart','waveOutClose']:signatures[name]=[W.HANDLE]
        for name,args in signatures.items():fn=getattr(self.api,name);fn.argtypes=args;fn.restype=W.UINT
    def _check(self,code,operation):
        if code:
            text=ctypes.create_unicode_buffer(512);self.api.waveOutGetErrorTextW(code,text,len(text))
            error=OSError(f'{operation}: {text.value} (waveOut {code})');error.audio_code=code;error.audio_operation=operation;raise error
    def open(self,path):
        self.close();self._api();self.path=os.fspath(path)
        with wave.open(self.path,'rb') as stream:
            self.channels=stream.getnchannels();self.rate=stream.getframerate();self.width=stream.getsampwidth();self.frames=stream.getnframes()
            if stream.getcomptype()!='NONE' or self.width!=2:raise OSError('Review playback requires PCM signed 16-bit audio')
        self.opened=True;self.last_position=0
    def _reset(self):
        if self.handle:
            self._check(self.api.waveOutReset(self.handle),'reset')
            for header,buffer in self.buffers:self._check(self.api.waveOutUnprepareHeader(self.handle,ctypes.byref(header),ctypes.sizeof(header)),'unprepare')
            self.buffers=[];self._check(self.api.waveOutClose(self.handle),'close');self.handle=None
        if self.stream:self.stream.close();self.stream=None
        self.state='stopped'
    def _pump(self):
        if not self.handle:return
        for pair in list(self.buffers):
            if pair[0].flags&1:
                self._check(self.api.waveOutUnprepareHeader(self.handle,ctypes.byref(pair[0]),ctypes.sizeof(Header)),'unprepare');self.buffers.remove(pair)
        while self.remaining and len(self.buffers)<4:
            count=min(self.remaining,max(1,self.rate//2));pcm=self.stream.readframes(count)
            if not pcm:raise OSError('Unexpected end of review audio')
            count=len(pcm)//(self.channels*self.width);self.remaining-=count
            buffer=ctypes.create_string_buffer(pcm);header=Header(ctypes.cast(buffer,ctypes.c_void_p),len(pcm),0,0,0,0,None,0)
            self._check(self.api.waveOutPrepareHeader(self.handle,ctypes.byref(header),ctypes.sizeof(header)),'prepare')
            self.buffers.append((header,buffer));self._check(self.api.waveOutWrite(self.handle,ctypes.byref(header),ctypes.sizeof(header)),'write')
        if not self.remaining and not self.buffers:self.state='stopped';self.last_position=round(self.end_frame*1000/self.rate)
    def play(self,position=0,end=None):
        if not self.opened:raise OSError('Audio is not open')
        self._reset();self.stream=wave.open(self.path,'rb');self.start_frame=min(self.frames,max(0,int(position*self.rate/1000)))
        self.end_frame=self.frames if end is None else min(self.frames,max(self.start_frame,int(end*self.rate/1000)))
        self.stream.setpos(self.start_frame);self.remaining=self.end_frame-self.start_frame;self.last_position=round(self.start_frame*1000/self.rate)
        fmt=Format(1,self.channels,self.rate,self.rate*self.channels*self.width,self.channels*self.width,16,0);handle=W.HANDLE()
        try:
            self._check(self.api.waveOutOpen(ctypes.byref(handle),0xffffffff,ctypes.byref(fmt),0,0,0),'open');self.handle=handle
            self.state='playing';self._pump()
        except Exception:self._reset();raise
    def pause(self):
        if self.handle:self._pump();self._check(self.api.waveOutPause(self.handle),'pause');self.state='paused'
    def position(self):
        if self.handle:
            self._pump()
            if self.state!='stopped':
                clock=Clock(2,0,0);self._check(self.api.waveOutGetPosition(self.handle,ctypes.byref(clock),ctypes.sizeof(clock)),'position')
                frames=clock.value if clock.type==2 else clock.value/(self.channels*self.width) if clock.type==4 else clock.value*self.rate/1000
                self.last_position=min(round(self.end_frame*1000/self.rate),round((self.start_frame+frames)*1000/self.rate))
        return self.last_position
    def mode(self):self._pump();return self.state
    def close(self):
        try:self._reset()
        finally:self.opened=False


import sys
if sys.platform == "darwin":
    from .review_audio_macos import WaveDevice
