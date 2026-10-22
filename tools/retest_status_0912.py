import os,subprocess,sys,json
from pathlib import Path
out=Path('data/status-0912/native-retest');out.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,QT_QPA_PLATFORM='windows',QT_QPA_FONTDIR='C:/Windows/Fonts',QT_SCALE_FACTOR='1')
rows=[]
for name in ['test_copy_feedback_cursor.py','test_speaker_09103.py','test_visual_092.py']:
 r=subprocess.run([sys.executable,'-c',"import unittest,sys;from PySide6.QtWidgets import QApplication;from app.ui import STYLE;a=QApplication([]);a.setStyle('Fusion');a.setStyleSheet(STYLE);r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover('tests',pattern=sys.argv[1]));a.processEvents();raise SystemExit(not r.wasSuccessful())",name],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=45)
 (out/(name+'.log')).write_bytes(r.stdout);rows.append(dict(file=name,returncode=r.returncode));print(rows[-1],flush=True)
(out/'validation.json').write_text(json.dumps(rows,indent=2))
raise SystemExit(any(x['returncode'] for x in rows))
