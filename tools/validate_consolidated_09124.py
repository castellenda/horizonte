"""Directed real-executable validation for the integrated candidate."""
import os,sys,json,subprocess,shutil,time
from pathlib import Path
R=Path(__file__).resolve().parents[1]
A=(R/'dist/HorizonteDownloader-0.9.12.4').resolve();O=A/'validation';O.mkdir(exist_ok=True)
EXE=A/'HorizonteDownloader-0.9.12.4.exe'
B=R.parent/'Relatorios/Testes'
env=dict(os.environ,PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',
    QT_QPA_FONTDIR='C:/Windows/Fonts',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
    HF_TOKEN='',HUGGING_FACE_HUB_TOKEN='',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',
    PATH=os.environ['SystemRoot']+';'+os.environ['SystemRoot']+'\\System32',
    TEMP=str(O/'tmp'),TMP=str(O/'tmp'),HF_HOME=str(O/'hf'),DOWNLOADER_DATA=str(O/'state'))
(O/'tmp').mkdir(exist_ok=True)
guard=O/'guard';guard.mkdir(exist_ok=True)
s=(B/'guard/sitecustomize.py').read_text(encoding='utf-8')
s=s.replace("if '\\\\.codex\\\\' in p or", "if "+repr(str(R).lower())+" in p or '\\\\.codex\\\\' in p or")
(guard/'sitecustomize.py').write_text(s,encoding='utf-8')
env['PYTHONPATH']=str(guard);env['POC_GUARD_LOG']=str(O/'guard-logs')
env.pop('PYTHONHOME',None)
report=dict(passed=False,executable=str(EXE),checks=[])
def run(flag,config,output,limit=900):
 cfg=O/(output+'.config.json');cfg.write_text(json.dumps(config),encoding='utf-8')
 with (O/(output+'.log')).open('wb') as log:
  p=subprocess.run([str(EXE),flag,str(cfg)],cwd=A,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=limit,creationflags=0x8000000)
 result=json.loads((Path(config['output'])/'validation.json').read_text(encoding='utf-8'))
 assert p.returncode==0 and result['passed'],result
 report['checks'].append(dict(name=output,passed=True,result=str(Path(config['output'])/'validation.json')))
 (O/'validation.json').write_text(json.dumps(report,indent=2))
try:
 cached=O/'inference-final/validation.json'
 if not (cached.is_file() and json.loads(cached.read_text(encoding='utf-8'))['passed']):
  run('--integration-check-095',dict(output=str(O/'inference-final'),fixtures=str(B/'fixtures'),visual=True,
     capture_states=True,cases=[dict(name='advanced-gpu',device='cuda',language='pt',count=2),
      dict(name='advanced-cpu',device='cpu',language='pt',count=2),
      dict(name='simple-gpu',device='cuda',language='pt',speakers=False,timecodes=False),
      dict(name='simple-cpu',device='cpu',language='pt',speakers=False,timecodes=False)]),'inference',1200)
 else:report['checks'].append(dict(name='inference',passed=True,result=str(cached)))
 audio=next((R/'dist/HorizonteDownloader-0.9.12/qa-state/transcription/tasks/0743ad0348c14738bb72f65825041ab3/advanced').glob('audio.wav'))
 long=O/('áudio revisão ç '+('nome longo '*12)).strip()/('reprodução '+('Unicode áudio '*8)+'.wav');long.parent.mkdir(exist_ok=True);shutil.copyfile(audio,long)
 run('--review-audio-check',dict(output=str(O/'review'),paths=[str(long),str(audio)],audio=str(long),
    intervals=[[0,.3],[97.413,97.813],[498.188,498.488]]),'review',120)
 # Reuse the existing actual HLS download/decoder checks against this EXE.
 s=(B/'basic.py').read_text(encoding='utf-8')
 s=s.replace("O=BASE/'basic'","O=Path("+repr(str(O/'formats'))+")")
 s=s.replace("EXE=Path('E:\\\\Automações\\\\Horizonte Downloader\\\\Builds-e-Instaladores\\\\Teste-Migracao\\\\App\\\\HorizonteDownloader-0.9.12.exe')","EXE=Path("+repr(str(EXE))+")")
 s=s.replace("TOOLS=P/'bin'","TOOLS=EXE.parent/'advanced-runtime/bin'")
 f=O/'formats-test.py';f.write_text(s,encoding='utf-8')
 with (O/'formats.log').open('wb') as log:
  p=subprocess.run([sys.executable,'-B',str(f)],cwd=A,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=300)
 result=json.loads((O/'formats/validation.json').read_text());assert p.returncode==0 and result['passed'],result
 report['checks'].append(dict(name='four-formats',passed=True,result=str(O/'formats/validation.json')))
 report['passed']=True
except Exception:
 import traceback;report['error']=traceback.format_exc()
finally:
 (O/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=True))
raise SystemExit(not report['passed'])
