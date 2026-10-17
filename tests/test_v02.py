import os
import tempfile
import unittest
from pathlib import Path
from app.catalog import (automatic_selection, available_resolutions, download_plan,
                         resolution_label, summarize)
from app.desktop import reveal_file
from app.progress import TransferProgress


def source():
    # The fixture emulates yt-dlp's ascending quality order, with deliberately
    # misleading file sizes to make sure selection is not based on size alone.
    return summarize({'title': 'Own test', 'formats': [
        {'format_id': 'aac', 'url': 'https://example.org/a', 'ext': 'm4a', 'vcodec': 'none', 'acodec': 'mp4a.40.3', 'abr': 128},
        {'format_id': 'opus', 'url': 'https://example.org/a', 'ext': 'webm', 'vcodec': 'none', 'acodec': 'opus', 'abr': 160},
        {'format_id': '720', 'url': 'https://example.org/v', 'ext': 'mp4', 'height': 720, 'fps': 30, 'vcodec': 'avc1', 'acodec': 'none'},
        {'format_id': '1080large', 'url': 'https://example.org/v', 'ext': 'mp4', 'height': 1080, 'fps': 30, 'vcodec': 'avc1', 'acodec': 'none', 'filesize': 999999999},
        {'format_id': '1080best', 'url': 'https://example.org/v', 'ext': 'mp4', 'height': 1080, 'fps': 60, 'vcodec': 'av01', 'acodec': 'none', 'filesize': 10000},
        {'format_id': '4k', 'url': 'https://example.org/v', 'ext': 'webm', 'height': 2160, 'fps': 30, 'vcodec': 'vp9', 'acodec': 'none'},
    ]})


class SelectionTests(unittest.TestCase):
    def test_unique_real_resolutions_and_container_compatibility(self):
        catalog = source()
        self.assertEqual(available_resolutions(catalog, 'mkv'), [2160, 1080, 720])
        self.assertEqual(available_resolutions(catalog, 'mp4'), [1080, 720])
        self.assertNotIn(4320, available_resolutions(catalog, 'mkv'))
        self.assertEqual(resolution_label(2160), '4K — 2160p')

    def test_best_and_explicit_resolution_respect_source_quality_rank(self):
        catalog = source()
        self.assertEqual(automatic_selection(catalog, 'video', 'mkv')[1]['format'], '4k+opus')
        self.assertEqual(automatic_selection(catalog, 'video', 'mp4', 1080)[1]['format'], '1080best+aac')
        self.assertEqual(automatic_selection(catalog, 'video', 'mp4', 720)[1]['format'], '720+aac')
        with self.assertRaises(ValueError): automatic_selection(catalog, 'video', 'mp4', 4320)

    def test_manual_format_is_preserved_and_audio_is_combined(self):
        catalog = source()
        selected = next(f for f in catalog['formats'] if f['format_id'] == '1080large')
        self.assertEqual(download_plan(catalog, selected, 'video', 'mp4')['format'], '1080large+aac')

    def test_incompatible_manual_choice_is_explained(self):
        catalog = source()
        with self.assertRaisesRegex(ValueError, 'MKV'):
            download_plan(catalog, catalog['formats'][-1], 'video', 'mp4')
        with self.assertRaisesRegex(ValueError, 'áudio'):
            download_plan(catalog, catalog['formats'][-1], 'audio', 'mp3')

    def test_no_silent_loss_of_audio_when_only_muxed_audio_exists(self):
        catalog = summarize({'title': 'Own', 'formats': [
            {'format_id': 'muxed', 'url': 'https://example.org/v', 'ext': 'mp4', 'height': 720, 'vcodec': 'avc1', 'acodec': 'mp4a'},
            {'format_id': 'silent', 'url': 'https://example.org/v', 'ext': 'mp4', 'height': 1080, 'vcodec': 'avc1', 'acodec': 'none'}]})
        self.assertEqual(available_resolutions(catalog, 'mkv'), [720])
        self.assertEqual(automatic_selection(catalog, 'video', 'mkv')[1]['format'], 'muxed')


class ProgressTests(unittest.TestCase):
    def test_two_tracks_do_not_reset_progress_and_eta_accounts_for_both(self):
        transfer = TransferProgress([{'id': 'v', 'size': 900}, {'id': 'a', 'size': 100}])
        first = transfer.update('v', 900, 900, 'finished', 100, 0)
        second = transfer.update('a', 50, 100, 'downloading', 100, 1)
        self.assertEqual(first['percent'], 90)
        self.assertEqual(second['percent'], 95)
        self.assertEqual(second['overall_downloaded'], 950)
        self.assertEqual(second['overall_eta'], .5)

    def test_unknown_size_does_not_fabricate_total_or_overall_eta(self):
        transfer = TransferProgress([{'id': 'v'}, {'id': 'a'}])
        result = transfer.update('v', 100, 200, 'downloading', 10, 10)
        self.assertTrue(result['percent_estimated'])
        self.assertEqual(result['overall_total'], 0)
        self.assertIsNone(result['overall_eta'])


class RevealTests(unittest.TestCase):
    def test_real_final_path_is_passed_as_an_argument_with_spaces_and_commas(self):
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / 'Vídeo final, remuxado.mkv'; file.write_bytes(b'test')
            calls = []
            reveal_file(file, runner=lambda arguments: calls.append(arguments))
            self.assertEqual(calls[0][1:], ['/select,', str(file.resolve())])
            self.assertTrue(calls[0][0].lower().endswith('explorer.exe'))

    def test_missing_file_does_not_launch_explorer(self):
        calls = []
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                reveal_file(Path(temp) / 'deleted.mp4', runner=lambda args: calls.append(args))
        self.assertEqual(calls, [])
