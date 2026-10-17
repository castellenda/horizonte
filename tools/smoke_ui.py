"""Offscreen UI initialization, format selection and worker failure handling."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from app.ui import Window, STYLE
from app.catalog import summarize


with tempfile.TemporaryDirectory() as directory:
    os.environ['DOWNLOADER_DATA'] = directory
    app = QApplication([]); app.setStyleSheet(STYLE)
    window = Window(); window.show()
    window.url.setText('https://example.org/owned')
    window.auto_timer.stop()
    window.catalog_url = window.url.text()
    window.catalog = summarize({'id': 'test', 'title': 'Conteúdo próprio', 'formats': [
        {'format_id': '1', 'url': 'https://example.org/owned', 'ext': 'mp4', 'height': 2160,
         'fps': 60, 'vcodec': 'avc1', 'acodec': 'mp4a.40.3'}]})
    window.rebuild_qualities()
    assert window.download_button.isEnabled()
    assert window.table.rowCount() == 1
    assert window.quality.itemData(1) == 2160
    window.kind.setCurrentIndex(1)
    assert window.container.currentData() == 'original'
    assert window.table.rowCount() == 1
    window.kind.setCurrentIndex(0)
    window.start_job({'action': 'analyze', 'url': 'invalid'})
    deadline = QTimer(); deadline.setSingleShot(True)
    def timeout():
        window.cancel(); app.exit(2)
    deadline.timeout.connect(timeout); deadline.start(15000)
    poll = QTimer()
    def check():
        if not window.busy():
            assert 'Não foi possível concluir' in window.stage.text()
            assert not list((Path(directory) / 'jobs').glob('*.json'))
            window.close(); app.quit()
    poll.timeout.connect(check); poll.start(30)
    result = app.exec()
    if result: raise SystemExit(result)
print('UI smoke passed: window, real format choices, subprocess IPC and error recovery.')
