"""Compare the real frozen GUI with source at each language and DPI scale."""
import json,os,sqlite3,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QPA_FONTDIR']='C:/Windows/Fonts'
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
from app.ui import Window,STYLE
from app.i18n import LANGUAGES
scale=os.environ.get('QT_SCALE_FACTOR','1')
base=ROOT/'data/frozen-ui-v081-r2'/scale;base.mkdir(parents=True,exist_ok=True)
captures=ROOT/'qa/0.8.1-r2/frozen-ui';captures.mkdir(parents=True,exist_ok=True)
exe=ROOT/'dist/HorizonteDownloader-0.8.1-r2/HorizonteDownloader-0.8.1.exe'
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);rows=[]
for language,_ in LANGUAGES:
    state=base/language;state.mkdir(exist_ok=True)
    with sqlite3.connect(state/'downloads.sqlite3') as db:
        db.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY,value TEXT NOT NULL)')
        for key,value in [('interface_language',language),('destination',str(base/'exports')),('transcription_destination',str(base/'exports'))]:db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(key,value))
    os.environ['DOWNLOADER_DATA']=str(state)
    window=Window();window.resize(1448,1048);window.navigate('transcribe');window.show();app.processEvents()
    expected=window.grab().toImage();window.close();app.processEvents()
    capture=captures/f'{language}-{scale}.png'
    env=dict(os.environ,PATH='C:/Windows/System32')
    env.pop('PYTHONHOME',None);env.pop('PYTHONPATH',None)
    result=subprocess.run([str(exe),'--transcription-check',str(capture)],env=env,capture_output=True,timeout=60)
    assert result.returncode==0,(result.returncode,result.stdout,result.stderr)
    actual=QImage(str(capture));fmt=QImage.Format.Format_RGBA8888
    # Full form + all menu rows; lower scrolling changes can depend on one
    # extra native layout event, so compare the complete top 800 logical pixels.
    width,height=actual.width(),round(800*float(scale))
    assert actual.copy(0,0,width,height).convertToFormat(fmt)==expected.copy(0,0,width,height).convertToFormat(fmt),(language,scale)
    info=json.loads(capture.with_suffix('.json').read_text(encoding='utf-8'))
    assert info['page']==4 and info['saved_destination']==str(base/'exports')
    # Check the central download composition in the actual frozen GUI too.
    window=Window();window.resize(1448,1048);window.show();app.processEvents()
    download_expected=window.grab().toImage();window.close();app.processEvents()
    download_capture=captures/f'{language}-{scale}-download.png'
    result=subprocess.run([str(exe),'--self-check',str(download_capture)],env=env,capture_output=True,timeout=60)
    assert result.returncode==0,(result.returncode,result.stderr)
    actual_download=QImage(str(download_capture))
    assert actual_download.convertToFormat(fmt)==download_expected.convertToFormat(fmt),(language,scale,'download')
    rows.append(dict(language=language,scale=scale,source_pixels_match_frozen=True,download_pixels_match_frozen=True,isolated_path=True,preference_loaded=True,capture=str(capture)))
report=dict(passed=True,results=rows,qt_scale_emulation=True)
(captures/f'report-{scale}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=True))
