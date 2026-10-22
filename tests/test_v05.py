import json
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from app.storage import Store
from app.ui import Window
from app.presentation import platform_name


VERIFIED={'decoded_without_errors':True,'video':['h264'],'audio':['aac'],'bytes':5,'height':1080}
METADATA={'source_url':'https://vimeo.com/826026805','platform':'Vimeo','height':1080,
          'content_type':'video','thumbnail_url':None,'author':'Owned source'}


class HistoryStorage(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.env=patch.dict(os.environ,{'DOWNLOADER_DATA':self.temp.name})
        self.env.start(); self.file=Path(self.temp.name)/'Vídeo, ação final.mkv'; self.file.write_bytes(b'owned')
        self.store=Store()

    def tearDown(self):
        self.store.db.close(); self.env.stop(); self.temp.cleanup()

    def record(self, key='event', metadata=None):
        return self.store.record_verified(key,'Título completo',str(self.file),VERIFIED,metadata or METADATA)

    def test_persists_full_verified_record_across_reopen(self):
        record_id=self.record(); self.store.db.close(); self.store=Store()
        result=self.store.history_item(record_id)
        self.assertEqual(result['title'],'Título completo'); self.assertEqual(result['source_url'],METADATA['source_url'])
        self.assertEqual(result['platform'],'Vimeo'); self.assertEqual(result['filename'],self.file.name)
        self.assertEqual(result['path'],str(self.file.resolve())); self.assertEqual(result['format'],'mkv')
        self.assertEqual(result['size_bytes'],5); self.assertEqual(result['resolution'],1080)
        self.assertEqual(result['content_type'],'video'); self.assertEqual(result['author'],'Owned source')
        self.assertIsNotNone(datetime.fromisoformat(result['completed_at']).tzinfo)

    def test_same_completion_event_is_idempotent(self):
        first=self.record(); second=self.record()
        self.assertEqual(first,second); self.assertEqual(self.store.history_count(),1)

    def test_new_verified_operation_can_have_same_final_path(self):
        self.record('one'); self.record('two'); self.assertEqual(self.store.history_count(),2)

    def test_unverified_missing_or_empty_output_is_not_recorded(self):
        for verification in ({},dict(VERIFIED,decoded_without_errors=False)):
            self.assertIsNone(self.store.record_verified('bad','T',self.file,verification,METADATA))
        self.file.unlink(); self.assertIsNone(self.record('missing'))
        self.file.touch(); self.assertIsNone(self.record('empty')); self.assertEqual(self.store.history_count(),0)

    def test_removal_only_deletes_the_requested_record(self):
        first=self.record('one'); second=self.record('two'); self.assertTrue(self.store.remove_history(first))
        self.assertEqual(self.file.read_bytes(),b'owned'); self.assertIsNone(self.store.history_item(first))
        self.assertIsNotNone(self.store.history_item(second)); self.assertFalse(self.store.remove_history(first))

    def test_audio_has_no_video_resolution_and_actual_suffix_is_recorded(self):
        self.file=self.file.with_suffix('.mp3'); self.file.write_bytes(b'audio')
        result=self.store.history_item(self.record(metadata=dict(METADATA,content_type='audio',height=1080)))
        self.assertIsNone(result['resolution']); self.assertEqual(result['format'],'mp3')

    def test_existing_settings_and_old_records_are_preserved_without_import(self):
        self.store.set('destination','C:/Vídeos'); self.store.record('Old','C:/old.mp4',VERIFIED)
        self.store.db.close(); self.store=Store()
        self.assertEqual(self.store.get('destination'),'C:/Vídeos'); self.assertEqual(self.store.history_count(),0)
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM downloads').fetchone()[0],1)

    def test_multiple_records_order_and_pagination(self):
        ids=[self.record(str(i)) for i in range(4)]
        self.assertEqual(self.store.history(2)[0]['id'],ids[-1])
        self.assertEqual(self.store.history(2,2)[-1]['id'],ids[0])

    def test_platforms_match_domains_without_substring_spoofing(self):
        for url,name in (('https://youtu.be/abc','YouTube'),('https://player.vimeo.com/video/123','Vimeo'),
            ('https://x.com/user/status/123','X'),('https://twitter.com/u/status/123','X'),
            ('https://vm.tiktok.com/abc','TikTok'),('https://instagram.com/reel/abc','Instagram'),
            ('https://xvideos.com/video123','XVideos'),('https://www.pornhub.com/view_video.php?viewkey=x','Pornhub')):
            self.assertEqual(platform_name(url),name)
        self.assertNotEqual(platform_name('https://vimeo.com.evil.test/x'),'Vimeo')


class HistoryInterface(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.env=patch.dict(os.environ,{'DOWNLOADER_DATA':self.temp.name})
        self.env.start(); self.window=Window(); self.file=Path(self.temp.name)/'Final.mp4'; self.file.write_bytes(b'owned')

    def tearDown(self):
        self.window.process=None
        if not self.window._closing: self.window.close()
        self.env.stop(); self.temp.cleanup()

    def complete(self, event='complete'):
        self.window.handle_event({'event':event,'title':'Owned final','path':str(self.file),
                                  'verification':VERIFIED,'metadata':METADATA})

    def test_long_unicode_title_is_preserved_and_elided_in_narrow_history(self):
        from app.visuals import ElideLabel
        title=('Ação, título muito longo — 中文 🎬 ' * 80).strip()
        self.window.handle_event({'event':'complete','title':title,'path':str(self.file),
                                  'verification':VERIFIED,'metadata':METADATA})
        self.window.resize(850,680); self.window.show(); self.window.navigate('history')
        for _ in range(10): self.app.processEvents()
        self.assertEqual(self.window.store.history()[0]['title'],title)
        labels=[label for label in self.window.history_page.findChildren(ElideLabel) if label.text()==title]
        self.assertEqual(len(labels),1)
        self.assertLess(labels[0].width(),850)
        self.assertGreater(labels[0].fontMetrics().horizontalAdvance(title),labels[0].width())
        self.assertFalse(self.window.grab().isNull())

    def test_duplicate_and_playlist_completion_register_once_per_event_and_path(self):
        self.complete(); self.complete(); self.assertEqual(self.window.store.history_count(),1)
        self.window.operation_key='new-queue'; self.complete('item_complete')
        self.assertEqual(self.window.store.history_count(),2)

    def test_navigation_does_not_cancel_or_replace_the_live_process(self):
        process=MagicMock(); self.window.process=process; self.window.set_busy(True)
        for page in ('history','settings','about','download'):
            self.window.navigate(page); self.assertIs(self.window.process,process)
        process.kill.assert_not_called(); process.terminate.assert_not_called()
        self.assertFalse(self.window.settings_destination.isEnabled())

    def test_history_reopen_remove_and_missing_file_actions(self):
        self.complete(); self.window.navigate('history'); item=self.window.store.history()[0]
        buttons=self.window.history_page.rows[item['id']]
        self.assertTrue(buttons['file'].isEnabled()); self.assertTrue(buttons['folder'].isEnabled())
        moved=self.file.with_name('moved.mp4'); self.file.rename(moved)
        with patch('app.ui.QMessageBox.warning') as warning:
            self.window.open_history_file(item); self.assertTrue(warning.called)
        buttons=self.window.history_page.rows[item['id']]
        self.assertFalse(buttons['file'].isEnabled()); self.assertFalse(buttons['folder'].isEnabled())
        self.assertTrue(buttons['repeat'].isEnabled()); self.assertTrue(buttons['trash'].isEnabled())
        self.window.remove_history(item); self.assertTrue(moved.is_file()); self.assertEqual(self.window.store.history_count(),0)

    def test_history_open_actions_use_verified_final_path(self):
        self.complete(); item=self.window.store.history()[0]
        with patch('app.ui.QDesktopServices.openUrl',return_value=True) as opened:
            self.window.open_history_file(item); self.assertEqual(Path(opened.call_args.args[0].toLocalFile()),self.file)
        with patch('app.ui.reveal_file') as opened:
            self.window.open_history_folder(item); opened.assert_called_once_with(str(self.file))

    def test_redownload_reanalyzes_original_url_without_starting_a_download(self):
        self.complete(); item=self.window.store.history()[0]
        with patch.object(self.window,'start_job') as start:
            self.window.redownload_history(item)
        self.assertEqual(start.call_args.args[0]['action'],'analyze')
        self.assertEqual(start.call_args.args[0]['url'],METADATA['source_url'])
        self.assertEqual(self.window.pages.currentIndex(),0)

    def test_audio_card_reuses_existing_controls_and_future_cards_are_disabled(self):
        with patch.object(self.window,'start_job') as start:
            self.window.audio_option.click(); self.assertEqual(self.window.kind.currentData(),'audio')
            self.window.subtitle_option.click(); self.window.thumbnail_option.click(); start.assert_not_called()
        self.assertFalse(self.window.subtitle_option.isEnabled()); self.assertFalse(self.window.thumbnail_option.isEnabled())
        self.assertIn('Em breve',self.window.subtitle_option.text())

    def test_history_failure_does_not_turn_a_completed_download_into_failure(self):
        with patch.object(self.window.store,'record_verified',side_effect=sqlite3.OperationalError('disk full')):
            self.complete()
        self.assertEqual(self.window.operation_state,'success'); self.assertTrue(self.window.open_button.isEnabled())
        self.assertIn('histórico',self.window.operation_caption.text()); self.assertTrue(self.file.is_file())

    def test_only_existing_destination_setting_is_saved(self):
        self.window.settings_destination.setText(self.temp.name); self.window.save_settings_destination()
        self.assertEqual(self.window.download_workspace.defaults.destination.text(),self.temp.name)
        self.assertEqual(self.window.store.get('destination'),self.temp.name)

    def test_close_saves_pending_destination_and_ignores_late_focus_signal(self):
        self.window.settings_destination.setText(self.temp.name)
        self.window.close(); self.window.save_settings_destination()
        reopened=Store()
        try: self.assertEqual(reopened.get('destination'),self.temp.name)
        finally: reopened.db.close()

    def test_completion_remove_button_preserves_file_and_never_targets_another_queue_item(self):
        self.complete('item_complete'); recorded=self.window.current_history_id
        older=Path(self.temp.name)/'Previously verified.mp4'; older.write_bytes(b'owned')
        result=dict(event='queue_complete',directory=self.temp.name,last_path=str(older),failed=0,verified=2,total=2)
        self.window.handle_event(result)
        self.assertIsNone(self.window.current_history_id); self.assertFalse(self.window.remove_current_button.isEnabled())
        self.assertIsNotNone(self.window.store.history_item(recorded))
        self.window.handle_event(dict(result,last_path=str(self.file)))
        self.assertEqual(self.window.current_history_id,recorded)
        self.window.remove_current_button.click()
        self.assertEqual(self.window.store.history_count(),0); self.assertTrue(self.file.is_file())

    def test_cancel_and_error_events_do_not_enter_history(self):
        self.window.handle_event({'event':'error','message':'network failed'})
        self.window.handle_event({'event':'queue_cancelled'})
        self.assertEqual(self.window.store.history_count(),0)


if __name__=='__main__': unittest.main()
