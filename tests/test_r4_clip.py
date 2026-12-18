"""r4: clip from transcript — the 9 scenarios of the feature spec."""
import json, os, subprocess, sys, tempfile, time, unittest, uuid
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from app import transcript_clip as clip
from app.transcript_clip_ui import interval
from app import transcription_project as data
from app.paths import media_tools

FFMPEG, FFPROBE = media_tools()


def probe(path):
    out = subprocess.run([FFPROBE, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def make_video(path, seconds=20, size='1280x720'):
    # testsrc2 changes every frame, so a frame identifies its timestamp.
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=size={size}:rate=30:duration={seconds}',
                    '-f', 'lavfi', '-i', f'sine=frequency=440:duration={seconds}', '-shortest',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '60', '-c:a', 'aac', str(path)], check=True)


def frame(path, at):
    out = subprocess.run([FFMPEG, '-v', 'error', '-ss', f'{at:.3f}', '-i', str(path), '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '160x90', '-'], capture_output=True, check=True).stdout
    return out


def difference(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))


def document(words=True):
    texts = [('s1', 0.5, 4.0, 'Primeira fala do teste aqui'), ('s2', 5.0, 9.0, 'Agora a segunda fala importante'),
             ('s3', 10.0, 14.0, 'Terceira e última fala')]
    segments = []
    for sid, a, b, text in texts:
        tokens = text.split(); step = (b - a) / len(tokens)
        row = dict(id=sid, start=a, end=b, text=text, speaker_id=None, candidates=[], ambiguous=False, overlap=False, words=[])
        if words:
            row['words'] = [dict(word=t, start=round(a + i * step, 3), end=round(a + (i + 1) * step - 0.05, 3),
                                 alignment_status='aligned', alignment_score=0.9) for i, t in enumerate(tokens)]
        segments.append(row)
    return dict(metadata=dict(duration=20.0, timecode_reference='original_source'), speakers={}, segments=segments,
                diarization=dict(turns=[], exclusive_turns=[]))


class ClipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.media = tempfile.TemporaryDirectory(); cls.video = Path(cls.media.name) / 'Entrevista original.mp4'
        make_video(cls.video)

    @classmethod
    def tearDownClass(cls): cls.media.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'DOWNLOADER_DATA': self.temp.name}); self.env.start()
        from app.ui import Window
        self.w = Window(); self.w.download_queue.user_paused = True; self.w.download_queue.auto_run = False
        self.p = self.w.transcription_page

    def tearDown(self):
        from app.transcript_clip_ui import cancel
        if self.p.clip_process: cancel(self.p); QTest.qWait(500)
        self.w._closing = True; self.w.thumbnails.close(); self.w.store.db.close(); self.w.deleteLater()
        self.app.processEvents(); self.env.stop(); self.temp.cleanup()

    def load(self, source, words=True):
        project = data.create(document(words), source, dict(speakers=False, timecodes=True), uuid.uuid4().hex)
        path = Path(self.temp.name) / 'project.json'; data.save(project, path)
        self.p.load_project(path); QTest.qWait(50); return project

    def local(self, words=True):
        stat = self.video.stat()
        return self.load(dict(kind='local', file=str(self.video), original_identity=dict(bytes=stat.st_size, mtime_ns=stat.st_mtime_ns), title='t'), words)

    def select_text(self, needle):
        text = self.p.preview.toPlainText(); start = text.index(needle)
        cursor = QTextCursor(self.p.preview.document()); cursor.setPosition(start)
        cursor.setPosition(start + len(needle), QTextCursor.MoveMode.KeepAnchor)
        self.p.preview.setTextCursor(cursor); self.p.review_cursor(); QTest.qWait(20)

    def wait_cut(self, timeout=60):
        deadline = time.monotonic() + timeout
        while self.p.clip_process is not None and time.monotonic() < deadline: QTest.qWait(100)
        self.assertIsNone(self.p.clip_process)

    # 1. Selection by timestamp (clicking a displayed timecode = whole utterance)
    def test_1_select_by_timecode(self):
        self.local(); text = self.p.preview.toPlainText()
        # r6 (03/11): without speakers each utterance has its own timecode header.
        header = data.timestamp(0.5, True); position = text.index(header) + 2
        cursor = QTextCursor(self.p.preview.document()); cursor.setPosition(position); self.p.preview.setTextCursor(cursor)
        self.p.review_cursor()
        # r6: same HH:MM:SS field as Baixar; the precise bounds stay internal
        # r6 (03/11): without diarization each segment keeps its own timecode block
        self.assertEqual(self.p.clip_start.text(), '00:00:00'); self.assertEqual(self.p.clip_end.text(), '00:00:04')
        self.assertEqual(interval(self.p), (0.5, 4.0))
        self.assertFalse(self.p.clip_box.isHidden()); self.assertEqual(self.p.clip_action.text(), 'Gerar corte')   # c036: the box is a layer, opened a moment later

    # 2. Free word selection -> word-precise bounds
    def test_2_select_words(self):
        self.local(); self.select_text('segunda fala')
        words = document()['segments'][1]['words']
        self.assertAlmostEqual(interval(self.p)[0], words[2]['start'], places=3)
        self.assertAlmostEqual(interval(self.p)[1], words[3]['end'], places=3)
        # across utterances
        text = self.p.preview.toPlainText(); a = text.index('importante'); b = text.index('Terceira') + len('Terceira')
        cursor = QTextCursor(self.p.preview.document()); cursor.setPosition(a); cursor.setPosition(b, QTextCursor.MoveMode.KeepAnchor)
        self.p.preview.setTextCursor(cursor); self.p.review_cursor()
        self.assertAlmostEqual(interval(self.p)[0], words[4]['start'], places=3)
        self.assertAlmostEqual(interval(self.p)[1], document()['segments'][2]['words'][0]['end'], places=3)

    # 2b. Without word timing, the utterance bounds are used and the user is told.
    def test_2b_segment_fallback(self):
        self.local(words=False); self.select_text('segunda fala')
        self.assertEqual(self.p.clip_start.text(), '00:00:05'); self.assertEqual(self.p.clip_end.text(), '00:00:09')
        self.assertEqual(interval(self.p), (5.0, 9.0))
        self.assertIn('Aproximado', self.p.clip_note.text())  # r6 (03/11): part of a phrase without word timing -> warned

    # 3. YouTube transcript -> Baixar with interval filled; no new analysis when metadata is valid
    def test_3_send_to_download(self):
        url = 'https://www.youtube.com/watch?v=owned'
        self.load(dict(kind='url', url=url, title='t'))
        self.select_text('segunda fala')
        self.assertEqual(self.p.clip_action.text(), 'Baixar trecho')
        from tests.test_revision_r2 import catalog
        self.w.catalog = catalog(); self.w.catalog_url = url; self.w.rebuild_qualities()
        with patch.object(self.w, 'analyze') as analyze:
            self.p.clip_action.click(); QTest.qWait(20)
            analyze.assert_not_called()
        self.assertEqual(self.w.pages.currentIndex(), 6)
        c = self.w.partial_controls; self.assertEqual(c.mode.currentIndex(), 1)
        start, end = interval(self.p)
        self.assertLessEqual(clip.parse_clock(c.start.text()), start); self.assertGreaterEqual(clip.parse_clock(c.end.text()), end)
        self.w.update_download_state(); job = self.w.card_controller.job()
        self.assertEqual(job['clip']['start'], int(start)); self.assertEqual(job['clip']['url'] if 'url' in job['clip'] else job['url'], url)
        # stale/unknown metadata -> automatic analysis (no manual step), clip restored on catalog
        self.w.catalog = None; self.w.catalog_url = None
        with patch.object(self.w, 'analyze') as analyze:
            self.p.clip_action.click(); analyze.assert_called_once()
        self.assertIsNotNone(self.w._partial_repeat_record)

    # 4 + 5 + 6. Local cut: new file, precise start/end, same resolution, A/V in sync
    def test_4_local_cut_precision_resolution(self):
        self.local(); self.select_text('segunda fala importante')
        start, end = interval(self.p)
        before = self.video.stat().st_mtime_ns
        self.p.clip_action.click(); self.wait_cut()
        result = Path(self.p.clip_result); self.assertTrue(result.is_file(), self.p.clip_status.text())
        self.assertEqual(result.parent, self.video.parent / 'Cortes')
        self.assertEqual(self.video.stat().st_mtime_ns, before)  # original untouched
        info = probe(result); video = [s for s in info['streams'] if s['codec_type'] == 'video'][0]
        audio = [s for s in info['streams'] if s['codec_type'] == 'audio'][0]
        self.assertEqual((video['width'], video['height']), (1280, 720))
        self.assertLess(abs(float(info['format']['duration']) - (end - start)), 0.15)
        self.assertLess(abs(float(video.get('start_time', 0)) - float(audio.get('start_time', 0))), 0.05)
        # first/last frames match the source at the selected instants (1 frame = 33 ms tolerance)
        self.assertLess(difference(frame(result, 0), frame(self.video, start)), difference(frame(result, 0), frame(self.video, start + 0.5)))
        self.assertLess(difference(frame(result, 0), frame(self.video, start)), 3.0)
        # no temporary leftovers
        self.assertFalse([f for f in result.parent.iterdir() if f.name.startswith('.horizonte-corte')])
        # 7b. collision: same interval again -> new name, nothing overwritten
        self.p.clip_action.click(); self.wait_cut()
        self.assertNotEqual(Path(self.p.clip_result), result); self.assertTrue(result.is_file())
        self.assertIn('(2)', Path(self.p.clip_result).name)

    # 7. Destination change
    def test_7_destination(self):
        self.local(); self.select_text('Terceira')
        target = Path(self.temp.name) / 'Meus cortes'
        with patch('app.transcript_clip_ui.QFileDialog.getExistingDirectory', return_value=str(target)):
            self.p.clip_folder.click()
        target.mkdir(); self.p.clip_action.click(); self.wait_cut()
        self.assertEqual(Path(self.p.clip_result).parent, target)

    # 8. Cancel and errors
    def test_8_cancel_and_errors(self):
        big = Path(self.temp.name) / 'longo.mp4'; make_video(big, seconds=120, size='1920x1080')
        stat = big.stat()
        self.load(dict(kind='local', file=str(big), original_identity=dict(bytes=stat.st_size, mtime_ns=stat.st_mtime_ns), title='t'))
        self.select_text('segunda'); self.p.clip_start.setText('00:00:01'); self.p.clip_end.setText('00:01:55')
        from app.transcript_clip_ui import refresh, cancel; refresh(self.p)
        self.p.clip_action.click(); QTest.qWait(1500)
        self.assertIsNotNone(self.p.clip_process); cancel(self.p); self.wait_cut(15)
        self.assertIn('cancelado', self.p.clip_status.text().lower())
        cortes = big.parent / 'Cortes'
        self.assertFalse(cortes.exists() and any(cortes.iterdir()), 'partial file left behind')
        # invalid interval
        self.p.clip_start.setText('00:00:09'); self.p.clip_end.setText('00:00:03'); refresh(self.p)
        self.assertFalse(self.p.clip_action.isEnabled()); self.assertIn('antes do fim', self.p.clip_note.text())
        # original changed after transcription
        self.p.clip_start.setText('00:00:01'); self.p.clip_end.setText('00:00:03')
        os.utime(big, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10**9)); refresh(self.p)
        self.assertFalse(self.p.clip_action.isEnabled()); self.assertIn('alterado', self.p.clip_note.text())

    # 9. Existing tools keep working on the same selection
    def test_9_existing_tools(self):
        self.local(); self.select_text('segunda fala')
        self.assertEqual(self.p.revision_text.toPlainText(), 'segunda fala')
        self.assertIn(' → ', self.p.selection_timecode.text())   # c036: 0:21 → 0:30
        self.p.copy_text(); self.assertIn('Terceira', QApplication.clipboard().text())

    def test_clock_helpers(self):
        self.assertEqual(clip.parse_clock('01:02:03.5'), 3723.5); self.assertEqual(clip.parse_clock('2:05'), 125)
        self.assertEqual(clip.format_clock(3723.5), '01:02:03.500')
        self.assertEqual(json.loads(clip.download_record('u', 5.4, 9.2)['partial_json'])['clip'], dict(start=5, end=10))
        with self.assertRaises(ValueError): clip.parse_clock('1:75')


if __name__ == '__main__':
    unittest.main()
