import http.server
import os
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtCore import QByteArray,QBuffer,QIODevice
from PySide6.QtGui import QColor,QImage
from PySide6.QtWidgets import QApplication
from app.thumbnails import ThumbnailLoader


class Thumbnails(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        image=QImage(32,20,QImage.Format.Format_RGB32); image.fill(QColor('#62e9ad'))
        data=QByteArray(); buffer=QBuffer(data); buffer.open(QIODevice.OpenModeFlag.WriteOnly); image.save(buffer,'PNG')
        png=bytes(data); cls.requests=[]
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self):
                cls.requests.append(self.path)
                try:
                    if self.path=='/missing': self.send_error(404); return
                    self.send_response(200); self.send_header('Content-Type','image/png'); self.end_headers()
                    if self.path=='/slow':
                        self.wfile.write(b'X'); self.wfile.flush(); time.sleep(6); return
                    if self.path=='/large':
                        for _ in range(80): self.wfile.write(b'X'*65536); self.wfile.flush()
                    else: self.wfile.write(png)
                except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError): pass
        cls.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls): cls.server.shutdown(); cls.server.server_close(); cls.thread.join()

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.env=patch.dict(os.environ,{'DOWNLOADER_DATA':self.temp.name})
        self.env.start(); self.loader=ThumbnailLoader()

    def tearDown(self):
        self.loader.close(); self.app.processEvents(); self.env.stop(); self.temp.cleanup()

    def wait(self,results,timeout=7):
        deadline=time.monotonic()+timeout; ticks=0
        while not results and time.monotonic()<deadline:
            self.app.processEvents(); time.sleep(.01); ticks+=1
        self.assertTrue(results,'Thumbnail callback was not delivered'); return ticks

    def test_async_image_is_cached_and_reused_without_network(self):
        results=[]; url=self.base+'/image'; self.loader.load(url,results.append); self.wait(results)
        self.assertFalse(results[0].isNull()); self.assertTrue(self.loader.cache_path(url).is_file())
        before=len(self.requests); self.loader.load(url,results.append)
        self.assertEqual(len(results),2); self.assertEqual(len(self.requests),before)

    def test_missing_image_is_optional(self):
        results=[]; self.loader.load(self.base+'/missing',results.append); self.wait(results)
        self.assertTrue(results[0].isNull())

    def test_total_timeout_keeps_event_loop_responsive(self):
        started=time.monotonic(); results=[]; self.loader.load(self.base+'/slow',results.append)
        ticks=self.wait(results); self.assertTrue(results[0].isNull())
        self.assertLess(time.monotonic()-started,6); self.assertGreater(ticks,20)

    def test_oversized_image_is_rejected(self):
        results=[]; self.loader.load(self.base+'/large',results.append); self.wait(results)
        self.assertTrue(results[0].isNull()); self.assertFalse(self.loader.cache_path(self.base+'/large').exists())

    def test_non_web_urls_and_embedded_credentials_are_not_requested(self):
        for url in ('file:///C:/private.png','https://user:password@example.org/image'):
            results=[]; self.loader.load(url,results.append)
            self.assertEqual(len(results),1); self.assertTrue(results[0].isNull())


if __name__=='__main__': unittest.main()
