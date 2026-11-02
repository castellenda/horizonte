"""Local UI contracts: no model, public URL or browser is involved."""
import unittest
from unittest.mock import patch
import test_companion_queue as base


class AdvancedUI(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    setUp=base.CompanionQueue.setUp
    tearDown=base.CompanionQueue.tearDown

    def test_indeterminate_phase_finishes_as_real_100_percent(self):
        p=self.w.transcription_page
        p.handle_event(dict(event='advanced_progress',stage='alignment',percent=None))
        self.assertEqual(p.transcription.maximum(),0);self.assertIsNone(p.ring_value)
        p.handle_event(dict(event='complete',paths=[],preview='Texto'))
        self.assertEqual((p.transcription.maximum(),p.transcription.value()),(100,100))
        self.assertEqual(p.ring_value,100)

    def test_device_does_not_complete_audio_and_dependency_error_is_failed_at_zero(self):
        p=self.w.transcription_page
        p.handle_event(dict(event='device',device='cuda',compute_type='float16'))
        self.assertEqual(p.audio.property('taskState'),'waiting')
        p.handle_event(dict(event='error',message="No module named 'yt_dlp'"))
        self.assertEqual((p.audio.property('taskState'),p.transcription.property('taskState')),('failed','waiting'))
        self.assertEqual((p.audio.value(),p.transcription.value()),(0,0))
        self.assertIn("No module named 'yt_dlp'",p.log.toPlainText())
        self.assertNotIn('No module named',p.status.text())

    def test_completed_preparation_requires_success_and_failure_keeps_real_percent(self):
        p=self.w.transcription_page
        p.handle_event(dict(event='advanced_progress',stage='extraction',percent=47,completed=False))
        self.assertEqual(p.audio.property('taskState'),'processing')
        p.handle_event(dict(event='error',message='Owned error'))
        self.assertEqual((p.audio.value(),p.ring_value),(47,47))
        # r6 revisão: updates arriving after the error are ignored; a new operation starts clean
        p.handle_event(dict(event='advanced_progress',stage='extraction',percent=60,completed=False))
        self.assertEqual(p.audio.property('taskState'),'failed')
        p.reset_stage_colors()
        p.handle_event(dict(event='advanced_progress',stage='extraction',percent=100,completed=True))
        p.handle_event(dict(event='advanced_progress',stage='alignment',percent=None))
        p.handle_event(dict(event='error',message='Owned alignment error'))
        self.assertEqual((p.audio.property('taskState'),p.transcription.property('taskState')),('completed','failed'))

    def test_missing_advanced_models_leave_simple_mode_available(self):
        p=self.w.transcription_page
        with patch('app.advanced_runtime.configuration',side_effect=ValueError('missing')):
            p.identify_speakers.setChecked(True)
            self.assertIn('indisponíveis',p.advanced_available.text())
            self.assertTrue(p.start_button.isEnabled())
            p.identify_speakers.setChecked(False)
            self.assertIn('simples',p.advanced_available.text())

    def test_timecode_only_does_not_enable_speaker_count(self):
        p=self.w.transcription_page;p.include_timecodes.setChecked(True)
        self.assertFalse(p.expected_speakers.isEnabled())
        self.assertTrue(p.range_enabled.isEnabled())

    def test_live_language_change_updates_audio_caption(self):
        p=self.w.transcription_page;p.source.setCurrentIndex(p.source.findData('local'))
        self.w.interface_language.setCurrentIndex(self.w.interface_language.findData('de'))
        self.assertEqual(p.stage_labels[0].text(),'Audiovorbereitung')

    def test_long_result_keeps_one_text_widget_instead_of_widgets_per_utterance(self):
        import copy
        from PySide6.QtWidgets import QPlainTextEdit
        from test_transcription_project import example
        p=self.w.transcription_page;value=example();template=value['document']['segments'][0]
        value['document']['segments']=[dict(copy.deepcopy(template),id=str(i),start=i*5,end=i*5+4,text=f'Fala {i}.') for i in range(10000)]
        before=len(p.findChildren(QPlainTextEdit));p.project=value;p.render_project()
        self.assertEqual(len(p.findChildren(QPlainTextEdit)),before)
        self.assertIn('Fala 9999.',p.preview.toPlainText())
        self.assertIn('Fala 0.',p.preview.toPlainText())
        self.assertEqual(len(p.project['document']['segments']),10000)
