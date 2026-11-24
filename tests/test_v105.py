"""v1.0.5: downloads survive a format list that changed between planning and download."""
import unittest
from unittest.mock import patch
from app import worker


class FakeYDL:
    def __init__(self, options): self.options = options
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def extract_info(self, url, download=False): return {'id': 'x', 'title': 'Video', 'formats': []}


class Replan(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.p = patch.object(worker, 'emit', lambda kind, **v: self.events.append((kind, v))); self.p.start()
        self.addCleanup(self.p.stop)

    def test_replans_once_with_the_same_kind_container_and_ceiling(self):
        job = dict(action='download', url='https://www.youtube.com/watch?v=abc', kind='video', container='mp4',
                   height=None, selected_height=1440, plan={'format': '400+140-4'})
        calls = []
        def run(j):
            calls.append(j)
            if len(calls) == 1: raise RuntimeError('ERROR: [youtube] abc: Requested format is not available.')
            return {'path': 'ok', 'plan': j['plan']}
        with patch('yt_dlp.YoutubeDL', FakeYDL), patch('app.playlists.select_playlist_format',
                   return_value=({'has_video': True, 'height': 1080}, {'format': '137+140'})) as select, \
             patch.object(worker, 'summarize', lambda info, lang=None: {'formats': []}), \
             patch.object(worker, 'extraction_options', lambda: {}):
            result = worker._replan_once(job, run)
        self.assertEqual(result['plan'], {'format': '137+140'})
        self.assertEqual(len(calls), 2); self.assertTrue(calls[1]['_replanned'])
        self.assertEqual(select.call_args[0][1:], ('video', 'mp4', 1440))
        self.assertTrue(any(k == 'log' for k, _ in self.events))

    def test_second_failure_and_other_errors_are_not_hidden(self):
        job = dict(action='queued_download', url='https://www.youtube.com/watch?v=abc', kind='audio', container='mp3', height=None)
        def always(j): raise RuntimeError('ERROR: Requested format is not available')
        with patch('yt_dlp.YoutubeDL', FakeYDL), patch('app.playlists.select_playlist_format',
                   return_value=({'has_video': False}, {'format': '140'})), \
             patch.object(worker, 'summarize', lambda info, lang=None: {'formats': []}), \
             patch.object(worker, 'extraction_options', lambda: {}):
            with self.assertRaises(RuntimeError): worker._replan_once(job, always)
        def other(j): raise RuntimeError('HTTP Error 403: Forbidden')
        with self.assertRaises(RuntimeError) as ctx: worker._replan_once(job, other)
        self.assertIn('403', str(ctx.exception))

    def test_playlists_and_vimeo_are_untouched(self):
        def fail(j): raise RuntimeError('Requested format is not available')
        for job in (dict(action='playlist_download', url='https://www.youtube.com/watch?v=abc'),
                    dict(action='download', url='https://vimeo.com/123', kind='video', container='mp4')):
            with self.assertRaises(RuntimeError): worker._replan_once(job, fail)

    def test_pinned_yt_dlp_has_the_november_youtube_fixes(self):
        from pathlib import Path
        req = (Path(__file__).resolve().parents[1] / 'tools/macos/dist14/requirements-main.txt').read_text()
        self.assertIn('yt_dlp==2026.11.23', req)


if __name__ == '__main__':
    unittest.main()
