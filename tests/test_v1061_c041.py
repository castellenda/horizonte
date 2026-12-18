"""v1.0.6.1 c041 - after testing c040 (02/12): the sticker preview stayed on the cover (YouTube refused the address
given straight to the player, 403), and the sticker could not be shorter than 10 s.
Now the preview is a light local copy of the stretch around the window (worker 'preview_clip': yt-dlp + FFmpeg with
the site's headers), and the sticker is 1 to 10 s: the sides of the window can be pulled, and the end can be typed."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tests.test_v106 as base


class Pure(unittest.TestCase):
    def test_span_inside_video(self):
        from app.sticker_preview import span_for, SPAN
        self.assertEqual(span_for(100, 600), (0.0, 600.0))          # up to 20 min: the whole light video, once
        self.assertEqual(span_for(3, 19), (0.0, 19.0))
        self.assertEqual(span_for(2000, 3600), (1995.0, 1995.0 + SPAN))   # longer: a stretch around the window
        a, b = span_for(3595, 3600); self.assertEqual(b, 3600.0); self.assertEqual(a, 3600 - SPAN)

    def test_own_youtubedl_for_the_format(self):
        # yt-dlp reads 'format' when created: the preview builds its own (c041 probe: changing it later gave 4K)
        from app import sticker_preview
        seen = {}
        class Fake:
            def __init__(self, params): seen.update(params)
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def extract_info(self, url, download): pass
        with patch('yt_dlp.YoutubeDL', Fake):
            sticker_preview.run({'format_sort': ['res'], 'quiet': True}, 'u', format='X')
        self.assertEqual(seen['format'], 'X'); self.assertNotIn('format_sort', seen)

    def test_preview_command_has_headers_and_accurate_cut(self):
        from app.sticker_preview import preview_command
        command = preview_command('ffmpeg', [('https://v', {'User-Agent': 'UA', 'Referer': 'r'}), ('https://a', {})], 95, 135, 'o.mp4')
        text = ' '.join(command)
        self.assertIn('-user_agent UA', text); self.assertIn('Referer: r', text)
        self.assertEqual(command.count('-ss'), 2); self.assertIn('-map 1:a:0?', text); self.assertIn('-t 40.000', text)

    def test_sticker_length_in_command(self):
        from app.sticker import Frame, sticker_command
        self.assertIn('4.00', sticker_command('ffmpeg', 'a', 'b', Frame(), 1920, 1080, length=4))
        self.assertIn('5.00', sticker_command('ffmpeg', 'a', 'b', Frame(), 1920, 1080, length=30))   # c044: never more than 5
        self.assertIn('1.00', sticker_command('ffmpeg', 'a', 'b', Frame(), 1920, 1080, length=.2))

    @unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg')
    def test_preview_cut_is_small_and_exact(self):
        from app.sticker_preview import preview_command
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / 's.mp4'; out = Path(folder) / 'o.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=1280x720:rate=30', '-f', 'lavfi', '-i', 'sine',
                            '-t', '30', '-c:v', 'libx264', '-g', '300', '-c:a', 'aac', '-shortest', str(src)], check=True)
            subprocess.run(preview_command('ffmpeg', [(str(src), {})], 12, 20, out), check=True)
            info = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=height:format=duration', '-of', 'csv=p=0', str(out)],
                                  capture_output=True, text=True).stdout.split()
            self.assertIn('360', info); self.assertAlmostEqual(float(info[-1]), 8.0, delta=.2)


class Editor(base.Base):
    def ready(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): p.send()
        self.catalog(w, 600)
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        return w, p

    def test_shorter_sticker(self):
        w, p = self.ready(); e = p.sticker
        e.set_start(100); e.typed_end(104.0)
        self.assertEqual((e.start, e.length), (100.0, 4.0)); self.assertEqual(e.length_pill.text(), '4 s')
        e.typed_end(130.0); self.assertEqual(e.length, 5.0)               # c044: never more than 5
        e.set_range(100, 100.2); self.assertEqual(e.length, 1.0)         # never less than 1
        e.set_range(100, 104)
        p.prepare_sticker_download(); self.assertEqual(p.clip_values(), (100.0, 104.0))

    def test_timeline_sides(self):
        # c045: the film (grips at the window's sides; 48 points per second)
        w, p = self.ready(); e = p.sticker; t = e.timeline; t.resize(600, t.height())
        e.set_start(200)
        t.grab = ('right', 0.0, e.start, e.length, t.window_x()); t.drag(-t.PX)
        self.assertAlmostEqual(e.length, 4.0, places=2)
        t.grab = ('left', 0.0, e.start, e.length, t.window_x()); t.drag(2 * t.PX)
        self.assertAlmostEqual(e.start, 202.0, places=2); self.assertAlmostEqual(e.end(), 204.0, places=2)
        t.grab = ('left', 0.0, e.start, e.length, t.window_x()); t.drag(-50 * t.PX)
        self.assertAlmostEqual(e.end() - e.start, 5.0, places=2)    # pulled far: stays 5 s

    def test_preview_uses_a_local_file(self):
        w, p = self.ready(); e = p.sticker; e.url = 'https://www.youtube.com/watch?v=abcdefghijk'
        with patch('app.sticker.PreviewFetcher') as fetcher:
            e.fetch()
        # c046: a 10-minute video - the whole light video behind, a quick 20 s stretch around the window first
        self.assertEqual(fetcher.call_count, 2)
        whole, quick = fetcher.call_args_list[0][0], fetcher.call_args_list[1][0]
        self.assertEqual(whole[1:3], (0.0, 600.0)); self.assertTrue(str(whole[3]).endswith('.mp4'))
        self.assertEqual(quick[1:3], (0.0, 20.0)); self.assertTrue(str(quick[3]).endswith('.mp4'))
        e.chunk = (95.0, 135.0, '/tmp/x.mp4'); e.set_start(100, seek=False); self.assertTrue(e.covered())
        e.set_start(300, seek=False); self.assertFalse(e.covered())
        self.assertTrue(e.preparing)   # c042: the notice is on the preview itself


if __name__ == '__main__':
    unittest.main()
