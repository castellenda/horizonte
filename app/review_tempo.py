"""Pitch-preserving temporary audio variants using the bundled FFmpeg."""
import wave
from PySide6.QtCore import QObject,QProcess
from .paths import media_tools


class TempoCache(QObject):
    def __init__(self,parent):
        super().__init__(parent);self.process=None;self.generation=0;self.files={};self.original=None

    def cancel(self):
        self.generation+=1
        if self.process:
            process=self.process;process.kill();process.waitForFinished(1000);self.process=None

    def reset(self):
        self.cancel()
        for path,_ in self.files.values():path.unlink(missing_ok=True)
        self.files={};self.original=None

    def request(self,original,rate,target_factory,done):
        self.cancel()
        if self.original!=original:self.reset();self.original=original
        if rate==1:done(original,1,None);return
        if rate in self.files:
            path,duration=self.files[rate]
            if path.is_file():done(path,duration,None);return
        target=target_factory('.wav');process=QProcess(self);self.process=process;generation=self.generation
        def finish(code,*unused):
            if self.process is process:self.process=None
            if generation!=self.generation:
                target.unlink(missing_ok=True);process.deleteLater();return
            try:
                if code:raise OSError(process.readAllStandardError().data().decode('utf-8','replace')[-1000:])
                with wave.open(str(target),'rb') as stream:duration=stream.getnframes()/stream.getframerate()
                if duration<=0:raise OSError('Empty tempo audio')
                self.files[rate]=(target,duration);done(target,duration,None)
            except (OSError,wave.Error) as exc:target.unlink(missing_ok=True);done(None,None,str(exc))
            process.deleteLater()
        process.finished.connect(finish)
        def failed(error):
            if error==QProcess.ProcessError.FailedToStart:finish(-1)
        process.errorOccurred.connect(failed)
        process.start(media_tools()[0],['-nostdin','-v','error','-n','-i',str(original),'-af',f'atempo={rate:g}',
                                      '-ac','1','-ar','16000','-c:a','pcm_s16le',str(target)])
