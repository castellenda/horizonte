import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from app.vimeo import normalize_url, extract_metadata
from app.worker import execute
from app import transcription

SIMPLE = 'https://vimeo.com/826026805'
SHARED = SIMPLE + '?fi=pl&fe=sh'
PLAYER = 'https://player.vimeo.com/video/826026805'


def fixture():
    return dict(id='826026805',title='Owned fixture',duration=1,formats=[dict(
        format_id='owned',url='https://example.invalid/media',height=360,
        ext='mp4',vcodec='avc1',acodec='mp4a.40.2')])


class VimeoURLs(unittest.TestCase):
    def test_exact_reported_url_becomes_simple_url_before_native_call(self):
        self.assertEqual(normalize_url('https://vimeo.com/826026805?fi=pl&fe=sh'),
                         'https://vimeo.com/826026805')
        logs=[];ydl=Mock();ydl.extract_info.return_value=fixture()
        extract_metadata(ydl,SHARED,log=logs.append)
        ydl.extract_info.assert_called_once_with(SIMPLE,download=False)
        self.assertIn('Destino efetivo yt-dlp Vimeo: '+SIMPLE,logs)
    def test_only_observed_sharing_pairs_are_removed(self):
        for suffix in ('?fi=pl&fe=sh','?fe=sh&fi=pl','?fi=pl','?fe=sh','?fi=pl&fi=pl&fe=sh'):
            self.assertEqual(normalize_url(SIMPLE+suffix),SIMPLE)
        self.assertEqual(normalize_url('https://www.vimeo.com/826026805/?fi=pl&fe=sh'),
                         'https://www.vimeo.com/826026805/')

    def test_unknown_values_and_encoded_names_are_preserved(self):
        for suffix in ('?fi=private&fe=unknown','?FI=pl&FE=sh','?%66i=pl&f%65=sh'):
            self.assertEqual(normalize_url(SIMPLE+suffix),SIMPLE+suffix)

    def test_access_fields_duplicates_and_fragments_are_not_reencoded(self):
        query='h=abc%2Fdef&token=A+B%2bC&sig=x%3Dy&x=1&x=2&empty=&bare'
        url=SIMPLE+'?fi=pl&'+query+'&fe=sh#t=30s'
        self.assertEqual(normalize_url(url),SIMPLE+'?'+query+'#t=30s')
        self.assertEqual(normalize_url(normalize_url(url)),normalize_url(url))

    def test_player_unlisted_paths_credentials_ports_and_other_platforms_untouched(self):
        for base in (PLAYER, SIMPLE+'/abc1234567', 'https://vimeo.com/channels/test/826026805',
                     'https://vimeo.com.evil.test/826026805','https://evil.vimeo.com/826026805',
                     'https://youtube.com/watch','https://x.com/u/status/826026805',
                     'https://user@vimeo.com/826026805','https://vimeo.com:443/826026805',
                     'ftp://vimeo.com/826026805'):
            url=base+'?fi=pl&fe=sh&h=abc'
            self.assertEqual(normalize_url(url),url)

    def test_success_never_requests_unnormalized_url(self):
        ydl=Mock();ydl.extract_info.return_value=fixture()
        info=extract_metadata(ydl,SHARED)
        ydl.extract_info.assert_called_once_with(SIMPLE,download=False)
        self.assertEqual(info['horizonte_original_url'],SHARED)
        self.assertEqual(info['horizonte_extraction_url'],SIMPLE)

    def test_shared_and_simple_have_identical_metadata_formats_and_routes(self):
        results=[]
        for url in (SHARED,SIMPLE):
            ydl=Mock();ydl.extract_info.side_effect=[RuntimeError('The web client only works when logged-in'),fixture()]
            info=extract_metadata(ydl,url)
            self.assertEqual([c.args[0] for c in ydl.extract_info.call_args_list],[SIMPLE,PLAYER])
            self.assertEqual(info.pop('horizonte_original_url'),url)
            results.append(info)
        self.assertEqual(*results)

    def test_access_query_still_disables_player_conversion_and_logs_no_token(self):
        url=SHARED+'&h=secret-not-for-logs'
        ydl=Mock();ydl.extract_info.side_effect=RuntimeError('The web client only works when logged-in')
        logs=[]
        with self.assertRaises(RuntimeError):extract_metadata(ydl,url,log=logs.append)
        ydl.extract_info.assert_called_once_with(SIMPLE+'?h=secret-not-for-logs',download=False)
        self.assertNotIn('secret-not-for-logs',' '.join(logs))

    def test_analysis_worker_keeps_original_catalog_identity(self):
        events=[]
        with patch('yt_dlp.YoutubeDL') as factory, patch('app.worker.emit',lambda name,**v:events.append(dict(event=name,**v))):
            ydl=factory.return_value.__enter__.return_value
            ydl.extract_info.return_value=fixture()
            execute(dict(action='analyze',url=SHARED,scope='video'))
        ydl.extract_info.assert_called_once_with(SIMPLE,download=False)
        catalog=next(e['catalog'] for e in events if e['event']=='catalog')
        self.assertEqual(catalog['source_url'],SHARED)
        self.assertEqual(catalog['extraction_url'],SIMPLE)

    def test_queue_download_reuses_metadata_and_keeps_transfer_failure_terminal(self):
        for action in ('queued_download','download'):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as folder, patch('yt_dlp.YoutubeDL') as factory, patch('app.worker.emit'):
                ydl=factory.return_value.__enter__.return_value
                ydl.extract_info.return_value=fixture()
                ydl.process_ie_result.side_effect=RuntimeError('owned transfer stop')
                with self.assertRaisesRegex(RuntimeError,'owned transfer stop'):
                    execute(dict(action=action,url=SHARED,kind='video',container='mp4',height=360,destination=folder,
                                 plan=dict(format='owned',expect_video=True,expect_audio=True)))
                ydl.extract_info.assert_called_once_with(SIMPLE,download=False)
                self.assertEqual(ydl.process_ie_result.call_count,1)

    def test_transcription_analysis_uses_same_normalization(self):
        with tempfile.TemporaryDirectory() as folder, patch('yt_dlp.YoutubeDL') as factory:
            ydl=factory.return_value.__enter__.return_value
            ydl.extract_info.return_value=fixture()
            path,metadata=transcription.extract_audio(dict(action='analyze',url=SHARED),Path(folder),lambda *a,**k:None,lambda:None)
        ydl.extract_info.assert_called_once_with(SIMPLE,download=False)
        self.assertIsNone(path);self.assertEqual(metadata['title'],'Owned fixture')
        ydl.process_ie_result.assert_not_called()

    def test_transcription_transfer_reuses_normalized_metadata(self):
        with tempfile.TemporaryDirectory() as folder, patch('yt_dlp.YoutubeDL') as factory:
            ydl=factory.return_value.__enter__.return_value
            ydl.extract_info.return_value=fixture()
            ydl.process_ie_result.side_effect=RuntimeError('owned transfer stop')
            with self.assertRaisesRegex(RuntimeError,'owned transfer stop'):
                transcription.extract_audio(dict(action='transcribe',url=SHARED),Path(folder),lambda *a,**k:None,lambda:None)
        ydl.extract_info.assert_called_once_with(SIMPLE,download=False)
        self.assertEqual(ydl.process_ie_result.call_count,1)
