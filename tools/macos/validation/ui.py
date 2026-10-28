from pathlib import Path
import os,sys,json,time,traceback
R=Path('/Users/castellen/Developer/Horizonte-Downloader');S=Path(sys._MEIPASS);B=R/'logs/macos-v1-tests/ui';B.mkdir(exist_ok=True)
os.environ['DOWNLOADER_DATA']=str(B/'state');sys.path.insert(0,str(S))
from PySide6.QtWidgets import QApplication,QStyle,QStyleOptionComboBox
from PySide6.QtCore import Qt
from app.ui import Window,STYLE
from app.i18n import tr
a=QApplication([]);a.setStyle('Fusion');a.setStyleSheet(STYLE);w=Window();w.show();w.navigate('transcribe');p=w.transcription_page
def settle():
 end=time.monotonic()+.16
 while time.monotonic()<end:a.processEvents();time.sleep(.005)
report={'layouts':[]}
try:
 for language in ['pt_BR','en','es','de']:
  w.interface_language.setCurrentIndex(w.interface_language.findData(language));w.change_interface_language();settle()
  assert [p.device.itemData(i) for i in range(p.device.count())]==['auto','mlx','cpu']
  assert 'NVIDIA' not in ' '.join(p.device.itemText(i) for i in range(p.device.count()))
  for width,height in [(850,600),(1100,750),(1448,900)]:
   w.resize(width,height);w.navigate('transcribe');settle()
   if not p.device.isVisible():p.compact_tabs.setCurrentIndex(2);settle()
   p.destination.setText('/Users/castellen/Downloads/Horizonte Downloader/Transcrições em português/Validação Apple Silicon')
   settle();option=QStyleOptionComboBox();p.device.initStyleOption(option)
   rect=p.device.style().subControlRect(QStyle.ComplexControl.CC_ComboBox,option,QStyle.SubControl.SC_ComboBoxEditField,p.device)
   needed=max(p.device.fontMetrics().horizontalAdvance(p.device.itemText(i)) for i in range(p.device.count()))+4
   assert rect.width()>=needed,(language,width,rect.width(),needed)
   assert p.destination_path.isVisible() and p.destination_path.text()==p.destination.text()
   assert p.destination.width()>200,(language,width,p.destination.width())
   assert p.destination_path.height()>=p.destination_path.heightForWidth(p.destination_path.width()),(p.destination_path.height(),p.destination_path.heightForWidth(p.destination_path.width()))
   assert w.grab().save(str(B/(language+'-'+str(width)+'.png')))
   report['layouts'].append({'language':language,'window':[width,height],'processing_width':rect.width(),'text_width_required':needed,'destination_width':p.destination.width(),'path_label_height':p.destination_path.height()})
  p.device.showPopup();settle();view=p.device.view()
  assert view.viewport().width()>=needed
  view.window().grab().save(str(B/(language+'-popup.png')));p.device.hidePopup();settle()
 report['ok']=True
except Exception:report['ok']=False;report['error']=traceback.format_exc();print(report['error'],flush=True)
finally:
 w._closing=True;w.close();a.processEvents();w.thumbnails.close()
 (B/'results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
sys.exit(0 if report.get('ok') else 1)
