import unittest
from unittest.mock import Mock, patch
from app.vimeo import extract_metadata, is_vimeo, metadata_options, player_fallback
from app.playlist_queue import QueueCancelled
from app.worker import execute
from app.catalog import summarize, automatic_selection

URL = 'https://vimeo.com/826026805'
PLAYER = 'https://player.vimeo.com/video/826026805'
WEB_ERROR = RuntimeError('The web client only works when logged-in')


class VimeoPolicy(unittest.TestCase):
    def test_native_vimeo_hls_audio_role_survives_missing_codec(self):
        c = summarize({'id':'owned', 'formats':[
            {'format_id':'video', 'url':'https://example.invalid/v', 'ext':'mp4', 'height':1080,
             'vcodec':'avc1', 'acodec':'none'},
            {'format_id':'audio-high', 'url':'https://example.invalid/a', 'ext':'mp4', 'vcodec':'none',
             'acodec':None, 'audio_ext':'mp4', 'protocol':'m3u8_native'}]})
        _, plan = automatic_selection(c, 'video', 'mp4', 1080)
        self.assertEqual(plan['format'], 'video+audio-high')
        self.assertTrue(plan['expect_audio'])
        self.assertIsNone(c['formats'][1]['acodec'])
        self.assertFalse(c['formats'][0]['has_audio'])

    def test_missing_codec_without_declared_audio_role_is_not_invented(self):
        with self.assertRaises(ValueError):
            summarize({'id':'owned', 'formats':[{'format_id':'empty', 'url':'https://example.invalid/a',
                       'vcodec':'none', 'acodec':None, 'ext':'mp4', 'audio_ext':'none'}]})

    def test_original_first_and_only_known_error_falls_back(self):
        ydl = Mock()
        ydl.extract_info.side_effect = [WEB_ERROR, {'id': '826026805'}]
        info = extract_metadata(ydl, URL)
        self.assertEqual([c.args[0] for c in ydl.extract_info.call_args_list], [URL, PLAYER])
        self.assertEqual(info['horizonte_original_url'], URL)
        self.assertEqual(info['horizonte_extraction_url'], PLAYER)
        self.assertTrue(all(c.kwargs == {'download': False} for c in ydl.extract_info.call_args_list))

    def test_success_does_not_request_player(self):
        ydl = Mock(); ydl.extract_info.return_value = {'id': '826026805'}
        extract_metadata(ydl, URL)
        ydl.extract_info.assert_called_once_with(URL, download=False)

    def test_native_generic_auth_suggestions_do_not_block_known_public_fallback(self):
        from yt_dlp.utils import DownloadError, ExtractorError
        native = ExtractorError('The web client only works when logged-in. Use --cookies, '
                               '--cookies-from-browser, --username and --password, --netrc-cmd '
                               'or --netrc (vimeo) to provide account credentials.', expected=True)
        wrapped = DownloadError(str(native), (type(native), native, None))
        ydl = Mock(); ydl.extract_info.side_effect = [wrapped, {'id':'826026805'}]
        extract_metadata(ydl, URL)
        self.assertEqual([c.args[0] for c in ydl.extract_info.call_args_list], [URL, PLAYER])

    def test_hash_query_embed_and_unknown_urls_untouched(self):
        urls = [URL + '/privatehash', URL + '?h=hash', URL + '?autoplay=1', URL + '#t=30',
                PLAYER + '?h=hash', 'https://vimeo.com/channels/group/826026805',
                'https://example.org/826026805', 'https://vimeo.com.evil.test/826026805']
        for url in urls:
            with self.subTest(url=url):
                self.assertIsNone(player_fallback(url))
                ydl = Mock(); ydl.extract_info.side_effect = WEB_ERROR
                with self.assertRaises(RuntimeError): extract_metadata(ydl, url)
                ydl.extract_info.assert_called_once_with(url, download=False)

    def test_access_and_other_errors_never_fallback(self):
        for message in ('HTTP Error 401: Unauthorized', 'HTTP Error 403: Forbidden',
                        'HTTP Error 404: Not Found', 'DRM protected', 'no formats found',
                        'password required: ' + str(WEB_ERROR), 'private video: ' + str(WEB_ERROR)):
            with self.subTest(message=message):
                ydl = Mock(); ydl.extract_info.side_effect = RuntimeError(message)
                with self.assertRaises(RuntimeError): extract_metadata(ydl, URL)
                self.assertEqual(ydl.extract_info.call_count, 1)

    @patch('app.vimeo.time.sleep')
    def test_503_retries_same_route_only_once(self, sleep):
        ydl = Mock(); ydl.extract_info.side_effect = RuntimeError('HTTP Error 503: Unavailable')
        with self.assertRaisesRegex(RuntimeError, 'temporariamente'): extract_metadata(ydl, URL)
        self.assertEqual([c.args[0] for c in ydl.extract_info.call_args_list], [URL, URL])
        self.assertEqual(sleep.call_count, 10)

    @patch('app.vimeo.time.sleep')
    def test_fallback_plus_503_is_bounded(self, sleep):
        ydl = Mock(); ydl.extract_info.side_effect = [WEB_ERROR, RuntimeError('HTTP Error 503'), {'id':'826026805'}]
        extract_metadata(ydl, URL)
        self.assertEqual([c.args[0] for c in ydl.extract_info.call_args_list], [URL, PLAYER, PLAYER])

    @patch('app.vimeo.time.sleep')
    def test_cancel_during_retry(self, sleep):
        ydl = Mock(); ydl.extract_info.side_effect = RuntimeError('HTTP Error 503')
        cancelled = Mock(side_effect=[None, None, QueueCancelled()])
        with self.assertRaises(QueueCancelled): extract_metadata(ydl, URL, cancelled)
        self.assertEqual(ydl.extract_info.call_count, 1)

    def test_metadata_options_keep_headers_and_bound_native_retries(self):
        options = metadata_options({'http_headers': {'Referer': URL, 'Origin': 'https://vimeo.com'}, 'retries': 3})
        self.assertEqual(options['http_headers']['Referer'], URL)
        self.assertEqual(options['http_headers']['Origin'], 'https://vimeo.com')
        self.assertEqual(options['retries'], 0)
        self.assertEqual(options['extractor_retries'], 0)
        self.assertEqual(options['socket_timeout'], 15)
        self.assertFalse(options['ignoreerrors'])
        self.assertTrue(is_vimeo(PLAYER)); self.assertFalse(is_vimeo('https://vimeo.com.evil.test/123'))

    def test_optional_mpd_warning_with_valid_hls_keeps_catalog(self):
        events = []
        class Fake:
            def __init__(self, opts): self.opts = opts
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def extract_info(self, url, download=False):
                self.opts['logger'].warning('Failed to parse XML/MPD; valid HLS remains')
                return {'id':'826026805', 'title':'Owned HLS fixture', 'duration':1, 'formats':[
                    {'format_id':'hls1080', 'url':'https://example.invalid/owned.m3u8', 'protocol':'m3u8_native',
                     'height':1080, 'ext':'mp4', 'vcodec':'avc1', 'acodec':'mp4a.40.2'}]}
        with patch('yt_dlp.YoutubeDL', Fake), patch('app.worker.emit', lambda e, **v:events.append({'event':e, **v})):
            execute({'action':'analyze', 'url':URL})
        catalog = next(e['catalog'] for e in events if e['event']=='catalog')
        self.assertEqual(catalog['formats'][0]['height'], 1080)
        self.assertEqual(catalog['source_url'], URL)
        self.assertTrue(any(e['event']=='log' and 'XML/MPD' in e['message'] for e in events))

    def test_transfer_failure_does_not_reextract_or_fallback(self):
        events = []
        with patch('yt_dlp.YoutubeDL') as factory, patch('app.worker.emit', lambda e, **v:events.append(v)):
            ydl = factory.return_value.__enter__.return_value
            ydl.extract_info.return_value = {'id':'826026805'}
            ydl.process_ie_result.side_effect = RuntimeError('download interrupted')
            import tempfile
            with tempfile.TemporaryDirectory() as folder:
                with self.assertRaisesRegex(RuntimeError, 'download interrupted'):
                    execute({'action':'download', 'url':URL, 'destination':folder, 'kind':'video', 'container':'mp4',
                             'plan':{'format':'v+a', 'expect_video':True, 'expect_audio':True}})
            ydl.extract_info.assert_called_once_with(URL, download=False)
            self.assertEqual(ydl.process_ie_result.call_count, 1)
            ydl.params.update.assert_called_once_with(retries=3, fragment_retries=3)


if __name__ == '__main__': unittest.main()
