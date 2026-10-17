import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.catalog import summarize, available_formats, download_plan, validate_url
from app.storage import Store


def fixture():
    return summarize({'id': 'owned', 'title': 'Teste', 'formats': [
        {'format_id': '4k', 'url': 'https://example.org/v', 'ext': 'mp4', 'height': 2160, 'fps': 60, 'vcodec': 'av01', 'acodec': 'none'},
        {'format_id': '8k', 'url': 'https://example.org/v', 'ext': 'webm', 'height': 4320, 'fps': 30, 'vcodec': 'vp9', 'acodec': 'none'},
        {'format_id': '720', 'url': 'https://example.org/v', 'ext': 'mp4', 'height': 720, 'fps': 30, 'vcodec': 'avc1', 'acodec': 'mp4a'},
        {'format_id': 'aac', 'url': 'https://example.org/a', 'ext': 'm4a', 'vcodec': 'none', 'acodec': 'mp4a.40.3', 'abr': 128},
        {'format_id': 'opus', 'url': 'https://example.org/a', 'ext': 'webm', 'vcodec': 'none', 'acodec': 'opus', 'abr': 160},
        {'format_id': 'protected', 'url': 'https://example.org/x', 'height': 1080, 'has_drm': True},
    ]})


class PlanningTests(unittest.TestCase):
    def test_real_qualities_only_and_drm_excluded(self):
        catalog = fixture()
        self.assertEqual([f['height'] for f in available_formats(catalog, 'video', 'mkv')], [4320, 2160, 720])
        self.assertEqual(available_formats(catalog, 'video', 'mkv', 1440), [])

    def test_mp4_filters_vp9_and_selects_aac(self):
        catalog = fixture()
        selected = available_formats(catalog, 'video', 'mp4')[0]
        self.assertEqual(selected['format_id'], '4k')
        plan = download_plan(catalog, selected, 'video', 'mp4')
        self.assertEqual(plan['format'], '4k+aac')
        self.assertTrue(plan['expect_audio'])

    def test_mkv_can_keep_vp9_opus_without_transcoding(self):
        catalog = fixture()
        selected = available_formats(catalog, 'video', 'mkv')[0]
        self.assertEqual(download_plan(catalog, selected, 'video', 'mkv')['format'], '8k+opus')

    def test_incompatible_mp4_audio_does_not_silently_drop_sound(self):
        catalog = fixture()
        catalog['formats'] = [f for f in catalog['formats'] if f['format_id'] != 'aac']
        with self.assertRaisesRegex(ValueError, 'AAC'):
            download_plan(catalog, catalog['formats'][0], 'video', 'mp4')

    def test_muxed_source_not_downloaded_twice(self):
        catalog = fixture()
        selected = next(f for f in catalog['formats'] if f['format_id'] == '720')
        self.assertEqual(download_plan(catalog, selected, 'video', 'mp4')['format'], '720')

    def test_audio_does_not_expect_video_in_output(self):
        catalog = fixture()
        selected = available_formats(catalog, 'audio', 'mp3')[0]
        self.assertEqual(selected['format_id'], 'opus')
        self.assertFalse(download_plan(catalog, selected, 'audio', 'mp3')['expect_video'])

    def test_rejects_playlist_and_live(self):
        for info in ({'_type': 'playlist', 'entries': []}, {'is_live': True}):
            with self.assertRaises(ValueError): summarize(info)

    def test_direct_mp4_keeps_unknown_metadata_unknown(self):
        catalog = summarize({'title': 'Direct', 'url': 'https://example.org/owned.mp4', 'ext': 'mp4', 'format_id': 'http'})
        selected = available_formats(catalog, 'video', 'mp4')[0]
        self.assertIsNone(selected['height'])
        self.assertIsNone(selected['vcodec'])

    def test_rejects_credentials_and_non_web_schemes(self):
        for value in ('file:///C:/file', 'https://name:password@example.org', 'broken', 'ftp://example.org'):
            with self.assertRaises(ValueError): validate_url(value)

    def test_persist_unicode_settings_and_download_result(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'DOWNLOADER_DATA': directory}):
            store = Store()
            store.set('destination', 'C:/Vídeos/João')
            store.record('Ação', 'C:/Vídeos/a.mp4', {'decoded_without_errors': True})
            store.db.close()
            store = Store()
            self.assertEqual(store.get('destination'), 'C:/Vídeos/João')
            self.assertEqual(store.db.execute('SELECT COUNT(*) FROM downloads').fetchone()[0], 1)
            store.db.close()
            self.assertTrue((Path(directory) / 'downloads.sqlite3').exists())


if __name__ == '__main__': unittest.main()
