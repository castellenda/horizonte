"""Populated queue layout and external-title localization boundaries, without network."""
import json,os,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QPA_FONTDIR']='C:/Windows/Fonts'
os.environ['DOWNLOADER_DATA']=str(ROOT/'data/v081-r2-queue-ui'/uuid.uuid4().hex)
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from app.ui import Window,STYLE
from app.i18n import LANGUAGES
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
w=Window();w.show();q=w.download_queue;q.user_paused=True
q.model.add(['https://example.invalid/a'],dict(q.policy()),title='Configurações')
q.model.update(q.model.items[0]['id'],status='completed')
q.model.add(['https://example.invalid/b'],dict(q.policy()),title='Sobre')
identity=q.model.add(['https://example.invalid/active'],dict(q.policy()),title='Entrevista — Episódio 12')[0]
q.model.update(identity,status='running',percent=63);q.active_id=identity;q.auto_run=True
q.refresh();rows=[]
scale=os.environ.get('QT_SCALE_FACTOR','1')
target=ROOT/'qa/0.8.1-r2/queue-ui';target.mkdir(parents=True,exist_ok=True)
for language,_ in LANGUAGES:
    w.interface_language.setCurrentIndex(w.interface_language.findData(language));app.processEvents()
    for width,height in ((1366,768),(1100,800),(850,480)):
        w.resize(width,height);w.navigate('download');app.processEvents()
        w.download_scroll.ensureWidgetVisible(q);app.processEvents()
        assert (w.width(),w.height())==(width,height),(language,width,w.width())
        assert [q.table.item(i,0).text() for i in range(2)]==['Configurações','Sobre']
        for button in (q.toggle_button,q.clear_button):
            assert button.width()>=button.fontMetrics().horizontalAdvance(button.text())+16,(language,width,button.text(),button.width())
        assert q.table.horizontalScrollBar().maximum()==0
        w.navigate('transcribe');page=w.transcription_page;app.processEvents()
        QTest.mouseClick(page.source.buttons[1],Qt.MouseButton.LeftButton);app.processEvents()
        assert page.local_file.isVisible() and not page.url.isVisible()
        QTest.mouseClick(page.source.buttons[0],Qt.MouseButton.LeftButton);app.processEvents()
        assert page.url.isVisible() and not page.local_file.isVisible()
        assert page.source.height()<=44 and not page.input_label.isVisible()
        for button in page.source.buttons:
            assert button.width()>=button.fontMetrics().horizontalAdvance(button.text())+40
        w.navigate('settings');app.processEvents()
        assert w.interface_language.width()==260 and w.settings_card.width()>260
        rows.append(dict(language=language,size=[width,height],passed=True))
        if language in ('pt_BR','de') and width in (1366,850):
            w.navigate('download');w.download_scroll.ensureWidgetVisible(q);app.processEvents()
            w.grab().save(str(target/f'{language}-{scale}-{width}.png'))
w.close()
report=dict(passed=True,scale=scale,qt_dpi_emulation=True,cases=rows,external_titles_preserved=True,source_buttons_clicked=True)
(target/f'report-{scale}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(dict(passed=True,scale=scale,cases=len(rows))))
