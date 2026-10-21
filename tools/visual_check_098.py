"""Source-only Qt captures with isolated state; never downloads or runs a model."""
import argparse,json,os,sys,time
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
parser=argparse.ArgumentParser()
parser.add_argument('--output',required=True)
parser.add_argument('--project')
parser.add_argument('--verify',action='store_true')
args=parser.parse_args()
base=Path(args.output).resolve();base.mkdir(parents=True,exist_ok=True)
os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(base/'state'))
from PySide6.QtCore import QEventLoop,QTimer
from PySide6.QtWidgets import QApplication,QSizePolicy
from app.ui import Window,STYLE
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
w=Window();w.show();w.navigate('transcribe');p=w.transcription_page
def settle(ms=80):
    loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec();app.processEvents()
report=dict(screens=[],scale=os.environ.get('QT_SCALE_FACTOR','1'),passed=False)
try:
    if args.project:
        p.load_project(Path(args.project))
        source=p.project['source']
        if source.get('url'):p.url.setText(source['url'])
        p.metadata_event=dict(title=source.get('title',''),platform=source.get('platform',''),duration=p.project['document']['metadata'].get('duration'))
        p.render_metadata()
        # Select the reported saved interval through the real text controls.
        from PySide6.QtGui import QTextCursor
        rows={r['id']:r for r in p.project['document']['segments']}
        span=next((s for s in p.review_spans if rows[s['id']]['start']==102.361),None)
        if span:
            cursor=p.preview.textCursor();cursor.setPosition(span['start']);p.preview.setTextCursor(cursor);p.preview.ensureCursorVisible()
        p.status.setText('Resultado aberto sem reprocessamento.')
    for width,height in ((1672,1000),(1100,800),(850,650)):
        w.resize(width,height);settle();p.update_layout_size();settle()
        if p.tabbed:p.compact_tabs.setCurrentIndex(0 if p.project else 2);settle()
        for expanded in (False,True):
            p.advanced_fold.setChecked(expanded);settle();p.update_layout_size();settle()
            suffix='expanded' if expanded else 'collapsed'
            target=base/f'{width}-{suffix}.png';w.grab().save(str(target));report['screens'].append(str(target))
            if args.verify:
                assert all(c.height()>=32 for c in (p.language,p.device,p.output,p.destination))
                buttons=(p.open_result_button,p.save_result_button,p.export_result_button)
                assert len({b.height() for b in buttons})==1 and max(b.width() for b in buttons)-min(b.width() for b in buttons)<=1
                assert p.review_player.play_button.height()==p.review_player.speed_button.height()
                assert abs(p.review_player.context_options.buttons[0].width()-p.review_player.context_options.buttons[1].width())<=1
                assert not hasattr(p.review_player,'frame_button')
                assert not p.expected_speakers.isEditable()
                assert p.expected_speakers.width()>=110
                assert all(not control.isHidden() and control.width()>50 for control in p.source.buttons)
        if p.tabbed:
            for index in (1,2):
                p.compact_tabs.setCurrentIndex(index);settle();p.update_layout_size();settle()
                target=base/f'{width}-tab-{index}.png';w.grab().save(str(target));report['screens'].append(str(target))
    if args.verify:
        # Repeated resizing and folding must not leave stale fixed heights.
        for width in range(850,1673,47):
            w.resize(width,800);p.advanced_fold.setChecked(width%2==0);settle(5)
            assert min(p.language.height(),p.device.height(),p.output.height())>=32
        for value in (0,1,2,4):
            p.expected_speakers.setValue(value)
            assert p.advanced_settings()['speakers_expected']==value
        # A splitter may reduce/reopen review without replacing document/widgets.
        w.resize(1100,800);settle();p.results_row.setSizes([700,0]);settle()
        assert p.results_row.sizes()[1]==0
        p.results_row.setSizes([500,190]);settle()
        assert p.results_row.sizes()[1]>0
    report['source_buttons']=[dict(text=b.text(),visible=b.isVisibleTo(p.input_panel),geometry=b.geometry().getRect()) for b in p.source.buttons]
    report['passed']=True
finally:
    p.review_player.close_player();w.close();app.processEvents()
    (base/'visual.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
