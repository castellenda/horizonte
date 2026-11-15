import copy,os,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication,QStyleOptionComboBox,QStyle
from app.ui import Window
from app.catalog import summarize
from app.analyzed_card import configuration
from app.theme import STYLE
from PySide6.QtTest import QTest

def catalog():
 return summarize(dict(id='owned',title='Owned test',duration=100,formats=[dict(format_id='720',url='https://example.org/v',ext='mp4',height=720,fps=30,vcodec='avc1',acodec='mp4a'),dict(format_id='360',url='https://example.org/v',ext='mp4',height=360,vcodec='avc1',acodec='mp4a'),dict(format_id='aac',url='https://example.org/a',ext='m4a',vcodec='none',acodec='aac',abr=128)]))
class CardRevision(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'DOWNLOADER_DATA':self.temp.name});self.env.start();self.w=Window();self.w.download_queue.user_paused=True;self.w.download_queue.auto_run=False
  self.url='https://www.youtube.com/watch?v=owned';self.w.url.setText(self.url);self.w.auto_timer.stop();self.w.catalog=catalog();self.w.catalog_url=self.url;self.w.rebuild_qualities();self.w.update_preview();self.w.card_controller.refresh()
 def tearDown(self):
  self.w.thumbnails.close();self.w.auto_timer.stop();self.w._closing=True;self.w.store.db.close();self.w.deleteLater();self.app.processEvents();self.env.stop();self.temp.cleanup()
 def add(self):self.w.download_queue.add_analyzed();return self.w.download_queue.model.items[-1]
 def partial(self):
  self.w.partial_controls.mode.setCurrentIndex(1);self.w.partial_controls.start.setText('00:05');self.w.partial_controls.end.setText('00:10')
 def test_accepted_only_after_persistence_and_preserves_card(self):
  self.partial();w=self.w;c=w.catalog;item=self.add()
  self.assertIs(w.catalog,c);self.assertEqual(w.catalog_url,self.url);self.assertEqual(w.url.text(),'');  # r5 (decisão 01/11): link sai do campo; a ficha fica
  self.assertEqual(w.enqueue_button.text(),'Adicionado à fila');self.assertFalse(w.enqueue_button.isEnabled());self.assertEqual(item['job']['clip']['start'],5)
 def test_repeated_click_does_not_duplicate(self):
  self.add();self.w.download_queue.add_analyzed();self.assertEqual(len(self.w.download_queue.model.items),1)
 def test_start_end_edits_and_return_to_accepted(self):
  self.partial();self.add();w=self.w
  for control,value,original in [(w.partial_controls.start,'00:06','00:05'),(w.partial_controls.end,'00:11','00:10')]:
   control.setText(value);self.assertTrue(w.enqueue_button.isEnabled());control.setText(original);self.assertEqual(w.enqueue_button.text(),'Adicionado à fila')
 def test_preferences_change_configuration(self):
  w=self.w;self.add();previous=configuration(w.card_controller.job())
  for widget,value in ((w.quality,360),(w.container,'mkv')):
   widget.setCurrentIndex(widget.findData(value));self.assertTrue(w.enqueue_button.isEnabled());self.assertNotEqual(configuration(w.card_controller.job()),previous)
  w.destination.setText(str(Path(self.temp.name)/'other'));self.assertTrue(w.enqueue_button.isEnabled());self.assertIn('other',w.destination_button.toolTip())
 def test_invalid_ranges_disabled(self):
  self.partial();w=self.w
  for text in ('00:00','01:41','bad'):
   w.partial_controls.end.setText(text);self.assertFalse(w.enqueue_button.isEnabled())
 def test_queue_write_failure_never_confirms(self):
  with patch.object(self.w.download_queue.model,'add',side_effect=OSError('owned disk failure')):self.w.download_queue.add_analyzed()
  self.assertEqual(len(self.w.download_queue.model.items),0);self.assertEqual(self.w.enqueue_button.text(),'Adicionar à fila');self.assertTrue(self.w.enqueue_button.isEnabled())
 def test_failed_cancelled_tasks_can_be_repeated(self):
  for state in ('failed','cancelled'):
   item=self.add();self.w.download_queue.model.update(item['id'],status=state);self.w.download_queue.refresh();self.assertTrue(self.w.enqueue_button.isEnabled())
 def test_two_ranges_independent_without_reanalysis(self):
  self.partial();first=copy.deepcopy(self.add());self.w.partial_controls.start.setText('00:10');self.w.partial_controls.end.setText('00:15');second=self.add()
  self.assertNotEqual(first['job']['clip']['task_id'],second['job']['clip']['task_id']);self.assertEqual(first['job']['clip']['start'],5);self.assertEqual(second['job']['clip']['start'],10)
 def test_new_input_keeps_old_card_task_identity(self):
  self.partial();self.w.url.setText('https://www.youtube.com/watch?v=new');self.w.auto_timer.stop();item=self.add()
  self.assertEqual(item['url'],self.url);self.assertEqual(self.w.url.text(),'');self.assertEqual(self.w.catalog['id'],'owned')
 def test_upper_new_url_downloads_complete_even_in_partial_mode(self):
  self.partial();w=self.w;w.url.setText('https://www.youtube.com/watch?v=new');w.auto_timer.stop();w.download_queue.add_current();item=w.download_queue.model.items[-1]
  self.assertEqual(item['url'],'https://www.youtube.com/watch?v=new');self.assertEqual(w.url.text(),'');self.assertEqual(item['job']['action'],'queued_download');self.assertNotIn('clip',item['job']);self.assertEqual(w.catalog['id'],'owned')
 def test_upper_analyzed_link_is_reanalysis_only(self):
  with patch.object(self.w,'analyze') as analyze:self.w.download_queue.add_current();analyze.assert_called_once()
  self.assertEqual(len(self.w.download_queue.model.items),0)
 def test_new_analysis_failure_keeps_previous_card(self):
  w=self.w;w.url.setText('https://www.youtube.com/watch?v=new');w.auto_timer.stop();w.pending_url=w.url.text();w.analysis_revision=w.url_revision;w.active_job={'action':'analyze'}
  w.handle_event(dict(event='error',message='owned error'));self.assertEqual(w.catalog['id'],'owned');self.assertEqual(w.catalog_url,self.url)
 def test_successful_new_analysis_replaces_card(self):
  w=self.w;w.url.setText('https://www.youtube.com/watch?v=new');w.auto_timer.stop();w.pending_url=w.url.text();w.analysis_revision=w.url_revision;w.active_job={'action':'analyze'}
  new=catalog();new['id']='new';w.handle_event(dict(event='catalog',catalog=new));self.assertEqual(w.catalog['id'],'new');self.assertEqual(w.catalog_url,w.url.text())
 def test_fingerprint_ignores_uuid_but_captures_interval(self):
  self.partial();job=self.w.card_controller.job();other=copy.deepcopy(job);other['clip']['task_id']='f'*32;self.assertEqual(configuration(job),configuration(other));other['clip']['end']=11;self.assertNotEqual(configuration(job),configuration(other))
 def test_advanced_hidden_and_buttons_not_duplicated(self):
  w=self.w;w.sync_operation_view();self.assertTrue(w.advanced.toggle.isHidden());self.assertEqual(w.add_url_button.text(),'Analisar novamente');self.assertTrue(w.analyze_button.isHidden());self.assertTrue(w.preview_card.isAncestorOf(w.enqueue_button))  # v1.0.4 (card v2): primary action at the end of the options row
 def test_all_four_controls_same_height_and_order(self):
  w=self.w;self.app.setStyleSheet(STYLE);w.show();self.app.processEvents()
  controls=(w.kind_segments,w.partial_segments,w.quality,w.container,w.destination_button)  # v1.0.4 order (Vídeo/Áudio and Completo/Trecho are side-by-side buttons): Vídeo/Áudio, Completo/Trecho, resolução, formato, destino
  for size in ((850,700),(1180,850),(1550,950)):
   w.resize(*size);QTest.qWait(80);self.app.processEvents();ys=[x.mapTo(w,x.rect().topLeft()).y() for x in controls];xs=[x.mapTo(w,x.rect().topLeft()).x() for x in controls]
   self.assertLessEqual(max(ys)-min(ys),2);self.assertEqual(xs,sorted(xs));self.assertEqual({x.height() for x in controls},{28})  # r3 control height
   self.assertLessEqual(w.destination_button.mapTo(w,w.destination_button.rect().topRight()).x(),w.width())
   self.assertLessEqual(w.enqueue_button.mapTo(w,w.enqueue_button.rect().topRight()).x(),w.width())
   for combo in (w.quality,w.container):
    option=QStyleOptionComboBox();combo.initStyleOption(option)
    rect=combo.style().subControlRect(QStyle.ComplexControl.CC_ComboBox,option,QStyle.SubControl.SC_ComboBoxEditField,combo)
    available=rect.width()-(option.iconSize.width()+4 if not option.currentIcon.isNull() else 0)
    self.assertLessEqual(combo.fontMetrics().horizontalAdvance(combo.currentText()),available)

 def test_analyzed_playlist_keeps_upper_enqueue_action(self):
  w=self.w;url='https://www.youtube.com/playlist?list=owned';w.url.setText(url);w.auto_timer.stop()
  playlist=dict(url=url,title='Owned playlist',count=1,items=[dict(index=1,id='owned',url=self.url,title='Owned',available=True)])
  w.show_playlist(playlist);w.update_preview();w.card_controller.refresh();self.assertEqual(w.add_url_button.text(),'Adicionar à fila');self.assertFalse(w.partial_controls.mode.isEnabled())
  w.download_queue.add_current();item=w.download_queue.model.items[-1]
  self.assertEqual(item['job']['action'],'playlist_download');self.assertEqual(item['job']['selected'],[1]);self.assertNotIn('clip',item['job'])
 def test_batch_keeps_conventional_full_downloads(self):
  self.partial();w=self.w;w.download_queue.input.setPlainText('https://example.org/a\nhttps://example.org/b');w.download_queue.add_links()
  self.assertEqual(len(w.download_queue.model.items),2);self.assertTrue(all(not x['job'].get('clip') for x in w.download_queue.model.items))
