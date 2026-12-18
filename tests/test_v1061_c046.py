"""v1.0.6.1 c046 (02/12) - approved on the canvas: the film's grips as white pills on the edges (option C), the player
inside the preview (option B), the needle's label ("tocando" only while playing), the square resized by its sides, the
preview never restarted by moving the seconds and shown first as a quick stretch (the whole video behind), and the
transcription's selection that no longer shows the hidden time/speaker headers."""
import unittest
from unittest.mock import MagicMock, patch

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QPalette
from PySide6.QtWidgets import QApplication

import tests.test_v106 as base


def press(widget, kind, x, y):
    return QMouseEvent(kind, QPointF(x, y), widget.mapToGlobal(QPointF(x, y)), Qt.MouseButton.LeftButton,
                       Qt.MouseButton.LeftButton if kind != QEvent.Type.MouseButtonRelease else Qt.MouseButton.NoButton,
                       Qt.KeyboardModifier.NoModifier)


class Spans(unittest.TestCase):
    def test_quick_stretch_is_never_the_whole_video(self):
        from app.sticker_preview import quick_span, SPAN
        self.assertEqual(quick_span(0, 600), (0.0, SPAN))
        self.assertEqual(quick_span(100, 600), (95.0, 115.0))
        a, b = quick_span(590, 600); self.assertEqual((a, b), (580.0, 600.0)); self.assertGreater(a, 0)
        a, b = quick_span(0, 20.5); self.assertLess(b, 20.5)   # from 0 it stops short of the end (the worker cuts it)


