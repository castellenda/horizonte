import json
import os
import tempfile
import types
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
from app import transcription as engine


class TranscriptionEngine(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,DOWNLOADER_DATA=self.temp.name);self.env.start()
        self.base=Path(self.temp.name);self.model=self.base/'model';self.model.mkdir();(self.model/'model.bin').touch()
        self.job=dict(id=uuid.uuid4().hex,url='https://example.org/audio',action='transcribe',language='pt',device='cpu',output='both',destination=str(self.base/'exports'))
        self.events=[];self.calls=[]

    def tearDown(self):self.env.stop();self.temp.cleanup()

    def execute(self,duration=601,callback=None,model_factory=None):
        owner=self
        def extract(job,media,emit,check):
            check();path=media/'audio.wav';path.touch();return path,dict(title='Podcast de teste',duration=duration)
        def process(args,check):check();return json.dumps(dict(format=dict(duration=str(duration)))).encode()
        class Model:
            def __init__(self,*args,**kwargs):owner.calls.append(kwargs)
            def transcribe(self,*args,**kwargs):
                return iter([types.SimpleNamespace(start=2,end=3,text=' Fala em português. ')]),types.SimpleNamespace(language='pt')
        ct2=types.SimpleNamespace(get_cuda_device_count=lambda:1,get_supported_compute_types=lambda device:{'float16','int8_float16'} if device=='cuda' else {'int8','float32'})
        def emit(event,**values):
            self.events.append(dict(event=event,**values))
            if callback:callback(event,values)
        with patch.object(engine,'extract_audio',side_effect=extract),patch.object(engine,'run_process',side_effect=process),patch.object(engine,'configure_runtime',return_value=self.model),patch.dict('sys.modules',{'ctranslate2':ct2,'faster_whisper':types.SimpleNamespace(WhisperModel=model_factory or Model)}):
            engine.execute(self.job,emit)

    def test_timestamp_rounding_and_long_hours(self):
        self.assertEqual(engine.timestamp(59.9996),'00:01:00,000');self.assertEqual(engine.timestamp(7200.025),'02:00:00,025')

    def test_tiktok_bonus_music_is_not_mistaken_for_video_speech(self):
        music=dict(format_id='audio',vcodec='none',acodec='aac')
        video=dict(format_id='h264',vcodec='h264',acodec='aac')
        real_audio=dict(format_id='original-soundtrack',vcodec='none',acodec='aac')
        context=dict(extractor_key='TikTok',formats=[music,video,real_audio])
        self.assertEqual(engine.speech_format_context(context)['formats'],[video,real_audio])
        self.assertEqual(context['formats'],[music,video,real_audio])
        youtube=dict(context,extractor_key='Youtube')
        self.assertIs(engine.speech_format_context(youtube),youtube)
        audio_only=dict(context,formats=[music])
        self.assertIs(engine.speech_format_context(audio_only),audio_only)

    def test_exports_valid_utf8_srt_and_preserves_existing_outputs(self):
        rows=[dict(start=0.125,end=2.5,text='Olá, ação!')]
        first=engine.export_outputs(self.base,'CON:/Teste',self.job['id'],rows,'both')
        second=engine.export_outputs(self.base,'CON:/Teste',self.job['id'],rows,'both')
        self.assertNotEqual(first,second);self.assertTrue(all(Path(p).is_file() for p in first+second))
        self.assertIn('00:00:00,125 --> 00:00:02,500',Path(first[1]).read_text(encoding='utf-8'))

    def test_no_speech_does_not_create_empty_export(self):
        with self.assertRaises(ValueError):engine.export_outputs(self.base,'Silent',self.job['id'],[],'txt')
        self.assertEqual(list(self.base.glob('Silent*')),[])

    def test_task_path_rejects_traversal(self):
        for identifier in ('../user','x','',str(self.base)):
            with self.assertRaises(ValueError):engine.task_directory(identifier)

    def test_cleanup_preserves_checkpoint_and_files_outside_task(self):
        task=engine.task_directory(self.job['id']);task.mkdir();engine.atomic_json(task/'task.json',self.job)
        (task/'media').mkdir();(task/'media/audio.wav').write_bytes(b'temporary');(task/'checkpoint.json').write_text('{}')
        sentinel=self.base/'user.wav';sentinel.write_bytes(b'user')
        engine.cleanup_media(self.job['id'])
        self.assertFalse((task/'media').exists());self.assertEqual(sentinel.read_bytes(),b'user');self.assertTrue((task/'checkpoint.json').is_file())

    def test_blocks_absolute_timestamps_checkpoints_and_cleanup(self):
        self.execute(620)
        complete=next(e for e in self.events if e['event']=='complete');self.assertEqual(complete['segments'],3)
        srt=Path(complete['paths'][1]).read_text(encoding='utf-8')
        self.assertIn('00:05:01,000',srt);self.assertIn('00:10:01,000',srt)
        task=engine.task_directory(self.job['id']);self.assertFalse((task/'media').exists());self.assertTrue((task/'done').exists())

    def test_cancel_preserves_blocks_and_resume_does_not_duplicate(self):
        task=engine.task_directory(self.job['id'])
        def cancel(event,value):
            if event=='stage' and 'bloco 2/' in value.get('message',''):(task/'cancel').touch()
        with self.assertRaises(engine.Cancelled):self.execute(620,callback=cancel)
        state=json.loads((task/'checkpoint.json').read_text());self.assertEqual(state['blocks'],[0]);self.assertFalse((task/'media').exists())
        (task/'cancel').unlink();self.events.clear();self.execute(620)
        self.assertEqual(next(e for e in self.events if e['event']=='complete')['segments'],3)

    def test_gpu_oom_retries_quantized_then_cpu(self):
        self.job['device']='auto';attempts=[]
        class Model:
            def __init__(self,*args,**kwargs):
                attempts.append((kwargs['device'],kwargs['compute_type']))
                if kwargs['device']=='cuda':raise RuntimeError('CUDA out of memory')
            def transcribe(self,*args,**kwargs):return iter([types.SimpleNamespace(start=0,end=1,text='Texto')]),None
        self.execute(5,model_factory=Model)
        self.assertEqual(attempts,[('cuda','float16'),('cuda','int8_float16'),('cpu','int8')])

    def test_network_failure_cleans_only_owned_media(self):
        sentinel=self.base/'keep.txt';sentinel.write_text('user')
        with patch.object(engine,'extract_audio',side_effect=OSError('network failure')):
            with self.assertRaises(OSError):engine.execute(self.job,lambda *args,**kwargs:None)
        self.assertTrue(sentinel.is_file());self.assertFalse((engine.task_directory(self.job['id'])/'media').exists())

    def test_recovery_rejects_changed_language_or_destination(self):
        task=engine.task_directory(self.job['id']);task.mkdir();engine.atomic_json(task/'task.json',dict(self.job,language='en'))
        with self.assertRaises(ValueError):engine.execute(self.job,lambda *args,**kwargs:None)


class TranscriptionInterface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def test_navigation_order_and_existing_pages_are_preserved(self):
        from app.ui import Window
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,DOWNLOADER_DATA=folder):
            window=Window()
            try:
                self.assertEqual(list(window.nav_buttons),['download','images','transcribe','history','settings','about'])
                for page,index in [('download',6),('classic',0),('history',1),('settings',2),('about',3),('transcribe',4)]:
                    window.navigate(page);self.assertEqual(window.pages.currentIndex(),index)
                self.assertFalse(window.subtitle_option.isEnabled())
                window.transcription_page.url.setText('invalid url');window.transcription_page.start()
                self.assertFalse(window.transcription_page.busy())
            finally:window.close()


if __name__=='__main__':unittest.main()
