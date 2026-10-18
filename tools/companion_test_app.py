"""Isolated Qt integration fixture. Queue is deliberately paused: no providers."""
import json
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
state=Path(sys.argv[1]).resolve();state.mkdir(parents=True,exist_ok=True)
os.environ.update(DOWNLOADER_DATA=str(state),QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts')
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
from app.companion_bridge import CompanionServer
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
window=Window();window.download_queue.user_paused=True
window.destination.setText(str(state/'exports'))
bridge=CompanionServer(window);window.companion_server=bridge
window.show()
def observe():
    (state/'observed.json').write_text(json.dumps(dict(pid=os.getpid(),pipe=bridge.server.fullServerName(),
        user_only=bool(bridge.server.socketOptions()&bridge.server.SocketOption.UserAccessOption),
        url=window.url.text(),busy=window.busy(),queue=window.download_queue.model.items,
        receipt_count=len(window.download_queue.model.external_receipts))),encoding='utf-8')
timer=QTimer();timer.timeout.connect(observe);timer.start(100);observe()
raise SystemExit(app.exec())