class Sticker(base.Base):
    def ready(self, total=600):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.youtube.com/watch?v=abcdefghijk')
        with self.fake_start(w): p.send()
        self.catalog(w, total)
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        e = p.sticker; e.url = 'https://www.youtube.com/watch?v=abcdefghijk'
        return w, p, e

    def test_moving_the_seconds_does_not_restart_the_download(self):
        w, p, e = self.ready()
        with patch('app.sticker.PreviewFetcher') as fetcher:
            fetcher.side_effect = lambda url, a, b, *rest: MagicMock(a=a, b=b, target=str(rest[0]))
            e.fetch(); self.assertEqual(fetcher.call_count, 2)            # whole behind + quick stretch
            quick = e.fetcher
            e.set_start(3, seek=False); e.fetch()                         # still inside the quick stretch
            self.assertIs(e.fetcher, quick); self.assertEqual(fetcher.call_count, 2); quick.cancel.assert_not_called()
            whole = e.whole_fetcher
            e.set_start(300, seek=False); e.fetch()                       # outside: a new quick stretch...
            self.assertEqual(fetcher.call_count, 3); quick.cancel.assert_called()
            self.assertIs(e.whole_fetcher, whole); whole.cancel.assert_not_called()   # ...the whole video keeps coming

    def test_short_video_still_one_whole_download(self):
        w, p, e = self.ready(total=25)
        with patch('app.sticker.PreviewFetcher') as fetcher:
            fetcher.side_effect = lambda url, a, b, *rest: MagicMock(a=a, b=b, target=str(rest[0]))
            e.fetch()
        self.assertEqual(fetcher.call_count, 1); self.assertEqual(fetcher.call_args[0][1:3], (0.0, 25.0))
        self.assertIsNone(e.whole_fetcher)

    def test_whole_video_takes_over_when_nothing_plays(self):
        w, p, e = self.ready()
        with patch('app.sticker.PreviewFetcher') as fetcher:
            fetcher.side_effect = lambda url, a, b, *rest: MagicMock(a=a, b=b, target=str(rest[0]))
            e.fetch()
        whole = e.whole_fetcher; quick = e.fetcher
        with patch.object(e, 'sender', return_value=whole), patch.object(e, 'load_preview') as load, \
             patch('app.sticker.Path.is_file', return_value=True), patch.object(e, 'make_thumbs'):
            e.whole_arrived('/tmp/whole.mp4', 0.0, 600.0)
        quick.cancel.assert_called(); load.assert_called_with('/tmp/whole.mp4', 0.0, 600.0)
        self.assertIsNone(e.fetcher); self.assertIsNone(e.whole_fetcher)

    def test_whole_video_waits_while_the_quick_stretch_plays(self):
        w, p, e = self.ready(); e.set_start(100, seek=False)
        e.chunk = (95.0, 115.0, '/tmp/q.mp4'); e.whole_fetcher = whole = MagicMock()
        with patch.object(e, 'sender', return_value=whole), patch.object(e, 'load_preview') as load, patch.object(e, 'make_thumbs'):
            e.whole_arrived('/tmp/whole.mp4', 0.0, 600.0)
        load.assert_not_called(); self.assertEqual(e.whole_path, '/tmp/whole.mp4')   # used at the next move
        e.set_start(300, seek=False)
        with patch.object(e, 'load_preview') as load, patch('app.sticker.Path.is_file', return_value=True):
            e.settled()
        load.assert_called_with('/tmp/whole.mp4', 0.0, 600.0); self.assertIsNone(e.whole_path)

    def test_x_sticker_downloads_the_whole_short_video(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://x.com/someone/status/123')
        with self.fake_start(w): p.send()
        self.catalog(w, 32); w.catalog_url = 'https://x.com/someone/status/123'
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        p.sticker.set_start(11.4, seek=False, exact=True)
        offset = p.prepare_sticker_download()
        self.assertEqual(w.partial_controls.mode.currentIndex(), 0); self.assertAlmostEqual(offset, 11.4)
        self.assertEqual(w.container.currentData(), 'mp4')

    def test_needle_says_tocando_only_while_playing(self):
        w, p, e = self.ready(); e.set_start(42, seek=False)
        e.player = MagicMock(); e.player.position.return_value = 43500; e.chunk = (0.0, 600.0, '/tmp/p.mp4')
        e.playing = True; e.ended = False; e.preparing = False
        self.assertIn('tocando', e.timeline.needle_label())
        e.playing = False
        self.assertEqual(e.timeline.needle_label(), e.tc(43.5))   # paused: seconds and frames

    def test_player_under_the_preview_option_a_with_mute(self):
        w, p, e = self.ready()
        for widget in (e.play_button, e.start_button, e.track, e.clock, e.mute_button, e.repeat_button):
            self.assertFalse(e.stage.isAncestorOf(widget))   # option A: under the preview, not over it
        self.assertTrue(e.play_button.round); self.assertFalse(e.track.thin); self.assertIsNone(e.controls)
        e.set_start(42, seek=False); e.update_clock()
        self.assertTrue(e.clock.text().startswith(e.tc(42.0))); self.assertIn('/ ' + e.tc(47.0), e.clock.text())
        e.audio = MagicMock(); e.sound = True
        e.mute_button.click(); self.assertTrue(e.preview_muted); self.assertEqual(e.mute_button.kind, 'muted')
        e.audio.setMuted.assert_called_with(True)
        e.mute_button.click(); self.assertFalse(e.preview_muted); e.audio.setMuted.assert_called_with(False)
        self.assertTrue(e.sound)   # the sticker's own sound (option Som) is untouched

    def test_grips_are_pills_on_the_edges(self):
        w, p, e = self.ready(); t = e.timeline; r = t.window_rect(); y = r.center().y()
        self.assertEqual(t.edge_at(r.left(), y), 'left'); self.assertEqual(t.edge_at(r.right() + 10, y), 'right')
        self.assertIsNone(t.edge_at(r.center().x(), y))
        t.mouseMoveEvent(press(t, QEvent.Type.MouseMove, r.left(), y)); self.assertEqual(t.hover_edge, 'left')

    def test_square_resized_by_its_corners_not_its_sides(self):
        w, p, e = self.ready(); w.resize(1100, 900); w.show(); self.app.processEvents()
        e.set_fit(False); s = e.stage; sq = s.square_rect(); before = e.zoom.value()
        self.assertIsNone(s.side_at(QPointF(sq.right(), sq.center().y())))   # the middle of a side does nothing
        self.assertEqual(s.side_at(QPointF(sq.right(), sq.bottom())), 'br')
        anchor = sq.topLeft()
        s.mousePressEvent(press(s, QEvent.Type.MouseButtonPress, sq.right(), sq.bottom())); self.assertEqual(s.side_grab[0], 'br')
        s.mouseMoveEvent(press(s, QEvent.Type.MouseMove, sq.right() - 30, sq.bottom() - 30))
        self.assertGreater(e.zoom.value(), before)                  # smaller square = more zoom; the rail follows
        now = s.square_rect(); self.assertAlmostEqual(now.left(), anchor.x(), delta=2); self.assertAlmostEqual(now.top(), anchor.y(), delta=2)
        s.mouseReleaseEvent(press(s, QEvent.Type.MouseButtonRelease, sq.right() - 30, sq.bottom() - 30)); self.assertIsNone(s.side_grab)


class OtherSites(unittest.TestCase):
    def test_sticker_by_clip_only_on_youtube_or_long_videos(self):
        from app.chat_download import sticker_by_clip
        self.assertTrue(sticker_by_clip('https://www.youtube.com/watch?v=abcdefghijk', 600))
        self.assertTrue(sticker_by_clip('https://youtu.be/abcdefghijk', 30))
        for url in ('https://x.com/a/status/1', 'https://www.tiktok.com/@a/video/1', 'https://www.instagram.com/reel/abc/'):
            self.assertFalse(sticker_by_clip(url, 32)); self.assertFalse(sticker_by_clip(url, 0))
        self.assertTrue(sticker_by_clip('https://x.com/a/status/1', 900))

    def test_long_offset_seeks_near_then_cuts_exact(self):
        from app.sticker import sticker_command, Frame
        c = sticker_command('ffmpeg', 'v.mp4', 'o.mp4', Frame(), 1280, 720, True, 'libx264', 5, 42.4)
        i = c.index('-i'); self.assertEqual(c[i - 2:i], ['-ss', '39.400']); self.assertEqual(c[i + 2:i + 4], ['-ss', '3.000'])
        c = sticker_command('ffmpeg', 'v.mp4', 'o.mp4', Frame(), 1280, 720, True, 'libx264', 5, .4)
        i = c.index('-i'); self.assertNotIn('-ss', c[:i]); self.assertEqual(c[i + 2:i + 4], ['-ss', '0.400'])

    def test_duration_measured_when_the_site_does_not_tell(self):
        from app import worker
        info = {'formats': [{'url': 'https://cdn/v.mp4', 'protocol': 'https', 'vcodec': 'h264', 'height': 720, 'http_headers': {'User-Agent': 'x'}}]}
        with patch('subprocess.run', return_value=MagicMock(stdout='31.96\n')) as run:
            self.assertAlmostEqual(worker.probe_duration(info, 'ffprobe'), 31.96)
        self.assertIn('-headers', run.call_args[0][0])
        with patch('subprocess.run', return_value=MagicMock(stdout='')):
            self.assertIsNone(worker.probe_duration(info, 'ffprobe'))


class UnknownLength(base.Base):
    def test_reel_without_duration_takes_the_whole_preview_and_learns_it(self):
        w = self.window(); p = w.chat_download
        p.composer.field.setText('https://www.instagram.com/reel/abc/')
        with self.fake_start(w): p.send()
        self.catalog(w, 0); w.catalog_url = 'https://www.instagram.com/reel/abc/'
        with patch('app.sticker.StickerEditor.open_preview'): p.kind_combo.setCurrentIndex(2)
        e = p.sticker; e.url = w.catalog_url; e.total = 0.0
        with patch('app.sticker.PreviewFetcher') as fetcher:
            fetcher.side_effect = lambda url, a, b, *rest: MagicMock(a=a, b=b, target=str(rest[0]))
            e.fetch()
        self.assertEqual(fetcher.call_count, 1); self.assertEqual(fetcher.call_args[0][1:3], (0.0, 0.0))
        e.chunk = (0.0, float('inf'), '/tmp/r.mp4'); self.assertTrue(e.covered())
        e.learned_duration(14200)
        self.assertAlmostEqual(e.total, 14.2); self.assertEqual(e.chunk[:2], (0.0, 14.2)); self.assertAlmostEqual(p.total(), 14.2)

    def test_worker_whole_when_length_unknown(self):
        from app import sticker_preview
        with patch.object(sticker_preview, 'fetch_whole', return_value='/tmp/w.mp4') as whole:
            self.assertEqual(sticker_preview.fetch_preview({}, 'u', 0.0, 0.0, '/tmp/t.mp4', 'ffmpeg', total=0), '/tmp/w.mp4')
        whole.assert_called_once()


class ToolsStayWhole(base.Base):
    """c046 (user, 03/12): a tool card never shrinks into a scroll bar of its own (the transcript's own text may
    scroll); the window stops shrinking first."""
    def box(self):
        w = self.window(); w.resize(1300, 900); w.show(); w.navigate('transcribe'); self.app.processEvents()
        tb = w.transcription_page.toolbox; tb.resize(1080, 800); tb.board.resize(1080, 746); tb.relayout(); return w, tb

    def test_height_drag_stops_at_the_content(self):
        w, tb = self.box()
        ident = next(i for c in tb.layout_['cols'] for i in c if i != 'text')
        floor = tb.cards[ident].min_height()
        tb.drag_height(ident, floor + 40, -400)
        self.assertGreaterEqual(tb.layout_['heights'][ident], floor)

    def test_squeezed_column_keeps_each_tool_whole(self):
        from app.transcription_toolbox import fit_heights
        out = fit_heights({'a': 300, 'b': 300}, 200, {'a': 150, 'b': 60})
        self.assertGreaterEqual(out['a'], 150); self.assertGreaterEqual(out['b'], 60)

    def test_need_and_refused_drop(self):
        w, tb = self.box()
        bw, bh = tb.need(); self.assertGreater(bw, 300); self.assertGreater(bh, 100)
        other = next(i for c in tb.layout_['cols'] for i in c if i != 'text')
        tb.board.resize(1080, 60); self.assertFalse(tb.fits(0, other))     # no room for it whole: refused
        tb.board.resize(1080, 4000); self.assertTrue(tb.fits(0, other))

    def test_card_gets_room_when_its_content_grows(self):
        from PySide6.QtWidgets import QWidget
        w, tb = self.box()
        ident = next(i for c in tb.layout_['cols'] for i in c if i != 'text'); card = tb.cards[ident]
        w.transcription_page.chat_layer.show(); card.show(); tb.relayout(); self.app.processEvents()   # the box on screen
        big = QWidget(); big.setMinimumHeight(card.height() + 120); card.body_widget.layout().insertWidget(0, big)
        from PySide6.QtTest import QTest
        QTest.qWait(80)
        self.assertGreaterEqual(card.height(), card.min_height())   # no scroll bar of its own

    def test_no_tool_scrolls_at_its_minimum_even_with_wrapped_text(self):
        w, tb = self.box(); p = w.transcription_page
        p.chat_layer.show(); p.review_panel.setVisible(True); tb.relayout(); self.app.processEvents()
        for ident, card in tb.cards.items():
            if card.isHidden() or ident == 'text': continue
            card.resize(card.width(), card.min_height()); self.app.processEvents()
            self.assertEqual(card.scroll.verticalScrollBar().maximum(), 0, ident)

    def test_window_minimum_follows_while_the_box_is_open(self):
        from app import transcription_chat as tc
        w, tb = self.box(); p = w.transcription_page
        p.chat_layer_open = True; tc.keep_room(p)
        self.assertGreaterEqual(w.minimumHeight(), tb.need()[1] + 54)
        tc.free_room(p); self.assertEqual((w.minimumWidth(), w.minimumHeight()), tc.WINDOW_MIN)


class Selection(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def test_hidden_headers_keep_their_colour_when_selected(self):
        from app.transcript_gutter import TranscriptEdit
        e = TranscriptEdit(); e.setStyleSheet('QPlainTextEdit{selection-color:none;}'); e.ensurePolished()
        self.assertEqual(e.palette().brush(QPalette.ColorRole.HighlightedText).style(), Qt.BrushStyle.NoBrush)
        from pathlib import Path
        layout = (Path(__file__).resolve().parent.parent / 'app' / 'transcription_layout.py').read_text(encoding='utf-8')
        self.assertIn('selection-color:none', layout); self.assertNotIn('selection-background-color:#28434E', layout)

    def test_gutter_marks_the_selected_speeches(self):
        from PySide6.QtGui import QTextCursor
        from app.transcript_gutter import TranscriptEdit
        e = TranscriptEdit(); e.resize(500, 300)
        text = '[0:01] Ana\nUm.\n[0:09] Bia\nDois.\n[0:20] Ana\nTres.'; e.setPlainText(text)
        rows = [dict(position=text.index(h), time=h[1:5], name='X', color='#fff', group_ids=[n]) for n, h in enumerate(('[0:01]', '[0:09]', '[0:20]'))]
        e.set_rows(rows); e.show(); QApplication.processEvents()
        c = e.textCursor(); c.setPosition(text.index('Um')); c.setPosition(text.index('Dois') + 2, QTextCursor.MoveMode.KeepAnchor); e.setTextCursor(c)
        picture = e.gutter.grab().toImage()
        blue = lambda y: picture.pixelColor(1, int(y)).red() < 150 and picture.pixelColor(1, int(y)).blue() > 180
        tops = [e._top(r['position']) for r in rows]
        self.assertTrue(blue(tops[0] + 6)); self.assertTrue(blue(tops[1] + 6)); self.assertFalse(blue(tops[2] + 6))


if __name__ == '__main__':
    unittest.main()
