import hashlib,json,os,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
from app import transcription as engine

class LocalInputSafety(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name)
        self.env=patch.dict(os.environ,DOWNLOADER_DATA=str(self.base/'state'));self.env.start()
        self.input=self.base/'original.wav';self.input.write_bytes(b'original content')
        self.job=dict(id=uuid.uuid4().hex,source='local',file=str(self.input),url='',action='transcribe',language=None,device='auto',output='both',destination=str(self.base/'exports'))
    def tearDown(self):self.env.stop();self.temp.cleanup()
    def test_local_source_does_not_use_ytdlp(self):
        probe=dict(format=dict(duration='25'),streams=[dict(codec_type='audio')])
        with patch('yt_dlp.YoutubeDL',side_effect=AssertionError('URL extraction called')),patch.object(engine,'run_process',return_value=json.dumps(probe).encode()):
            path,metadata=engine.extract_audio(self.job,self.base,lambda *args,**kwargs:None,lambda:None)
        self.assertEqual(path,self.input);self.assertEqual(metadata['duration'],25)
        self.assertEqual(self.input.read_bytes(),b'original content')
    def test_video_without_audio_fails_before_model_load_and_cleans_only_temp(self):
        with patch.object(engine,'run_process',return_value=b'{"format":{"duration":"25"},"streams":[{"codec_type":"video"}]}'),patch.object(engine,'configure_runtime') as model:
            with self.assertRaisesRegex(ValueError,'faixa de áudio'):engine.execute(self.job,lambda *args,**kwargs:None)
            model.assert_not_called()
        self.assertTrue(self.input.exists());self.assertFalse((engine.task_directory(self.job['id'])/'media').exists())
    def test_modified_original_rejects_resume_before_processing(self):
        _,identity=engine.local_identity(self.input);self.job['file_identity']=identity
        self.input.write_bytes(b'changed content');os.utime(self.input,ns=(identity['mtime_ns'],identity['mtime_ns']+1000000000))
        with patch.object(engine,'extract_audio') as extract:
            with self.assertRaisesRegex(ValueError,'original foi alterado'):engine.execute(self.job,lambda *args,**kwargs:None)
            extract.assert_not_called()
        self.assertEqual(self.input.read_bytes(),b'changed content')
    def test_original_inside_app_cache_is_rejected_without_deleting_it(self):
        media=engine.task_directory(self.job['id'])/'media';media.mkdir(parents=True)
        original=media/'original.wav';original.write_bytes(b'keep this file')
        self.job['file']=str(original)
        with self.assertRaisesRegex(ValueError,'área temporária'):engine.execute(self.job,lambda *args,**kwargs:None)
        self.assertEqual(original.read_bytes(),b'keep this file')
    def test_invalid_source_has_no_network_or_exports_and_keeps_original(self):
        self.job['source']='invalid'
        with patch('yt_dlp.YoutubeDL') as download:
            with self.assertRaisesRegex(ValueError,'Origem de conteúdo inválida'):engine.execute(self.job,lambda *args,**kwargs:None)
            download.assert_not_called()
        self.assertEqual(self.input.read_bytes(),b'original content');self.assertFalse((self.base/'exports').exists())

class LiveLanguagePresentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        os.environ.setdefault('QT_QPA_FONTDIR','C:/Windows/Fonts')
        from PySide6.QtWidgets import QApplication
        from app.ui import STYLE
        cls.app=QApplication.instance() or QApplication([]);cls.app.setStyle('Fusion');cls.app.setStyleSheet(STYLE)
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,DOWNLOADER_DATA=self.temp.name);self.env.start()
        from app.ui import Window
        self.window=Window()
    def tearDown(self):
        self.window.close();self.app.processEvents();self.env.stop();self.temp.cleanup()
        from app.i18n import set_locale
        set_locale('pt_BR')
    def test_language_change_preserves_playlist_title_and_job_options(self):
        w=self.window;title='Configurações — Pronto para baixar'
        w.queue_active=True
        w.handle_event(dict(event='queue_item',status='running',position=1,total=2,title=title,index=1))
        before=(w.kind.currentData(),w.container.currentData(),w.transcription_page.language.currentData(),w.transcription_page.device.currentData())
        with patch.object(w,'start_job') as start:
            w.interface_language.setCurrentIndex(w.interface_language.findData('en'))
            self.assertEqual(w.current_item,'Video 1/2 • '+title)
            self.assertIn(title,w.stage.text());self.assertIn('Analyzing',w.stage.text());self.assertNotIn('Settings',w.stage.text())
            w.handle_event(dict(event='progress',downloaded=1,total=2,percent=50))
            self.assertTrue(w.stage.text().startswith('Video 1/2 • '+title));self.assertIn('Downloading video',w.stage.text())
            start.assert_not_called()
        after=(w.kind.currentData(),w.container.currentData(),w.transcription_page.language.currentData(),w.transcription_page.device.currentData())
        self.assertEqual(before,after)
    def test_history_singular_and_live_language_caption(self):
        w=self.window
        with patch.object(w.store,'history_count',return_value=1):
            w.history_page.refresh();self.assertTrue(w.history_page.caption.text().startswith('1 download registrado'))
            w.interface_language.setCurrentIndex(w.interface_language.findData('en'))
            self.assertTrue(w.history_page.caption.text().startswith('1 download recorded'))
            w.interface_language.setCurrentIndex(w.interface_language.findData('es'))
            self.assertTrue(w.history_page.caption.text().startswith('1 descarga registrada'))
    def test_clipboard_paths_and_external_titles_are_not_translated(self):
        from app.i18n import message
        from app.visuals import ElideLabel
        w=self.window;w.interface_language.setCurrentIndex(w.interface_language.findData('en'))
        title='Configurações — Pronto para baixar'
        path=r'C:\Vídeos\Pronto para baixar\Configurações.mp4'
        self.assertEqual(message(path),path)
        self.assertEqual(message('Salvo em: '+path),'Saved to: '+path)
        content=title+'\n'+path
        w.transcription_page.preview.setPlainText(content);w.transcription_page.copy_button.click()
        self.assertEqual(self.app.clipboard().text(),content)
        record=dict(id='fixture',title=title,thumbnail_url=None,completed_at='2026-10-17T00:00:00+00:00',platform='YouTube',resolution=720,content_type='video',format='mp4',size_bytes=100,path=path,source_url='https://example.org/video')
        row=w.history_page.make_row(record);label=row.findChild(ElideLabel)
        self.assertEqual(label.text(),title);self.assertEqual(label.toolTip(),title)
        row.deleteLater()
    def test_invalid_link_dialog_uses_selected_interface_language(self):
        w=self.window;w.interface_language.setCurrentIndex(w.interface_language.findData('en'))
        w.url.setText('invalid link')
        with patch('app.ui.QMessageBox.warning') as warning,patch.object(w,'start_job') as start:
            w.analyze();start.assert_not_called()
            self.assertEqual(warning.call_args.args[1],'Invalid link')
            self.assertIn('Enter a valid HTTP',warning.call_args.args[2])
    def test_pending_playlist_tooltip_preserves_external_title(self):
        import types
        title='Pronto para baixar — Configurações'
        pending=types.SimpleNamespace(state={'playlist':{'title':title}})
        w=self.window
        with patch('app.ui.QueueFile.latest_pending',return_value=pending):
            w.refresh_resume();w.interface_language.setCurrentIndex(w.interface_language.findData('en'))
            self.assertEqual(w.resume_button.toolTip(),'Resume: '+title)

if __name__=='__main__':unittest.main()
