import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication
from app.ui import Window
from app.partial_download import create

class PartialInterface(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'DOWNLOADER_DATA':self.temp.name});self.env.start()
  self.window=Window();self.window.auto_timer.stop();self.window.download_queue.user_paused=True
  self.window.url.setText('https://www.youtube.com/watch?v=owned');self.window.auto_timer.stop()
 def tearDown(self):
  self.window._closing=True;self.window.auto_timer.stop();self.window.store.db.close();self.window.deleteLater();self.app.processEvents();self.env.stop();self.temp.cleanup()
 def test_default_complete_and_unknown_duration_blocked(self):
  w=self.window;c=w.partial_controls;self.assertIsNone(c.selection());c.mode.setCurrentIndex(1)
  with self.assertRaises(ValueError):c.selection()
  w.catalog_url=w.url.text();w.catalog=dict(id='owned',duration=None)
  with self.assertRaises(ValueError):c.selection()
 def test_changed_url_and_independent_intervals(self):
  w=self.window;c=w.partial_controls;w.catalog_url=w.url.text();w.catalog=dict(id='owned',duration=100);c.mode.setCurrentIndex(1)
  c.start.setText('00:05');c.end.setText('00:10');a=c.selection();b=c.selection()
  self.assertEqual(a['start'],5);self.assertNotEqual(a['task_id'],b['task_id']);self.assertIn('00:00:05',c.duration.text())
  w.url.setText('https://www.youtube.com/watch?v=other');w.auto_timer.stop()
  self.assertEqual(c.selection()['source_url'],w.catalog_url)
 def test_history_repeat_restores_range_and_legacy_complete(self):
  w=self.window;c=w.partial_controls;clip=create(w.url.text(),'owned',100,'00:05','00:10')
  c.restore(dict(partial_json=json.dumps(dict(clip=clip,kind='audio',container='mp3',height=None))))
  self.assertEqual(c.mode.currentIndex(),1);self.assertEqual(c.start.text(),'00:00:05');self.assertEqual(c.end.text(),'00:00:10')
  c.restore({});self.assertEqual(c.mode.currentIndex(),0)
 @unittest.skipUnless(sys.platform=='darwin','r6: macOS candidate data folder')
 def test_experimental_state_isolated_by_default(self):
  from app.paths import data_dir
  with patch.dict(os.environ):
   os.environ.pop('DOWNLOADER_DATA',None)
   with patch('pathlib.Path.mkdir'):
    self.assertIn('Horizonte Downloader Candidates/v1.0.1-r6',str(data_dir()))
