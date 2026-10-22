import os,sys,json,time,wave,hashlib,copy,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
O=Path(os.environ.get('REVIEW_VALIDATION_OUTPUT',ROOT.parent/'Relatorios/Audio-Review-09122'));O.mkdir(parents=True,exist_ok=True)
os.environ.update(DOWNLOADER_DATA=str(O/'state'),QT_QPA_PLATFORM='offscreen',PYTHONDONTWRITEBYTECODE='1')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QEventLoop,QTimer
from app.ui import Window,STYLE
from app.review_audio import WaveDevice
from app import transcription_project as data
A=ROOT/'dist/HorizonteDownloader-0.9.12';project_path=A/'qa-state/transcription/projects/0743ad0348c14738bb72f65825041ab3/project.json';project=data.load(project_path);original_hash=hashlib.sha256(project_path.read_bytes()).hexdigest();audio=Path(project['source']['sample_audio'])
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);w=Window();w.resize(1672,1040);w.show();w.navigate('transcribe');page=w.transcription_page
report=dict(passed=False,native=[],ui=[],project=str(project_path),source=str(audio))
def settle(ms=20):
 loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec()
def wait(f,seconds=15):
 end=time.monotonic()+seconds
 while not f():
  if time.monotonic()>end:raise TimeoutError('review validation')
  settle()
try:
 # Full source and complete decode: no ASR/model execution.
 from app.paths import media_tools
 decode=subprocess.run([media_tools()[0],'-v','error','-i',str(audio),'-f','null','-'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x8000000);assert decode.returncode==0,decode.stderr
 paths=list(O.glob('*.wav'))+list(O.glob('pasta*/*.wav'))
 paths.append(Path(r'C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\data\background-099\transcription-regression\speed-tone.wav'))
 paths.append(audio)
 device=WaveDevice()
 for path in paths:
  assert path.is_file(),path;device.open(path)
  for start in ([0,97413,498188] if path==audio else [0]):
   device.play(start,start+300);positions=[];wait(lambda:(positions.append(device.position()) or device.mode()!='playing'))
   assert device.position()==start+300 and positions==sorted(positions),(path,positions)
   report['native'].append(dict(path=str(path),start_ms=start,end_ms=device.position()))
  device.close()
 copy_path=O/'project-copy.json';data.save(project,copy_path);page.load_project(copy_path);settle();v=page.review_player
 for rate in [1.,1.5,2.]:
  v.set_rate(rate)
  for context in [0,1]:
   v.context_options.setCurrentIndex(context);v.continuous.setChecked(False);v.set_context(project['source'],97.413,97.813);v.preview_delay.stop();v.prepare(False);wait(lambda:v.process is None)
   assert v.loaded_key==v.context['key'],v.caption.text();assert v.waveform.peaks
   with wave.open(str(v.clip),'rb') as clip,wave.open(str(audio),'rb') as source:
    source.setpos(round(v.begin*source.getframerate()));assert clip.readframes(clip.getnframes())==source.readframes(clip.getnframes()),'Waveform clip differs from original timecode'
   peaks=list(v.waveform.peaks);v.prepare_rate(False);wait(lambda:v.tempo.process is None);assert v.rate_ready==(v.clip,rate),v.caption.text()
   start=time.monotonic();v.play_loaded();assert v.playing;wait(lambda:not v.playing);elapsed=time.monotonic()-start
   assert abs(elapsed-v.duration/rate)<.4,(rate,elapsed,v.duration);assert v.waveform.peaks==peaks
   report['ui'].append(dict(rate=rate,context_seconds=context*2,begin=v.begin,duration=v.duration,wall_seconds=elapsed,position_ms=v.timeline.value(),max_ms=v.timeline.maximum(),waveform_pcm_identical=True))
 # Pause/seek/continuous share the existing UI time domain.
 v.continuous.setChecked(True);v.set_context(project['source'],497,497.4);v.preview_delay.stop();v.prepare(False);wait(lambda:v.process is None);assert abs(v.begin+v.duration-498.688)<.03
 v.set_rate(1.);v.prepare_rate(False);wait(lambda:v.tempo.process is None);v.play_loaded();settle(180);v.toggle();assert not v.playing;position=v.timeline.value();settle(100);assert v.timeline.value()==position;v.wave_seek(.7);v.play_loaded();wait(lambda:not v.playing);report['pause_seek_continuous']=True
 # Missing original with retained sample remains playable; missing both stays disabled.
 source=dict(project['source'],file=str(O/'original-moved.mp4'));v.set_context(source,97,97.3);assert v.play_button.isEnabled();v.preview_delay.stop()
 missing=dict(source,sample_audio=str(O/'absent.wav'));v.set_context(missing,97,97.3);assert not v.play_button.isEnabled();v.preview_delay.stop();report['missing_media_handled']=True
 # Existing project/history reopening and exports on copies only.
 page.load_project(copy_path);settle();assert page.project['id']==project['id']
 for fmt in ['txt','srt','vtt','json']:data.export(page.project,O/('export.'+fmt),fmt);assert (O/('export.'+fmt)).stat().st_size
 data.save(page.project,copy_path);assert data.load(copy_path)['id']==project['id'];report['save_reopen_exports']=True
 v.set_context(project['source'],97.413,128.965);v.preview_delay.stop();v.prepare(False);wait(lambda:v.process is None);v.play_loaded();settle(350);assert v.playing;v.toggle();w.grab().save(str(O/'review-corrected.png'));report['screenshot']=str(O/'review-corrected.png')
 assert hashlib.sha256(project_path.read_bytes()).hexdigest()==original_hash;report['user_project_unchanged']=True;report['passed']=True
except Exception:
 import traceback;report['error']=traceback.format_exc()
finally:
 page.review_player.close_player();w._closing=True;w.close();app.processEvents();(O/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=True))
raise SystemExit(not report['passed'])
