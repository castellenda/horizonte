"""Bounded HTTPS image loading via Python TLS; Qt is used only to decode/render."""
import hashlib,os,ssl,time,uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from urllib.request import Request,urlopen,HTTPRedirectHandler,build_opener,HTTPSHandler
from PySide6.QtCore import QByteArray,QBuffer,QIODevice,QObject,QSize,Qt,Signal
from PySide6.QtGui import QImageReader,QPixmap
from .paths import data_dir

class SafeRedirect(HTTPRedirectHandler):
    max_redirections=3
    def redirect_request(self,request,fp,code,msg,headers,newurl):
        old=urlsplit(request.full_url);new=urlsplit(newurl)
        if new.scheme not in ('http','https') or new.username or new.password or (old.scheme=='https' and new.scheme!='https'):
            raise ValueError('Unsafe thumbnail redirect')
        return super().redirect_request(request,fp,code,msg,headers,newurl)

class ThumbnailLoader(QObject):
    MAX_BYTES=4*1024*1024
    received=Signal(str,bytes)
    def __init__(self,parent=None):
        super().__init__(parent);self.pending={};self.failed={};self.closed=False
        from collections import OrderedDict
        self.memory=OrderedDict()  # r6: decoded pixmaps, so queue refreshes never re-read PNGs from disk
        self.pool=ThreadPoolExecutor(max_workers=3,thread_name_prefix='horizon-thumbnail')
        self.received.connect(self.finished)
    def cache_path(self,url):return data_dir()/'thumbnails'/(hashlib.sha256(str(url).encode()).hexdigest()+'.png')
    MEMORY_ITEMS=256
    def remember(self,url,image):
        if image.isNull():return
        self.memory[url]=image;self.memory.move_to_end(url)
        while len(self.memory)>self.MEMORY_ITEMS:self.memory.popitem(last=False)
    def cached(self,url):
        if not url:return QPixmap()
        hit=self.memory.get(url)
        if hit is not None:self.memory.move_to_end(url);return hit
        path=self.cache_path(url)
        image=QPixmap(str(path)) if path.is_file() else QPixmap()
        self.remember(url,image);return image
    def load(self,url,callback):
        if self.closed:return
        cached=self.cached(url)
        if not cached.isNull():callback(cached);return
        url=str(url or '')
        try:address=urlsplit(url)
        except ValueError:callback(QPixmap());return
        if address.scheme not in ('https','http') or not address.hostname or address.username or address.password:
            callback(QPixmap());return
        if url in self.pending:self.pending[url].append(callback);return
        if self.failed.get(url,0)>time.monotonic() or len(self.pending)>=32:callback(QPixmap());return
        self.pending[url]=[callback];self.pool.submit(self.fetch,url)
    def fetch(self,url):
        data=b''
        try:
            opener=build_opener(SafeRedirect(),HTTPSHandler(context=ssl.create_default_context()))
            with opener.open(Request(url,headers={'User-Agent':'HorizonDownloader/1.0.1'}),timeout=5) as response:
                length=response.headers.get('Content-Length')
                if length and int(length)>self.MAX_BYTES:raise ValueError('Thumbnail exceeds size limit')
                chunks=[];total=0;deadline=time.monotonic()+8
                while True:
                    block=response.read(min(65536,self.MAX_BYTES+1-total))
                    if not block:break
                    total+=len(block)
                    if total>self.MAX_BYTES or time.monotonic()>deadline:raise ValueError('Thumbnail limit exceeded')
                    chunks.append(block)
                data=b''.join(chunks)
        except Exception:data=b''
        if not self.closed:
            try:self.received.emit(url,data)
            except RuntimeError:pass
    def finished(self,url,data):
        callbacks=self.pending.pop(url,[])
        if self.closed:return
        image=QPixmap()
        if 0<len(data)<=self.MAX_BYTES:
            buffer=QBuffer();buffer.setData(QByteArray(data));buffer.open(QIODevice.OpenModeFlag.ReadOnly)
            reader=QImageReader(buffer);size=reader.size()
            if size.isValid() and size.width()<=8192 and size.height()<=8192 and size.width()*size.height()<=16777216:
                reader.setScaledSize(size.scaled(QSize(640,360),Qt.AspectRatioMode.KeepAspectRatio))
                loaded=reader.read()
                if not loaded.isNull():
                    image=QPixmap.fromImage(loaded)
                    try:
                        path=self.cache_path(url);path.parent.mkdir(exist_ok=True)
                        temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
                        try:
                            if image.save(str(temporary),'PNG'):os.replace(temporary,path)
                        finally:temporary.unlink(missing_ok=True)
                    except OSError:pass
        if image.isNull():self.failed[url]=time.monotonic()+30
        else:self.remember(url,image)
        for callback in callbacks:
            try:callback(image)
            except RuntimeError:pass  # A row may have been destroyed during asynchronous loading.
    def cancel(self):pass  # Preview callbacks use a generation token; shared queue/history requests remain valid.
    def close(self):
        self.closed=True;self.pending.clear();self.pool.shutdown(wait=False,cancel_futures=True)
