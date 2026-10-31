import os,tempfile,threading,http.server,time,unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
from PySide6.QtCore import QBuffer,QIODevice
from app.thumbnails import ThumbnailLoader,SafeRedirect
from urllib.request import Request
class ThumbnailRevision(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'DOWNLOADER_DATA':self.temp.name});self.env.start();self.loader=ThumbnailLoader();self.requests=0
  image=QImage(40,24,QImage.Format.Format_RGB32);image.fill(0x009966);buffer=QBuffer();buffer.open(QIODevice.OpenModeFlag.WriteOnly);image.save(buffer,'PNG');self.png=bytes(buffer.data());owner=self
  class Handler(http.server.BaseHTTPRequestHandler):
   def log_message(self,*a):pass
   def do_GET(self):
    owner.requests+=1;self.send_response(200)
    if self.path=='/large':self.send_header('Content-Length',str(owner.loader.MAX_BYTES+1));self.end_headers();return
    self.end_headers();self.wfile.write(owner.png if self.path=='/image' else b'not an image')
  self.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=self.server.serve_forever,daemon=True).start();self.base=f'http://127.0.0.1:{self.server.server_port}'
 def tearDown(self):self.loader.close();self.server.shutdown();self.server.server_close();self.env.stop();self.temp.cleanup()
 def wait(self,values,count):
  deadline=time.monotonic()+5
  while len(values)<count and time.monotonic()<deadline:self.app.processEvents();time.sleep(.01)
  self.assertEqual(len(values),count)
 def test_deduplicate_shared_consumers_and_persistent_cache(self):
  url=self.base+'/image';values=[];self.loader.load(url,values.append);self.loader.load(url,values.append);self.wait(values,2)
  self.assertEqual(self.requests,1);self.assertTrue(all(not x.isNull() for x in values));self.assertTrue(self.loader.cache_path(url).is_file())
  second=ThumbnailLoader();cached=[];second.load(url,cached.append);self.assertEqual(len(cached),1);self.assertFalse(cached[0].isNull());self.assertEqual(self.requests,1);second.close()
 def test_no_image_fallback_and_failed_request_backoff(self):
  values=[];url=self.base+'/missing';self.loader.load(url,values.append);self.wait(values,1);self.assertTrue(values[0].isNull());self.loader.load(url,values.append);self.assertEqual(self.requests,1)
 def test_oversized_image_is_not_cached(self):
  values=[];url=self.base+'/large';self.loader.load(url,values.append);self.wait(values,1);self.assertTrue(values[0].isNull());self.assertFalse(self.loader.cache_path(url).exists())
 def test_invalid_addresses_never_requested(self):
  for url in ('https://[invalid','file:///etc/passwd','https://user:password@example.org/x',''):
   values=[];self.loader.load(url,values.append);self.assertTrue(values[0].isNull())
  self.assertEqual(self.requests,0)
 def test_redirect_downgrade_refused(self):
  with self.assertRaises(ValueError):SafeRedirect().redirect_request(Request('https://example.org/x'),None,302,'redirect',{},'http://example.org/image')
