"""Drive the real local-file page, QProcess, live language switch and preview."""
import argparse,hashlib,json,os,sys,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QPA_FONTDIR']='C:/Windows/Fonts'
from PySide6.QtCore import Qt,QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QFileDialog
from app.ui import Window,STYLE
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--frozen',type=Path);args=parser.parse_args()
    base=ROOT/'data'/('v081-r2-local-ui-frozen' if args.frozen else 'v081-r2-local-ui-source');base.mkdir(exist_ok=True)
    os.environ['DOWNLOADER_DATA']=str(base/('state-'+str(time.time_ns())))
    source=sorted((ROOT/'data/v07-local').glob('*/fixtures/*.wav'))[-1]
    # Prefer the short clean fixture rather than the repeated long audio.
    source=next(p for p in sorted((ROOT/'data/v07-local').glob('*/fixtures/*.wav'),reverse=True) if p.name.startswith('Podcast'))
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    window=Window();window.resize(1100,800);window.show();window.navigate('transcribe');page=window.transcription_page
    page.destination.setText(str(base/'exports'));page.language.setCurrentIndex(1);page.source.setCurrentIndex(1)
    ticks=[];timer=QTimer();timer.setInterval(20);timer.timeout.connect(lambda:ticks.append(time.monotonic()));timer.start()
    def start(callback):
        if args.frozen:
            with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(args.frozen)):callback()
        else:callback()
    def wait():
        end=time.monotonic()+120
        while page.busy() and time.monotonic()<end:app.processEvents();time.sleep(.01)
        if page.busy():page.cancel();raise TimeoutError('Local UI process timed out')
        for _ in range(5):app.processEvents()
    try:
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(source),'')):
            start(lambda:QTest.mouseClick(page.choose_file_button,Qt.MouseButton.LeftButton));wait()
        assert page.local_file.text()==source.name and page.metadata_event['duration']>=24
        assert page.metadata_event['platform']=='Arquivo local'
        assert page.status.text().startswith('Arquivo analisado')
        start(lambda:QTest.mouseClick(page.start_button,Qt.MouseButton.LeftButton))
        assert page.busy() and not page.source.isEnabled() and not page.choose_file_button.isEnabled()
        window.interface_language.setCurrentIndex(window.interface_language.findData('de'));app.processEvents()
        window.navigate('history');window.navigate('transcribe');assert page.busy()
        wait();assert page.paths and len(page.preview.toPlainText())>100
        assert 'erfolgreich' in page.status.text()
        assert source.name.split('.')[0] in page.metadata.text()
        page.copy_button.click();assert app.clipboard().text()==page.preview.toPlainText()
        with patch('app.transcription_view.QDesktopServices.openUrl',return_value=True) as opened:
            page.open_folder();assert opened.called
        assert len(ticks)>10 and digest==hashlib.sha256(source.read_bytes()).hexdigest()
        qa=ROOT/'qa/0.8.1-r2';qa.mkdir(exist_ok=True)
        capture=qa/('local-ui-frozen.png' if args.frozen else 'local-ui-source.png');window.grab().save(str(capture))
        report=dict(passed=True,frozen_worker=bool(args.frozen),native_dialog_function_called_with_mock_selection=True,local_file_analyzed=True,actual_transcription_completed=True,language_changed_during_operation=True,navigation_kept_worker_running=True,source_preserved=True,heartbeat_count=len(ticks),preview_copied=True,folder_action_dispatched=True,capture=str(capture),paths=page.paths)
        (base/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True))
    finally:
        timer.stop()
        if page.busy():page.cancel();wait()
        window.close()
if __name__=='__main__':main()
