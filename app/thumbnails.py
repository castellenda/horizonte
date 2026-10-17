"""Optional bounded asynchronous preview images; never delays a media operation."""
import hashlib
from pathlib import Path
from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QObject, QSize, QTimer, QUrl, Qt
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from .paths import data_dir


class ThumbnailLoader(QObject):
    MAX_BYTES = 4 * 1024 * 1024

    def __init__(self, parent=None):
        super().__init__(parent); self.manager=QNetworkAccessManager(self)
        self.pending={}; self.closed=False

    def cache_path(self, url):
        return data_dir()/'thumbnails'/(hashlib.sha256(str(url).encode('utf-8')).hexdigest()+'.png')

    def cached(self, url):
        if not url: return QPixmap()
        path=self.cache_path(url)
        return QPixmap(str(path)) if path.is_file() else QPixmap()

    def load(self, url, callback):
        if self.closed: return
        cached=self.cached(url)
        if not cached.isNull(): callback(cached); return
        address=QUrl(str(url or ''))
        if address.scheme() not in ('https','http') or not address.host() or address.userInfo():
            callback(QPixmap()); return
        # Only the active preview is requested. History uses the local cache,
        # avoiding an unbounded set of background requests for old records.
        self.cancel()
        request=QNetworkRequest(address); request.setTransferTimeout(5000)
        request.setMaximumRedirectsAllowed(3)
        request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        request.setRawHeader(b'User-Agent',b'HorizonteDownloader/0.5')
        reply=self.manager.get(request)
        reply.setReadBufferSize(self.MAX_BYTES+1)
        timeout=QTimer(reply); timeout.setSingleShot(True); timeout.timeout.connect(reply.abort); timeout.start(5000)
        data=bytearray(); self.pending[reply]=(url,data)

        def ready():
            if reply not in self.pending: return
            data.extend(bytes(reply.readAll()))
            if len(data)>self.MAX_BYTES: reply.abort()

        def finished():
            timeout.stop()
            if reply not in self.pending: reply.deleteLater(); return
            ready(); self.pending.pop(reply,None)
            image=QPixmap()
            if reply.error()==QNetworkReply.NetworkError.NoError and 0<len(data)<=self.MAX_BYTES:
                buffer=QBuffer(); buffer.setData(QByteArray(bytes(data))); buffer.open(QIODevice.OpenModeFlag.ReadOnly)
                reader=QImageReader(buffer); size=reader.size()
                if size.isValid() and size.width()<=8192 and size.height()<=8192 and size.width()*size.height()<=16777216:
                    reader.setScaledSize(size.scaled(QSize(640,360),Qt.AspectRatioMode.KeepAspectRatio))
                    loaded=reader.read()
                    if not loaded.isNull():
                        image=QPixmap.fromImage(loaded)
                        try:
                            path=self.cache_path(url); path.parent.mkdir(exist_ok=True)
                            image.save(str(path),'PNG')
                        except OSError:
                            pass  # Optional cache failure does not fail a download.
            reply.deleteLater()
            if not self.closed: callback(image)

        reply.readyRead.connect(ready); reply.finished.connect(finished)

    def cancel(self):
        replies=list(self.pending); self.pending.clear()
        for reply in replies: reply.abort(); reply.deleteLater()

    def close(self): self.closed=True; self.cancel()
