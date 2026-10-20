"""Actual Qt source UI; fixture checks followed by a read-only saved result."""
import argparse,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--project',required=True);args=parser.parse_args()
base=Path(args.output).resolve();base.mkdir(parents=True,exist_ok=True)
os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(base/'state'))
from PySide6.QtCore import QEventLoop,QTimer
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
from app import transcription_project as data
from app.review_check_0982 import usability_checks
from test_review_096 import aligned
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);w=Window();w.show();w.navigate('transcribe');p=w.transcription_page
def settle():
    loop=QEventLoop();QTimer.singleShot(70,loop.quit);loop.exec();app.processEvents()
report=dict(passed=False,scale=os.environ.get('QT_SCALE_FACTOR','1'))
try:
    fixture=base/'fixture.json';data.save(aligned(),fixture);p.load_project(fixture)
    usability_checks(w,p,base,report,settle)
    p.load_project(args.project);p.search_text.setText('filme');p.advanced_fold.setChecked(True)
    w.interface_language.setCurrentIndex(w.interface_language.findData('pt_BR'))
    p.metadata_event=dict(title=p.project['source'].get('title',''),platform='YouTube',duration=p.project['document']['metadata'].get('duration'));p.render_metadata()
    for width,height in ((1672,1000),(1100,800),(850,650)):
        w.resize(width,height);settle();p.update_layout_size();settle()
        if p.tabbed:p.compact_tabs.setCurrentWidget(p.text_card);settle()
        w.grab().save(str(base/f'actual-{width}.png'))
        if p.tabbed:
            p.compact_tabs.setCurrentWidget(p.input_scroller);settle();p.update_layout_size();settle();w.grab().save(str(base/f'actual-{width}-participants.png'))
    report['passed']=True
finally:
    p.review_player.close_player();w._closing=True;w.close();app.processEvents();(base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
