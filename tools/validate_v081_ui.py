"""Real Qt navigation, live languages, clipping and DPI layout checks."""
import json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM','offscreen');os.environ['QT_QPA_FONTDIR']='C:/Windows/Fonts'
scale=os.environ.get('QT_SCALE_FACTOR','1')
os.environ['DOWNLOADER_DATA']=str(ROOT/'data/v081-r2-ui'/scale)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QLabel,QStyle,QStyleOptionComboBox
from app.ui import Window,STYLE
from app.i18n import LANGUAGES,CATALOG,locale
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
window=Window();window.show();app.processEvents()
target=ROOT/'qa/0.8.1-r2/ui';target.mkdir(parents=True,exist_ok=True)
results=[];failures=[]
for language,_ in LANGUAGES:
    window.interface_language.setCurrentIndex(window.interface_language.findData(language));app.processEvents()
    assert locale()==language and window.store.get('interface_language','pt_BR')==language
    assert window.windowTitle()=='Horizonte Downloader 0.8.1'
    for width,height in ((1366,768),(1100,800),(850,480)):
        window.resize(width,height);app.processEvents();app.processEvents()
        case=dict(language=language,size=[width,height],actual_size=[window.width(),window.height()],menus=[])
        if window.width()!=width or window.height()!=height:failures.append(dict(case=case,error='Window grew beyond requested size'))
        for name,index in (('download',0),('transcribe',4),('history',1),('settings',2),('about',3)):
            button=window.nav_buttons[name];QTest.mouseClick(button,Qt.MouseButton.LeftButton);app.processEvents()
            assert window.pages.currentIndex()==index
            icon_rect,text_rect=button.content_rects();needed=button.fontMetrics().horizontalAdvance(button.text())
            if needed>text_rect.width():failures.append(dict(language=language,size=[width,height],menu=name,text=button.text(),needed=needed,available=text_rect.width()))
            assert icon_rect.center().y()==button.height()/2
            case['menus'].append(dict(name=name,text=button.text(),needed=needed,available=text_rect.width()))
        window.navigate('transcribe');app.processEvents()
        page=window.transcription_page
        for combo in (page.language,page.device,page.output):
            option=QStyleOptionComboBox();combo.initStyleOption(option)
            rectangle=combo.style().subControlRect(QStyle.ComplexControl.CC_ComboBox,option,QStyle.SubControl.SC_ComboBoxEditField,combo)
            needed=combo.fontMetrics().horizontalAdvance(combo.currentText())
            if needed>rectangle.width():failures.append(dict(language=language,size=[width,height],combo=combo.currentText(),needed=needed,available=rectangle.width()))
        assert page.start_button.icon().cacheKey()!=0
        assert page.folder_button.height()<=36
        assert page.details_button.width()<page.operation.width()/2
        assert window.other_options.isHidden()
        window.navigate('download');window.download_scroll.verticalScrollBar().setValue(0);app.processEvents()
        if width>=1100:
            origin=window.download_queue.mapTo(window.download_scroll.viewport(),window.download_queue.rect().topLeft())
            assert origin.y()+75<window.download_scroll.viewport().height(), 'Queue below notebook viewport'
        window.navigate('transcribe');app.processEvents()
        assert page.source.height()<=44 and page.source.width()<page.viewport().width()-80
        assert window.interface_language.width()<=280 and window.interface_language.width()<window.settings_card.width()
        assert not page.input_label.isVisible()
        assert page.source.count()==2 and page.source.itemData(0)=='url' and page.source.itemData(1)=='local'
        page.source.setCurrentIndex(1);app.processEvents();assert page.local_file.isVisible() and not page.url.isVisible()
        page.source.setCurrentIndex(0);app.processEvents();assert page.url.isVisible() and not page.local_file.isVisible()
        assert not any('Vídeos mais perto' in label.text() for label in window.findChildren(QLabel))
        # Rightmost pixel column belongs to the sidebar divider at every height.
        image=window.sidebar.grab().toImage();x=image.width()-1
        # At 125% a logical border falls between physical pixels. Verify that
        # the divider is uniform down the full column, including over the art.
        reference=image.pixelColor(x,min(20,image.height()-1))
        if any(image.pixelColor(x,y)!=reference for y in range(image.height())):
            failures.append(dict(language=language,size=[width,height],error='Decoration overlaps the divider'))
        if width==850:window.grab().save(str(target/f'{language}-{scale}-minimum.png'))
        results.append(case)
    window.resize(1448,1048);window.navigate('settings');app.processEvents()
    window.grab().save(str(target/f'{language}-{scale}-settings.png'))
    window.navigate('about');app.processEvents()
    window.grab().save(str(target/f'{language}-{scale}-about.png'))
    if language!='pt_BR':
        # Descriptive paragraphs are translated as well as navigation labels.
        assert not any('Downloads de vídeo e áudio' in label.text() for label in window.about_page.findChildren(QLabel))
    # External content must never be translated along with the controls.
    window.transcription_page.metadata_event=dict(title='Configurações — Vídeo',platform='Arquivo local',duration=25)
    window.transcription_page.render_metadata()
    assert 'Configurações — Vídeo' in window.transcription_page.metadata.text()
window.showMaximized();app.processEvents();assert window.isMaximized()
window.showNormal();app.processEvents();window.close()
# Reopen after a language change; the same database must restore the preference.
reopened=Window();assert locale()=='de';assert reopened.interface_language.currentData()=='de';reopened.close()
report=dict(scale=scale,qt_dpi_emulation=True,results=results,failures=failures,passed=not failures,languages=4,navigation_pages=5,language_persisted_after_reopen=True,maximized_state_tested=True)
(target/f'report-{scale}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(scale=scale,passed=not failures,failures=failures),ensure_ascii=False))
if failures:raise SystemExit(1)
