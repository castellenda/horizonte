import unittest
from unittest.mock import patch
from app.runtime import extraction_message, YOUTUBE_AUTH_MESSAGE, diagnostics
from app import worker, transcription


class YouTubeAccess(unittest.TestCase):
    def test_playlist_loop_ending_with_failed_items_is_not_download_success(self):
        from tools.validate_youtube import verified_completion
        self.assertFalse(verified_completion([dict(event='queue_complete', verified=0, failed=1)]))
        self.assertFalse(verified_completion([dict(event='queue_complete', verified=1, failed=1)]))
        self.assertTrue(verified_completion([dict(event='queue_complete', verified=2, failed=0)]))

    def test_only_specific_youtube_refusal_is_classified(self):
        for quote in ("'", '’'):
            self.assertEqual(extraction_message(f"ERROR: [youtube] id: Sign in to confirm you{quote}re not a bot. Use --cookies secret"), YOUTUBE_AUTH_MESSAGE)
        for original in ('[youtube] This video is unavailable', 'HTTP Error 403: Forbidden',
                         "[vimeo] Sign in to confirm you're not a bot", 'FFmpeg failed'):
            self.assertEqual(extraction_message(original), original)

    def test_analysis_preserves_classified_error_when_native_extractor_returns_none(self):
        class Fake:
            def __init__(self, options): self.options = options
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def extract_info(self, *args, **kwargs):
                self.options['logger'].error("[youtube] id: Sign in to confirm you're not a bot")
        with patch('yt_dlp.YoutubeDL', Fake), patch('app.worker.emit'):
            with self.assertRaisesRegex(ValueError, 'confirmação de acesso'):
                worker.execute(dict(action='analyze', scope='video', url='https://www.youtube.com/watch?v=jNQXAC9IVRw'))

    def test_both_worker_entrypoints_classify_without_exposing_native_auth_advice(self):
        native = RuntimeError("[youtube] id: Sign in to confirm you're not a bot. Use --cookies secret")
        for module in (worker, transcription):
            events = []
            with patch('pathlib.Path.read_text', return_value='{}'), patch.object(module, 'execute', side_effect=native), \
                    patch.object(worker, 'emit', side_effect=lambda event, **kw: events.append((event, kw))):
                self.assertEqual(module.main('job.json'), 1)
            self.assertEqual(events[-1][1]['message'], YOUTUBE_AUTH_MESSAGE)
            self.assertNotIn('secret', str(events))

    @unittest.skipUnless(__import__('importlib.util').util.find_spec('yt_dlp_ejs'),'r6: needs the packaged yt-dlp-ejs runtime')
    def test_installed_runtime_scripts_and_node_are_compatible_offline(self):
        report = diagnostics()
        self.assertEqual(report['ejs_code_version'], report['ejs_expected_version'])
        self.assertTrue(all(report['ejs_scripts_match'].values()))
        self.assertTrue(report['javascript']['permission_probe_passed'])
        self.assertFalse(report['javascript']['youtube_challenge_tested'])


if __name__ == '__main__': unittest.main()
