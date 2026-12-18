"""One tray/lifecycle controller around the existing window and queue workers."""
import time
import sys
from PySide6.QtCore import QObject,QTimer,QProcess,Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication,QSystemTrayIcon,QMenu,QMessageBox
from .paths import app_icon
from .i18n import tr


def tray_icon():
    """r6 (M5): on macOS a monochrome template mark that follows the menu bar's
    light/dark appearance; elsewhere the colored application icon."""
    if sys.platform!='darwin':return QIcon(str(app_icon()))
    from PySide6.QtGui import QPixmap,QPainter,QPolygonF,QColor
    from PySide6.QtCore import QPointF
    icon=QIcon()
    for size in (18,36):
        pixmap=QPixmap(size,size);pixmap.fill(Qt.GlobalColor.transparent)
        painter=QPainter(pixmap);painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setPen(Qt.PenStyle.NoPen)
        s=size/22.0;y0=(size-18*s)/2
        def tri(points,alpha):
            painter.setBrush(QColor(0,0,0,alpha));painter.drawPolygon(QPolygonF([QPointF(x*s,y0+y*s) for x,y in points]))
        tri(((11,1),(16,9),(11,9)),255);tri(((11,1),(6,9),(11,9)),190);tri(((6,9),(1,17),(11,17)),190);tri(((16,9),(21,17),(11,17)),255)
        painter.end();icon.addPixmap(pixmap)
    icon.setIsMask(True)
    return icon


class BackgroundController(QObject):
    def __init__(self,window):
        super().__init__(window);self.window=window;self.exiting=False;self.disposed=False
        self.app=QApplication.instance();self.app.setQuitOnLastWindowClosed(False)
        self.tray=QSystemTrayIcon(tray_icon(),self);from .version import VERSION;self.tray.setToolTip('Horizonte Downloader '+VERSION)
        self.menu=QMenu(window);self.menu.aboutToShow.connect(self.populate_menu);self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activated)
        self.timer=QTimer(self);self.timer.setInterval(80);self.timer.timeout.connect(self.await_workers)
        self.app.aboutToQuit.connect(self.dispose)
        self.populate_menu();self.tray.show()
        if sys.platform=='darwin':
            # Cocoa delivers Finder/Dock reopen through this signal, including
            # repeated activation while the last window is hidden.
            self.app.applicationStateChanged.connect(self.application_state_changed)

    def application_state_changed(self,state):
        if state==Qt.ApplicationState.ApplicationActive and not self.exiting and not self.window.isVisible():
            self.restore()

    def populate_menu(self):
        self.menu.clear();self.menu.addAction(tr('Abrir Horizonte'),self.restore)
        q=self.window.download_queue
        self.menu.addAction(tr('Retomar fila') if q.user_paused or not q.auto_run else tr('Pausar fila'),self.toggle_queue)
        self.menu.addSeparator();self.menu.addAction(tr('Sair completamente'),self.request_exit)

    def activated(self,reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,QSystemTrayIcon.ActivationReason.DoubleClick):self.restore()

    def restore(self):
        from .companion_bridge import focus_window
        focus_window(self.window)

    def toggle_queue(self):
        if not self.exiting:self.window.download_queue.toggle()

    def close_request(self,event):
        event.ignore()
        if self.exiting:return
        if self.window.store.get('background_on_close','1')=='1' and QSystemTrayIcon.isSystemTrayAvailable():
            self.window.save_settings_destination();self.window.hide();return
        self.request_exit()

    def active_workers(self):
        # Wait for the finished handlers, not just the OS process state: they
        # persist the final receipt/history before releasing their pointer.
        # r5: a local cut (Gerar corte) is a worker too; exiting must wait for it.
        return bool(self.window.process or self.window.transcription_page.process
                    or getattr(self.window.transcription_page,'clip_process',None))

    def request_exit(self):
        if self.exiting:return
        if self.active_workers() or self.window.download_queue.active_id:
            self.restore()
            if QMessageBox.question(self.window,tr('Sair completamente'),tr('Sair cancela as operações em andamento e preserva a fila pendente. Deseja continuar?'),
                                    QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.exiting=True;self.started=time.monotonic();self.window._closing=True
        # Disable scheduling before cancelling; worker-finished handlers still
        # record their real outcome while SQLite and the model remain open.
        self.window.download_queue.auto_run=False
        self.window.cancel();self.window.transcription_page.cancel()
        from .transcript_clip_ui import cancel as cancel_clip
        if getattr(self.window.transcription_page,'clip_process',None):cancel_clip(self.window.transcription_page)
        self.window.transcription_page.review_player.close_player()
        self.await_workers()

    def await_workers(self):
        if self.active_workers():
            if time.monotonic()-self.started>15:
                self.timer.stop();self.exiting=False;self.window._closing=False;self.restore()
                QMessageBox.warning(self.window,tr('Operação em andamento'),tr('Não foi possível encerrar todos os processos. Aguarde a operação terminar e tente sair novamente.'))
            elif not self.timer.isActive():self.timer.start()
            return
        self.timer.stop();q=self.window.download_queue
        try:
            if q.model and q.active_id:
                q.model.update(q.active_id,status='pending',percent=None);q.active_id=None
            self.window.save_settings_destination()
        except OSError as exc:
            self.exiting=False;self.window._closing=False;q.error(str(exc));self.restore();return
        self.dispose();self.window.thumbnails.close();self.window.store.db.close();self.window.hide();self.app.quit()

    def dispose(self):
        if self.disposed:return
        self.disposed=True;self.timer.stop();self.tray.hide()
        bridge=getattr(self.window,'companion_server',None)
        if bridge:
            for peer in list(bridge.peers):peer.abort()
            bridge.server.close()
