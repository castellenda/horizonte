"""Record-only management, stable selection and offline metadata reuse."""
import hashlib
import os
import tempfile
from PySide6.QtTest import QTest
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QMessageBox
from app.ui import Window, STYLE
from app.download_queue import DownloadQueue
from app.storage import Store
from app.i18n import set_locale
from test_v02 import source


class Management(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setStyle('Fusion');cls.app.setStyleSheet(STYLE)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name)
        self.env=patch.dict(os.environ,DOWNLOADER_DATA=str(self.base));self.env.start();set_locale('pt_BR')
        self.w=Window();self.q=self.w.download_queue;self.q.user_paused=True
        self.w.destination.setText(str(self.base/'exports'))
        self.file=self.base/'kept.mp4';self.file.write_bytes(b'owned fixture must remain')
        self.digest=hashlib.sha256(self.file.read_bytes()).hexdigest()

    def tearDown(self):
        self.q.auto_run=False;self.q.active_id=None;self.w._closing=True;self.w.close();self.app.processEvents()
        self.assertEqual(hashlib.sha256(self.file.read_bytes()).hexdigest(),self.digest)
        self.env.stop();self.temp.cleanup()

    def history(self):
        return self.w.store.record_verified('owned','Fixture',str(self.file),dict(decoded_without_errors=True,video=['h264']),dict(source_url='https://example.invalid/test'))

    def add(self,count=4):
        return self.q.model.add([f'https://example.invalid/{i}' for i in range(count)],self.q.policy())

    def test_display_order_never_reorders_fifo_or_persistent_queue(self):
        ids=self.add();self.q.model.begin();self.q.active_id=ids[0];self.q.refresh()
        self.assertEqual([i['id'] for i in self.q.visible_items()],[ids[0],ids[3],ids[2],ids[1]])
        self.q.sort_combo.setCurrentIndex(1)
        self.assertEqual([i['id'] for i in self.q.visible_items()],ids)
        self.assertEqual([i['id'] for i in self.q.model.items],ids)
        self.q.model.update(ids[0],status='completed');self.q.active_id=None
        self.assertEqual(self.q.model.begin()['id'],ids[1])

    def test_multi_select_uses_identity_after_refresh_and_protects_active(self):
        ids=self.add();self.q.model.begin();self.q.active_id=ids[0];self.q.refresh()
        self.assertFalse(self.q.row_checks[ids[0]].isEnabled())
        for identity in ids[1:3]:self.q.row_checks[identity].setChecked(True)
        self.q.refresh();self.assertEqual(self.q.selected_ids,set(ids[1:3]))
        self.q.remove_selected();self.assertEqual([i['id'] for i in self.q.model.items],[ids[0],ids[3]])
        self.q.model.remove_records([ids[0]]);self.assertIsNotNone(self.q.model.get(ids[0]))
        self.assertEqual([i['id'] for i in DownloadQueue(self.q.model.path).items],[ids[0],ids[3]])

    def test_filter_change_clears_hidden_selection(self):
        ids=self.add(2);self.q.model.update(ids[1],status='completed');self.q.refresh()
        self.q.row_checks[ids[0]].setChecked(True);self.q.set_filter('completed')
        self.assertFalse(self.q.selected_ids);self.assertFalse(self.q.remove_button.isEnabled())
        self.q.remove_selected();self.assertEqual(len(self.q.model.items),2)

    def test_new_recent_item_is_visible_when_the_list_was_scrolled_to_bottom(self):
        ids=self.add(30)
        for identity in ids:self.q.model.update(identity,status='completed')
        self.q.refresh();self.w.resize(1366,768);self.w.show();self.w.activateWindow();self.w.raise_();QTest.qWait(500);self.app.processEvents()
        self.q.table.scrollToBottom();self.app.processEvents()
        self.assertGreater(self.q.table.verticalScrollBar().value(),0)
        self.q.add(['https://example.invalid/new'],self.q.policy());self.app.processEvents()
        self.assertEqual(self.q.table.verticalScrollBar().value(),0)
        rect=self.q.table.visualItemRect(self.q.table.item(0,0))
        self.assertTrue(self.q.table.viewport().rect().intersects(rect))
        self.assertEqual(self.q.visible_items()[0]['url'],'https://example.invalid/new')

    def test_clear_completed_keeps_errors_cancelled_and_history(self):
        ids=self.add();self.history()
        for identity,status in zip(ids,('completed','failed','cancelled','pending')):self.q.model.update(identity,status=status,path=str(self.file))
        self.q.clear_finished()
        self.assertEqual([i['id'] for i in self.q.model.items],ids[1:]);self.assertEqual(self.w.store.history_count(),1)
        self.assertEqual(len(DownloadQueue(self.q.model.path).items),3)

    def test_history_confirmation_preserves_files_settings_and_queue(self):
        self.history();ids=self.add(1);self.w.store.set('custom','keep')
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.No):self.w.history_page.clear_history()
        self.assertEqual(self.w.store.history_count(),1)
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes) as confirm:self.w.history_page.clear_history()
        self.assertIn('arquivos',confirm.call_args.args[2]);self.assertEqual(self.w.store.history_count(),0)
        self.assertIsNotNone(self.q.model.get(ids[0]));self.assertEqual(self.w.store.get('custom'),'keep')
        store=Store()
        try:self.assertEqual(store.history_count(),0);self.assertEqual(store.get('custom'),'keep')
        finally:store.db.close()

    def test_analyzed_preview_and_queue_reuse_metadata_without_extractor_calls(self):
        catalog=source();catalog.update(thumbnail='https://example.invalid/image.png',author='Autor',duration=19)
        self.w.pending_url='https://example.invalid/video';self.w.url.setText(self.w.pending_url)
        with patch.object(self.w.thumbnails,'load') as load,patch('yt_dlp.YoutubeDL',side_effect=AssertionError('Unexpected extraction')):
            self.w.handle_event(dict(event='catalog',catalog=catalog));self.q.add_analyzed()
            self.q.refresh();self.q.refresh()
            self.assertEqual(load.call_count,1)
        item=self.q.model.items[0];self.assertEqual(item['thumbnail'],catalog['thumbnail'])
        self.assertEqual(item['author'],'Autor');self.assertNotIn('formats',item)
        self.assertNotIn('catalog',item['job']);self.assertEqual(item['job']['action'],'download')
        # Enqueuing clears the input. Metadata stays on the queue record, while
        # the input preview must no longer describe the removed URL.
        self.assertNotEqual(self.w.title.toolTip(),catalog['title'])
        self.assertEqual(self.w.preview_state,'idle')
        self.assertTrue(self.w.thumbnail.image.isNull())

    def test_popup_mouse_selection_reaches_second_option(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        self.w.resize(1366,768);self.w.show();self.w.activateWindow();self.w.raise_();QTest.qWait(500);self.app.processEvents()
        p=self.w.transcription_page
        for combo,page in ((self.w.download_workspace.defaults.kind,'download'),(self.w.download_workspace.defaults.height,'download'),(self.w.download_workspace.defaults.container,'download'),
                           (p.language,'transcribe'),(p.device,'transcribe'),(p.output,'transcribe'),(self.w.interface_language,'settings')):
            self.w.navigate(page);self.app.processEvents()
            scroll=p if page=='transcribe' else self.w.settings_scroll if page=='settings' else self.w.download_workspace.left_scroll
            scroll.ensureWidgetVisible(combo);self.app.processEvents()
            from PySide6.QtCore import QTimer
            previous=combo.currentIndex();self.w.activateWindow();self.w.raise_();QTimer.singleShot(0,lambda c=combo:QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.rect().center()));QTest.qWait(500);self.app.processEvents()
            view=combo.view();rect=view.visualRect(combo.model().index(1,0))
            self.assertTrue(view.isVisible(),f"{page}: {combo.itemText(0)} enabled={combo.isEnabled()} visible={combo.isVisible()} geometry={combo.geometry()}");self.assertTrue(view.viewport().rect().contains(rect.center()))
            QTest.mouseMove(view.viewport(),rect.center());QTest.qWait(250)
            QTest.mouseClick(view.viewport(),Qt.MouseButton.LeftButton,pos=rect.center());self.app.processEvents()
            self.assertEqual(combo.currentIndex(),1,combo.itemText(1));combo.setCurrentIndex(previous);self.app.processEvents()


if __name__=='__main__':unittest.main()
