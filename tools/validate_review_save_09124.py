import json,os,subprocess
from pathlib import Path
r=Path.cwd();a=(r/'dist/HorizonteDownloader-0.9.12.4').resolve();o=a/'validation/review-save-export';o.mkdir(exist_ok=True)
cfg=a/'validation/review-save-export.config.json';cfg.write_text(json.dumps(dict(output=str(o),project=str((r/'dist/HorizonteDownloader-0.9.12/qa-state/transcription/projects/0743ad0348c14738bb72f65825041ab3/project.json').resolve()))),encoding='utf-8')
env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',QT_QPA_FONTDIR='C:/Windows/Fonts',TEMP=str(a/'validation/tmp'),TMP=str(a/'validation/tmp'));env.pop('PYTHONPATH',None)
with (o/'run.log').open('wb') as stream:
 p=subprocess.run([str(a/'HorizonteDownloader-0.9.12.4.exe'),'--review-check-096',str(cfg)],cwd=a,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=150)
report=json.loads((o/'validation.json').read_text(encoding='utf-8'));print(json.dumps(dict(exit_code=p.returncode,passed=report['passed'],keys=list(report),error=report.get('error')),ensure_ascii=True))
