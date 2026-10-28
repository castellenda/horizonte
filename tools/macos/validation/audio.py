from pathlib import Path
import os,sys,time,json,subprocess,traceback,wave
ROOT=Path('/Users/castellen/Developer/Horizonte-Downloader');SRC=Path(sys._MEIPASS)
BASE=ROOT/'logs/macos-v1-tests/audio';BASE.mkdir(exist_ok=True)
os.environ['DOWNLOADER_DATA']=str(BASE/'state');sys.path.insert(0,str(SRC))
from PySide6.QtWidgets import QApplication
from app.review_audio import WaveDevice
from app.review_player import ReviewPlayer
from app.theme import STYLE
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
path=BASE/'áudio — João 你好.wav'
if not path.exists():subprocess.run([str(SRC/'bin/ffmpeg'),'-v','error','-f','lavfi','-i','sine=frequency=440:duration=6','-ac','1','-ar','16000','-c:a','pcm_s16le',str(path)],check=True)
def pump(seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:app.processEvents();time.sleep(.008)
def wait(predicate,timeout=10):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  app.processEvents()
  if predicate():return
  time.sleep(.008)
 raise TimeoutError('Native audio condition timed out')
report={'backend':'QAudioSink/CoreAudio','native_clock':'QAudioSink.processedUSecs','cases':[]};d=WaveDevice();player=None
try:
 d.open(path);d.play(300,2200);d.sink.setVolume(.03);pump(.45)
 position=d.position();assert 400<=position<1300,position
 d.pause();paused=d.position();pump(.25);after=d.position();assert abs(after-paused)<40,(paused,after)
 report['pause_native_clock']={'before':paused,'after':after}
 d.play(1200,1800);d.sink.setVolume(.03);wait(lambda:d.mode()=='stopped',3)
 assert d.position()==1800
 report['seek_bounded_end']='PASS';d.close()
 player=ReviewPlayer();player.show();player.set_context({'file':str(path)},1,5)
 wait(lambda:player.clip is not None and player.process is None)
 for rate in [1.,1.5,2.]:
  player.stop();player.set_rate(rate);player.timeline.setValue(0);player.play_loaded()
  wait(lambda:player.playing)
  player.device.sink.setVolume(.03)
  started=time.monotonic();pump(.3)
  actual=player.media_position();assert actual>100
  assert player.device.reader.remaining <= path.stat().st_size
  wait(lambda:not player.playing,8)
  elapsed=time.monotonic()-started
  expected=player.duration/rate
  assert abs(elapsed-expected)<.6,(rate,elapsed,expected)
  report['cases'].append({'rate':rate,'elapsed_seconds':round(elapsed,3),'expected_seconds':round(expected,3),'real_position_after_300ms':actual,'native_clock':True})
 # Context includes the original offset; waveform and timeline stay in source seconds.
 player.context_options.setCurrentIndex(1);wait(lambda:player.process is None and player.loaded_key==player.context['key'])
 assert player.begin==0 and player.duration>=5.9
 report['context_plus_two_seconds']='PASS'
 report['unicode_path']='PASS';report['ok']=True
except Exception:report['ok']=False;report['error']=traceback.format_exc();print(report['error'],flush=True)
finally:
 d.close()
 if player:player.close_player();player.close()
 (BASE/'results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
sys.exit(0 if report.get('ok') else 1)
