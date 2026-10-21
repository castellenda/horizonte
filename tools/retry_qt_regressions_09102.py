import os,subprocess,sys,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'data/companion-09102/qt-production-style';out.mkdir(exist_ok=True)
rows=[]
for name in ['test_copy_feedback_cursor.py','test_review_097.py','test_review_0981.py','test_visual_092.py']:
 code="import sys,unittest;from PySide6.QtWidgets import QApplication;from app.ui import STYLE;app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);suite=unittest.defaultTestLoader.discover('tests',pattern=sys.argv[1]);result=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(not result.wasSuccessful())"
 r=subprocess.run([sys.executable,'-c',code,name],cwd=root,env=dict(os.environ,QT_QPA_PLATFORM='windows',QT_SCALE_FACTOR='1'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
 text=r.stdout.decode('utf-8',errors='replace');(out/(name+'.log')).write_text(text,encoding='utf-8');m=re.search(r'Ran (\d+) tests?',text);rows.append({'file':name,'passed':r.returncode==0,'cases':int(m[1]) if m else 0,'returncode':r.returncode})
(out/'validation.json').write_text(json.dumps({'passed':all(r['passed'] for r in rows),'files':rows},indent=2),encoding='utf-8');print(json.dumps(rows))
