"""Actual source UI over an existing result, read-only, with isolated settings."""
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
parser=argparse.ArgumentParser();parser.add_argument('--project',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
base=Path(args.output).resolve();base.mkdir(parents=True,exist_ok=True);path=Path(args.project).resolve();digest=hashlib.sha256(path.read_bytes()).hexdigest()
os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(base/'state'))
from PySide6.QtCore import QEventLoop,QTimer,QPoint
from PySide6.QtWidgets import QApplication,QCheckBox
from app.ui import Window,STYLE
from app.i18n import tr
from app import transcription_project as data
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);w=Window();w.show();w.navigate('transcribe');p=w.transcription_page
def settle(ms=70):
    loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec();app.processEvents()
report=dict(passed=False,scale=os.environ.get('QT_SCALE_FACTOR','1'),screens=[])
try:
    p.load_project(path);p.identify_speakers.setChecked(bool(p.project['options'].get('speakers')));p.include_timecodes.setChecked(bool(p.project['options'].get('timecodes')))
    source=p.project['source'];p.url.setText(source.get('url',''));p.metadata_event=dict(title=source.get('title',''),platform=source.get('platform','YouTube'),duration=p.project['document']['metadata'].get('duration'));p.render_metadata()
    unresolved=min((row for row in p.project['document']['segments'] if row.get('ambiguous') and row['id'] not in p.project['edits']['assignments']),key=lambda row:abs(row['start']-721.683))
    p.focus_identifiers([unresolved['id']]);p.advanced_fold.setChecked(True);p.review_player.set_rate(1.5)
    for language in ('pt_BR','en','es','de'):
        w.interface_language.setCurrentIndex(w.interface_language.findData(language));p.status.setText(tr('Resultado aberto sem reprocessamento.'))
        for width,height in ((1672,1040),(1100,800),(850,650)):
            w.resize(width,height);settle();p.update_layout_size();settle()
            # Preselect a real participant solely to show the explicit Apply
            # affordance. Never apply or save changes to the user's project.
            keys=data.active_speakers(p.project)
            if p.assignment_state:p.assignment_buttons[keys[0]].click()
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.review_scroller);settle()
            p.review_scroller.verticalScrollBar().setValue(0);settle(260)
            target=base/f'{language}-{width}-review.png';w.grab().save(str(target));report['screens'].append(str(target))
            p.review_scroller.verticalScrollBar().setValue(p.review_scroller.verticalScrollBar().maximum());settle()
            w.grab().save(str(base/f'{language}-{width}-review-details.png'))
            assert p.review_player.speed_button.width()==76 and p.review_player.speed_button.isVisibleTo(p.review_player) and not hasattr(p.review_player,'stop_button') and not hasattr(p,'full_range_button') and None not in p.assignment_buttons and p.selection_kind.isHidden() and not hasattr(p,'internal_button') and p.advanced_group.findChildren(QCheckBox)==[]
            assert p.input_panel.width()<=p.input_scroller.viewport().width()
            assert abs(p.review_player.context_options.buttons[0].width()-p.review_player.context_options.buttons[1].width())<=1
            assert 'border:1px solid #30465B' in p.revision_text.styleSheet()
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.input_scroller);settle();p.update_layout_size();settle()
            p.input_scroller.verticalScrollBar().setValue(0)
            target=base/f'{language}-{width}-settings.png';w.grab().save(str(target));report['screens'].append(str(target))
            if len(p.participant_fields) in (2,3,4) and p.participant_scroll.viewport().width()>=260:assert p.participant_columns==2
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.text_card);settle();w.grab().save(str(base/f'{language}-{width}-text.png'))
    p.review_player.populate_speeds();p.review_player.speed_menu.adjustSize();p.review_player.speed_menu.grab().save(str(base/'speed-menu.png'))
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    report['original_project_unchanged']=digest;report['passed']=True
finally:
    p.review_player.close_player();w._closing=True;w.close();app.processEvents();(base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='screens'}))
