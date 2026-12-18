"""v1.0.6.1 c042 - canvas "Figurinha — prévia com controle" (approved 02/12, discreet version).
One notice while the preview is prepared ("Preparando a prévia", a ring that fills with the download and turns until the
video really moves); a thin player under the preview (play/pause, back to start, the stretch, time, repeat as a symbol);
the zoom standing at the right of the preview; the space bar plays and pauses."""
import unittest
from unittest.mock import MagicMock, patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtCore import QEvent

import tests.test_v106 as base


class Hook(unittest.TestCase):
    def test_progress_picture_then_sound(self):
        from app.sticker_preview import progress_hook
        seen = []; hook = progress_hook(seen.append)
        hook({'status': 'downloading', 'filename': 'v', 'downloaded_bytes': 50, 'total_bytes': 100})
        hook({'status': 'downloading', 'filename': 'v', 'downloaded_bytes': 50, 'total_bytes': 100})   # same number: once
        hook({'status': 'downloading', 'filename': 'v', 'downloaded_bytes': 100, 'total_bytes': 100})
        hook({'status': 'downloading', 'filename': 'a', 'downloaded_bytes': 100, 'total_bytes': 100})
        hook({'status': 'finished', 'filename': 'a'})
        self.assertEqual(seen, [45, 90, 99])


class Player(base.Base):
    def ready(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): p.send()
        self.catalog(w, 600)
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        return w, p, p.sticker

    def fake_player(self, e, position=0):
        e.player = MagicMock(); e.player.position.return_value = position; e.chunk = (0.0, 600.0, '/tmp/p.mp4')

    def test_preparing_disables_the_player(self):
        w, p, e = self.ready(); e.url = 'u'
        with patch('app.sticker.PreviewFetcher'): e.fetch()
        self.assertTrue(e.preparing); self.assertEqual(e.play_button.kind, 'spin')
        self.assertFalse(e.track.isEnabled()); self.assertFalse(e.repeat_button.isEnabled())
        e.fetcher.progress = None
        e.prep_percent = 42; e.stage.repaint()   # paints the ring with the percent without error

    def test_notice_stays_until_the_video_moves(self):
        w, p, e = self.ready(); e.playing = True;  # c053: the preview now starts paused (these check playing)
        e.preparing = True; e.fetcher = None; self.fake_player(e, 0)
        e.wait_from = 0
        from PySide6.QtGui import QImage
        frame = MagicMock(); frame.toImage.return_value = QImage(16, 9, QImage.Format.Format_RGB32)
        e.frame_arrived(frame); self.assertTrue(e.preparing)          # a picture, but the video has not moved
        e.player.position.return_value = 200; e.frame_arrived(frame); self.assertFalse(e.preparing)

    def test_play_pause_space_and_start(self):
        w, p, e = self.ready(); e.playing = True;  # c053: the preview now starts paused (these check playing)
        self.fake_player(e, 3000); e.set_start(0, seek=False)
        self.assertTrue(e.playing); e.toggle(); self.assertFalse(e.playing); e.player.pause.assert_called()
        self.assertEqual(e.play_button.kind, 'play'); self.assertIn('Pausado em 0:03', e.badge_text())
        e.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier, ' '))
        self.assertTrue(e.playing)
        e.to_start(); e.player.setPosition.assert_called_with(0)
        e.scrub(.5); e.player.setPosition.assert_called_with(2500)
        # c046: the clock shows the video's timecode (where it is / where the trecho ends)
        self.assertEqual(e.clock.text(), '0:03:00 <span style="color:rgba(255,255,255,.42)">/ 0:05:00</span>')

    def test_repeat_off_stops_at_the_end(self):
        w, p, e = self.ready(); e.playing = True;  # c053: the preview now starts paused (these check playing)
        self.fake_player(e, 5500); e.set_start(0, seek=False)
        e.keep_in_loop(); e.player.setPosition.assert_called_with(0); self.assertFalse(e.ended)   # repeat on: loops
        e.toggle_repeat(); self.assertFalse(e.repeat_button.on)
        e.keep_in_loop(); self.assertTrue(e.ended); self.assertEqual(e.badge_text(), 'Fim do trecho')
        e.toggle(); self.assertFalse(e.ended); self.assertTrue(e.playing)

    def test_zoom_on_the_right(self):
        w, p, e = self.ready()
        e.zoom_in.click(); self.assertAlmostEqual(e.frame.zoom, 1.55)
        e.zoom_track.moved(1.0); self.assertEqual(e.zoom.value(), 250)
        p.fit_combo.setCurrentIndex(1); self.assertTrue(e.zoom_track.isHidden())


class Hint(base.Base):
    def test_line_under_the_player_is_hidden(self):
        from app.sticker import StickerEditor
        e = StickerEditor(684); e.show(); self.assertTrue(e.hint.isHidden())
        e.set_fit(True); self.assertTrue(e.hint.isHidden())


if __name__ == '__main__':
    unittest.main()
