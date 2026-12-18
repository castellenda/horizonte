"""v1.0.6.1 c040 - canvas "Figurinha com som — como fica no app" (approved 01/12).

"Baixar como" is a menu with Vídeo, Áudio and Figurinha. Figurinha opens the sticker editor (10 seconds, the preview
streamed from the site, the square frame and the zoom), the card shows "Como cabe" and "Som", and "Criar figurinha"
downloads only those 10 seconds and turns them into a 512 x 512 MP4 with sound."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import tests.test_v106 as base


class Pure(unittest.TestCase):
    def test_square_stays_inside_the_picture(self):
        from app.sticker import Frame
        left, top, side = Frame(.0, .0, 1.0).square(1920, 1080)
        self.assertEqual((left, top, side), (0.0, 0.0, 1080.0))
        left, top, side = Frame(1.0, 1.0, 2.0).square(1920, 1080)
        self.assertEqual(side, 540.0); self.assertEqual(left + side, 1920.0); self.assertEqual(top + side, 1080.0)

    def test_command_crop_and_sound(self):
        from app.sticker import Frame, sticker_command
        command = sticker_command('ffmpeg', 'a.mp4', 'b.mp4', Frame(.5, .5, 1.0), 1920, 1080, sound=True, encoder='libx264')
        text = ' '.join(command)
        self.assertIn('scale=512:512', text); self.assertIn('-t 5.00', text); self.assertIn('-c:a aac', text)
        self.assertIn('+faststart', text)
        quiet = sticker_command('ffmpeg', 'a.mp4', 'b.mp4', Frame(fit=True), 1920, 1080, sound=False, encoder='mpeg4')
        self.assertIn('-an', quiet); self.assertIn('boxblur', ' '.join(quiet))

    def test_sticker_name_never_overwrites(self):
        from app.sticker import sticker_path
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / 'Vídeo.mp4'
            first = sticker_path(clip); self.assertEqual(first.name, 'Vídeo (figurinha).mp4')
            first.write_bytes(b'x'); self.assertEqual(sticker_path(clip).name, 'Vídeo (figurinha 2).mp4')

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg')
    def test_real_conversion_is_square_with_sound(self):
        from app.sticker import Frame, probe_size, sticker_command
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / 'c.mp4'; out = Path(folder) / 'o.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=1280x720:rate=30', '-f', 'lavfi', '-i', 'sine=frequency=440',
                            '-t', '12', '-c:v', 'libx264', '-c:a', 'aac', '-shortest', str(clip)], check=True)
            for frame in (Frame(.3, .5, 1.6), Frame(fit=True)):
                subprocess.run(sticker_command('ffmpeg', clip, out, frame, 1280, 720, True, 'libx264'), check=True)
                self.assertEqual(probe_size('ffprobe', out), (512, 512))
                streams = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type:format=duration', '-of', 'csv=p=0', str(out)],
                                         capture_output=True, text=True).stdout
                self.assertIn('audio', streams); self.assertLessEqual(float(streams.strip().splitlines()[-1]), 10.2)


class Page(base.Base):
    def ready(self, duration=600):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): p.send()
        self.catalog(w, duration)
        return w, p

    def test_menu_has_three_kinds_and_follows_the_window(self):
        w, p = self.ready()
        self.assertEqual([p.kind_combo.itemText(i) for i in range(3)], ['Vídeo', 'Áudio', 'Figurinha'])
        p.kind_segments.pick(1); self.assertEqual(p.kind_combo.currentIndex(), 1); self.assertEqual(p.kind_button.text(), 'Áudio')
        p.kind_combo.setCurrentIndex(0); self.assertEqual(w.kind.currentData(), 'video')

    def test_figurinha_mode(self):
        w, p = self.ready()
        with patch('app.sticker.StickerEditor.open_preview'):
            p.kind_combo.setCurrentIndex(2)
        self.assertTrue(p.sticker_mode); self.assertEqual(w.kind.currentData(), 'video')
        self.assertFalse(p.sticker.isHidden()); self.assertTrue(p.trim_card.isHidden())
        self.assertFalse(p.fit_cell.isHidden()); self.assertFalse(p.sound_cell.isHidden())
        for cell in p.option_cells[1:4]: self.assertTrue(cell.isHidden())
        self.assertTrue(p.queue_button.isHidden()); self.assertEqual(p.start_button.text(), 'Criar figurinha')
        self.assertEqual(p.sticker.end_field.text(), '0:05:00')   # c044: 5 s; c045: timecode
        p.sticker.typed(197.0); self.assertEqual(p.sticker.start, 197.0); self.assertEqual(p.sticker.end_field.text(), '3:22:00')
        p.sticker.typed(None); self.assertFalse(p.sticker.warning.isHidden())
        p.sticker.set_start(9999); self.assertEqual(p.sticker.start, 595.0)   # never past the end
        p.fit_combo.setCurrentIndex(1); self.assertTrue(p.sticker.frame.fit)
        p.kind_combo.setCurrentIndex(0)
        self.assertFalse(p.sticker_mode); self.assertTrue(p.sticker.isHidden()); self.assertFalse(p.queue_button.isHidden())
        self.assertEqual(p.start_button.text(), 'Baixar')

    def test_new_video_leaves_sticker_mode(self):
        w, p = self.ready()
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        p.composer.field.setText('https://www.youtube.com/watch?v=zyxwvutsrqp')
        with self.fake_start(w): p.send()
        self.catalog(w)
        self.assertFalse(p.sticker_mode); self.assertTrue(p.sticker.isHidden())

    def test_criar_downloads_only_ten_seconds_in_mp4(self):
        w, p = self.ready()
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        p.sticker.set_start(200)
        p.prepare_sticker_download()
        self.assertEqual(w.partial_controls.mode.currentIndex(), 1); self.assertEqual(p.clip_values(), (200.0, 205.0))
        self.assertEqual(w.container.currentData(), 'mp4'); self.assertTrue(p.trim_card.isHidden())

    def test_finished_clip_becomes_sticker(self):
        w, p = self.ready()
        ex = p.ex
        from app.sticker import Frame
        ex.sticker = {'frame': Frame(), 'sound': True}
        made = MagicMock()
        with patch('app.sticker.StickerMaker', return_value=made):
            ex.finished({'path': '/tmp/x.mp4', 'status': 'completed'})
        made.start.assert_called_once(); self.assertEqual(ex.state, 'making')
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / 'x.mp4'; clip.write_bytes(b'a'); out = Path(folder) / 'x (figurinha).mp4'; out.write_bytes(b'b' * 10)
            ex.sticker_made(str(clip), str(out))
            self.assertFalse(clip.exists()); self.assertTrue(out.exists())
        self.assertEqual(ex.state, 'done'); self.assertIn('Figurinha criada', ex.done_text.text()); self.assertIsNone(ex.player)

    def test_playlist_has_no_figurinha(self):
        w, p = self.ready()
        p.set_playlist_mode(True)
        self.assertFalse(p.kind_combo.model().item(2).isEnabled())
        p.set_playlist_mode(False)
        self.assertTrue(p.kind_combo.model().item(2).isEnabled())


class Worker(unittest.TestCase):
    def test_preview_clip_action_exists(self):
        source = (Path(__file__).resolve().parent.parent / 'app' / 'worker.py').read_text(encoding='utf-8')
        self.assertIn("job['action'] == 'preview_clip'", source); self.assertIn("emit('preview'", source)


if __name__ == '__main__':
    unittest.main()
