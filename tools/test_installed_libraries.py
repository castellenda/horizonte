
import sys,os,json,time,wave,shutil,subprocess,hashlib,ssl,urllib.request,urllib.error
from pathlib import Path
I=Path(sys.argv[1]);O=Path(sys.argv[2]);STATE=Path(sys.argv[3]);sys.path.insert(0,str(I/'advanced-runtime'))
from app.installation import configure_environment
configure_environment(I)
from app.review_audio import WaveDevice
from app import transcription_project as project
import ctypes
audio_count=ctypes.WinDLL('winmm').waveOutGetNumDevs()
report=dict(audio_devices=audio_count,passed=False,python=sys.executable,base_prefix=sys.base_prefix,audio=[],exports=[])
try:
 fixture=O/'media/two.wav'
 for drive,base in [('C',STATE/'audio-tests-4'),('E',O/'audio-tests-4')]:
  long=base/('Áudio revisão e espaços ' * 5).strip()/('Nome longo çãé ' * 6).strip();long.mkdir(parents=True,exist_ok=True)
  source=long/('Revisão — locutores e timecodes '+('longo '*12).strip()+'.wav');assert not source.exists();shutil.copy2(fixture,source)
  with wave.open(str(source)) as stream:duration=stream.getnframes()/stream.getframerate()
  for index,start in enumerate((0,24,duration-1.2)):
   for rate in (1,1.5,2):
    clip=base/f'clip-{index}-{rate}.wav'
    command=[str(I/'advanced-runtime/bin/ffmpeg.exe'),'-nostdin','-v','error','-n','-ss',str(start),'-t','1','-i',str(source),'-af',f'atempo={rate}','-ac','1','-ar','16000','-c:a','pcm_s16le',str(clip)]
    subprocess.run(command,check=True,creationflags=0x8000000)
    with wave.open(str(clip)) as converted:assert abs(converted.getnframes()/converted.getframerate()-1/rate)<.08
    device=WaveDevice();device.open(clip);position=None
    try:
     device.play(0);time.sleep(.15);position=device.position();assert position>0
    except OSError as error:
     if audio_count or getattr(error,'audio_code',None)!=2:raise
     report['playback_pending']=dict(reason='No waveOut output endpoint available to test process',native_code=error.audio_code)
    finally:device.close()
    report['audio'].append(dict(drive=drive,unicode_source=str(source),path_length=len(str(source)),start=start,rate=rate,native_position_ms=position))
  device=WaveDevice()
  try:device.open(base/'missing.wav');raise AssertionError('Missing audio accepted')
  except FileNotFoundError:report['missing_audio_rejected']=True
 history=json.loads((O/'validation.json').read_text(encoding='utf-8'));task=next(t['task_id'] for t in history['cases'] if t['name']=='advanced-gpu')
 original=STATE/'transcription/projects'/task/'project.json';doc=project.load(original);hash_before=hashlib.sha256(original.read_bytes()).hexdigest()
 target=O/'manual-exports-audio-retest';target.mkdir(exist_ok=True)
 for kind in ('txt','srt','vtt','json'):
  path=target/('Resultado revisão.'+kind);project.export(doc,path,kind);assert path.stat().st_size>0;report['exports'].append(str(path))
 project.save(doc,target/'saved-project.json');reopened=project.load(target/'saved-project.json');assert reopened['document']==doc['document'];assert hashlib.sha256(original.read_bytes()).hexdigest()==hash_before
 assert (target/'Resultado revisão.vtt').read_text(encoding='utf-8').startswith('WEBVTT')
 report['saved_reopened']=True;report['original_preserved']=True
 ca=Path(os.environ['SSL_CERT_FILE']);assert ca.is_relative_to(I) and ca.is_file()
 try:
  with urllib.request.urlopen('https://example.org/',context=ssl.create_default_context(cafile=str(ca)),timeout=45) as response:report['tls_status']=response.status
 except urllib.error.HTTPError as e:report['tls_status']=e.code
 report['tls_verified']=True
 report['ca_bundle']=str(ca);report['decoding_exports_tls_passed']=True;report['passed']=bool(audio_count)
except Exception:
 import traceback;report['error']=traceback.format_exc()
(O/'audio-export-tls.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True));raise SystemExit(not report['passed'])
