"""Presentation-only transcription events; no worker, network or inference."""
from app.theme import C as _C  # r6: compare with the themed palette, not the pre-r3 literals
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
import test_companion_queue as base
from app.status_palette import COLORS

class TranscriptionStageColors(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    setUp=base.CompanionQueue.setUp
    tearDown=base.CompanionQueue.tearDown

    def states(self):
        p=self.w.transcription_page
        return p.audio.property('taskState'),p.transcription.property('taskState')

    def event(self,name,**values):self.w.transcription_page.handle_event(dict(event=name,**values))

    def test_analysis_and_optional_analyze_do_not_start_transcription(self):
        p=self.w.transcription_page
        initial=p.transcription.value()
        self.assertEqual(self.states(),('waiting','waiting'))
        with patch.object(p,'start') as start:
            self.event('stage',message='Analisando o link…')
            self.assertEqual(self.states(),('analyzing','waiting'))
            self.assertIn(COLORS['analyzing'],p.audio.styleSheet())  # r6 (03/11): analysing is orange
            self.event('analyzed');start.assert_not_called()
        self.assertEqual(self.states(),('waiting','waiting'))
        self.assertEqual(p.transcription.value(),initial)

    def test_independent_extraction_and_transcription_and_verified_completion(self):
        p=self.w.transcription_page
        self.event('stage',message='Extraindo o áudio temporário…')
        self.event('audio_progress',percent=37,downloaded=370,total=1000)
        self.assertEqual(self.states(),('processing','waiting'))
        self.assertEqual(p.audio.value(),37);self.assertIn(_C('#55E2AB'),p.audio.styleSheet())  # r6 revisão: real progress = green fill
        # Download bytes at 100% do not prove the prepared audio/export succeeded.
        self.event('audio_progress',percent=100)
        self.assertEqual(self.states(),('processing','waiting'))
        self.event('stage',message='Carregando Whisper Turbo na GPU…')
        self.assertEqual(self.states(),('completed','processing'))
        self.event('transcription_progress',percent=63,eta=2)
        self.assertEqual((p.audio_percent.text(),p.transcription_percent.text()),('100%','63%'))
        self.assertIn(_C('#55E2AB'),p.transcription.styleSheet())  # r6 revisão: real progress = green fill
        self.event('transcription_progress',percent=100)
        self.event('stage',message='Exportando e verificando a transcrição…')
        self.assertEqual(self.states(),('completed','processing'))
        self.event('complete',paths=[],preview='Owned local text')
        self.assertEqual(self.states(),('completed','completed'))
        self.assertTrue(all(_C('#55E2AB') in bar.styleSheet() for bar in (p.audio,p.transcription)))

    def test_unknown_progress_stays_indeterminate_and_can_become_known(self):
        p=self.w.transcription_page
        self.event('audio_progress',percent=None,downloaded=2048)
        self.assertEqual((p.audio.maximum(),p.audio_percent.text()),(0,'—'))
        self.assertEqual(self.states(),('processing','waiting'))
        self.event('audio_progress',percent=47)
        self.assertEqual((p.audio.maximum(),p.audio_percent.text()),(100,'47%'))
        self.event('transcription_progress',percent=None)
        self.assertEqual((p.transcription.maximum(),p.transcription_percent.text()),(0,'—'))
        self.assertEqual(self.states(),('completed','processing'))
        self.event('transcription_progress',percent=28)
        self.assertEqual((p.transcription.maximum(),p.transcription_percent.text()),(100,'28%'))

    def test_errors_and_cancellation_only_change_the_current_stage(self):
        p=self.w.transcription_page
        for event,state in [('error','failed'),('cancelled','cancelled')]:
            p.reset_stage_colors();self.event('stage',message='Analisando o link…')
            self.event(event,message='Owned error/cancellation')
            self.assertEqual(self.states(),(state,'waiting'))
            self.assertIn(COLORS[state],p.audio.styleSheet())
            p.reset_stage_colors();self.event('transcription_progress',percent=42)
            self.event(event,message='Owned error/cancellation')
            self.assertEqual(self.states(),('completed',state))
            self.assertEqual((p.audio.value(),p.transcription.value()),(100,42))

    def test_local_preparation_device_fallback_and_new_operation_reset(self):
        p=self.w.transcription_page
        self.event('stage',message='Preparando o áudio do arquivo local.')
        self.assertEqual(self.states(),('processing','waiting'))
        self.event('audio_progress',percent=100)
        p.source.setCurrentIndex(p.source.findData('local'));self.event('analyzed')
        self.assertEqual(self.states(),('completed','waiting'))
        self.event('stage',message='CPU: o processamento poderá ser mais demorado.')
        self.event('device',device='cpu',compute_type='int8')
        self.assertEqual(self.states(),('completed','processing'))
        p.reset_stage_colors();self.assertEqual(self.states(),('waiting','waiting'))

    def test_unexpected_worker_exit_marks_only_active_stage_failed(self):
        p=self.w.transcription_page
        self.event('transcription_progress',percent=24)
        p.process=Mock();p.task_id='a'*32;p.job_path=Path(self.temp.name)/'owned-job.json';p.job_path.write_text('{}')
        with patch.object(p,'read'),patch.object(p,'read_error'),patch('app.transcription_view.cleanup_media'):
            p.finished(-1)
        self.assertEqual(self.states(),('completed','failed'))

    def test_actual_progress_bar_pixels_match_both_independent_colors(self):
        p=self.w.transcription_page;self.w.show();self.w.navigate('transcribe');self.app.processEvents()
        self.event('audio_progress',percent=37)
        image=p.audio.grab().toImage()
        self.assertEqual(image.pixelColor(image.width()//10,image.height()//2).name().upper(),_C('#55E2AB'))
        self.event('transcription_progress',percent=63)
        for bar,expected in [(p.audio,_C('#55E2AB')),(p.transcription,_C('#55E2AB'))]:
            image=bar.grab().toImage()
            self.assertEqual(image.pixelColor(image.width()//10,image.height()//2).name().upper(),expected)
