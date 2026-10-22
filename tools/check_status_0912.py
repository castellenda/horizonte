"""Render actual Qt widgets using explicit state fixtures; no network/AI/user state."""
import os,sys,json,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
OUT=ROOT/'data/status-0912/qt';OUT.mkdir(parents=True,exist_ok=True)
os.environ.update(DOWNLOADER_DATA=str(OUT/'isolated-state'),QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts')
from PySide6.QtWidgets import QApplication,QLabel
from PySide6.QtTest import QTest
from app.ui import Window,STYLE
from app.status_palette import COLORS,colorize
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
w=Window();w.download_queue.user_paused=True;w.resize(1672,1000);w.show();app.processEvents()
q=w.download_queue;p=w.transcription_page
assert not hasattr(w,'download_workspace')
assert w.url.metaObject().className()=='QLineEdit'
assert COLORS['analyzing']!=COLORS['processing']==COLORS['downloading']
base='v0.9.10.4-candidate'
unchanged=['app/interface.py','app/ui.py','app/queue_view.py','app/download_queue.py','app/transcription_view.py','app/transcription_layout.py','app/worker.py','app/transcription.py','companion/extension/popup.js','companion/extension/popup.html','companion/extension/background.js']
for name in unchanged:
 expected=subprocess.check_output(['git','show',base+':'+name]).replace(b'0.9.10.3',b'0.9.12')
 assert (ROOT/name).read_bytes()==expected,name
ids=[]
for title,status in [('Cenário visual — download em andamento','running'),('Cenário visual — concluído','completed'),('Cenário visual — falha controlada','failed'),('Cenário visual — cancelado pelo usuário','cancelled'),('Cenário visual — aguardando (fila pausada)','pending')]:
 identity=q.model.add(['https://example.invalid/'+status],dict(action='queued_download',kind='video',container='mp4',destination=str(OUT/'exports')),title=title)[0]
 q.model.update(identity,status=status,percent=37 if status=='running' else None);ids.append(identity)
q.active_id=ids[0];q.phase='downloading';q.refresh();QTest.qWait(100)
assert q.active_bar.value()==37 and q.active_bar.property('taskState')=='downloading'
w.grab().save(str(OUT/'download-active.png'))
q.phase='analyzing';q.refresh();QTest.qWait(50);assert q.active_bar.maximum()==0
w.grab().save(str(OUT/'download-analysis.png'))
q.active_id=None;q.phase=None;q.refresh()
w.navigate('transcribe');p.reset_stage_colors()
# Feed the public UI event path, never a fabricated worker or IPC endpoint.
for stage,state in [('Analisando o link…','analyzing'),('Transcrevendo bloco 1','processing')]:
 p.handle_event(dict(event='stage',message=stage))
 p.handle_event(dict(event='audio_progress',percent=37)) if state=='processing' else None
 if state=='processing':p.handle_event(dict(event='transcription_progress',percent=42))
 p.ring_value=42 if state=='processing' else None;p.update_progress_values();QTest.qWait(50)
 assert p.progress_stage.property('taskState')==state
 w.grab().save(str(OUT/('transcription-'+state+'.png')))
for state,text in [('completed','Cenário visual — transcrição concluída'),('failed','Cenário visual — falha controlada'),('cancelled','Cenário visual — cancelado pelo usuário')]:
 colorize(p.audio,state);colorize(p.transcription,state);p.progress_stage=p.transcription
 p.audio.setRange(0,100);p.transcription.setRange(0,100);p.audio.setValue(100 if state=='completed' else 42);p.transcription.setValue(100 if state=='completed' else 42)
 p.ring_value=100 if state=='completed' else 42;p.status.setText(text);p.update_progress_values();QTest.qWait(50)
 w.grab().save(str(OUT/('transcription-'+state+'.png')))
assert p.transcription.value()==42
report=dict(passed=True,explicit_visual_fixtures=True,baseline=base,byte_identical_except_version=unchanged,colors=COLORS,screens=[x.name for x in OUT.glob('*.png')],progress_unmodified=True,network_or_ai_runs=0)
(OUT/'validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
q.active_id=None;w._closing=True;w.close();app.processEvents()
