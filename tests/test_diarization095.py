"""Pure offline regression tests; no ML inference, public requests or Qt."""
import copy
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from experiments.diarization095.document import attribute,assemble,rename,render_txt,timecode,aligned_segment
from experiments.diarization095.storage import StageStore
from experiments.diarization095.backends import emit


def turn(a,b,label):return dict(start=a,end=b,speaker_id=label)


class AttributionTests(unittest.TestCase):
    def test_recurrent_voice_uses_same_identity(self):
        turns=[turn(0,1,'A'),turn(1,2,'B'),turn(2,3,'A')]
        self.assertEqual([attribute(dict(start=a,end=a+.5),turns)['speaker_id'] for a in (0,1,2)],['A','B','A'])

    def test_silence_does_not_receive_nearest_speaker(self):
        result=attribute(dict(start=3,end=4),[turn(0,1,'A')])
        self.assertIsNone(result['speaker_id']);self.assertTrue(result['ambiguous'])

    def test_unaligned_word_has_no_speaker_or_invented_time(self):
        for span in (dict(start=None,end=None),dict(start=float('nan'),end=2),dict(start=2,end=2)):
            self.assertIsNone(attribute(span,[turn(0,3,'A')])['speaker_id'])

    def test_crossing_change_is_ambiguous_but_not_simultaneous(self):
        result=attribute(dict(start=0,end=2),[turn(0,1,'A'),turn(1,2,'B')])
        self.assertTrue(result['ambiguous']);self.assertFalse(result['overlap'])
        self.assertIsNone(result['speaker_id']);self.assertEqual(len(result['candidates']),2)

    def test_actual_overlap_is_preserved(self):
        result=attribute(dict(start=.5,end=1.5),[turn(0,2,'A'),turn(1,3,'B')])
        self.assertTrue(result['overlap']);self.assertIsNone(result['speaker_id'])

    def test_overlap_outside_word_not_flagged(self):
        self.assertFalse(attribute(dict(start=0,end=.5),[turn(0,2,'A'),turn(1,3,'B')])['overlap'])

    def test_duplicate_intervals_do_not_inflate_evidence(self):
        result=attribute(dict(start=0,end=2),[turn(0,2,'A'),turn(0,2,'A')])
        self.assertEqual(result['candidates'],[dict(speaker_id='A',overlap_seconds=2)])

    def test_invalid_turn_rejected(self):
        with self.assertRaises(ValueError):attribute(dict(start=0,end=1),[turn(3,1,'A')])


class DocumentTests(unittest.TestCase):
    def document(self,unsupported=False):
        source=dict(segments=[dict(start=a,end=a+.5,text=text,
                                  words=[dict(start=a,end=a+.5,text=text)])
                              for a,text in [(0,'Uma fala.'),(1,'Outra voz.'),(2,'Voltei.')]])
        diarization=dict(turns=[turn(0,.9,'A'),turn(1,1.9,'B'),turn(2,3,'A')])
        if unsupported:diarization['overlap_detection']='unsupported'
        original=copy.deepcopy(source)
        document=assemble(dict(duration=3),source,diarization)
        self.assertEqual(source,original)
        return document

    def test_rename_changes_every_occurrence_without_changing_text_times_ids(self):
        document=self.document();segments=copy.deepcopy(document['segments'])
        rename(document,'A','Nome confirmado')
        self.assertEqual(document['segments'],segments)
        self.assertEqual(render_txt(document).count('Nome confirmado'),2)
        self.assertEqual(document['speakers']['A']['name_hypotheses'],[])

    def test_hypothesis_is_not_displayed_as_confirmed_identity(self):
        document=self.document();document['speakers']['A']['name_hypotheses']=[dict(name='Hipótese',evidence='utterance-1')]
        self.assertNotIn('Hipótese',render_txt(document))

    def test_roundtrip_preserves_structure(self):
        document=self.document()
        self.assertEqual(document,json.loads(json.dumps(document,allow_nan=False)))
        self.assertIn('00:00:02.000 --> 00:00:02.500',render_txt(document))

    def test_unsupported_overlap_is_unknown_not_false(self):
        document=self.document(unsupported=True)
        self.assertIsNone(document['segments'][0]['overlap'])
        self.assertIsNone(document['segments'][0]['words'][0]['overlap'])

    def test_timecode_rollover(self):
        self.assertEqual(timecode(3599.9996),'01:00:00.000')


class AlignmentTests(unittest.TestCase):
    def test_pyannote_numpy_progress_counters_are_serializable(self):
        import numpy as np
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):emit('diarization',np.int64(1),np.int64(43))
        value=json.loads(stream.getvalue())
        self.assertEqual((value['completed'],value['total']),(1,43))

    def test_numeric_unsupported_word_has_no_authoritative_timestamp(self):
        raw=dict(start=0,end=3,text='Ano 2026')
        result=aligned_segment(raw,dict(word_segments=[dict(word='Ano',start=.2,end=.7,score=.8),
                    dict(word='2026',start=1,end=2,score=.9)]),dict.fromkeys('ano',0))
        self.assertEqual(result['words'][0]['alignment_status'],'aligned')
        self.assertIsNone(result['words'][1]['start'])
        self.assertEqual(result['timing_source'],'whisper-segment-fallback')
        self.assertEqual(result['text'],raw['text'])

    def test_aligned_speech_bounds_come_from_words_raw_times_preserved(self):
        result=aligned_segment(dict(start=0,end=4,text='Olá.'),dict(word_segments=[
                dict(word='Olá.',start=.7,end=1.2,score=.7)]),dict.fromkeys('olá',0))
        self.assertEqual((result['start'],result['end']),(.7,1.2))
        self.assertEqual((result['asr_start'],result['asr_end']),(0,4))
        self.assertEqual(result['words'][0]['alignment_score'],.7)

    def test_missing_words_retained_without_invented_times(self):
        result=aligned_segment(dict(start=0,end=4,text='Texto completo'),dict(word_segments=[
                dict(word='Texto',start=.7,end=1.2,score=.7)]),dict.fromkeys('textocompleto',0))
        self.assertEqual([w['text'] for w in result['words']],['Texto','completo'])
        self.assertTrue(all(w['start'] is None for w in result['words']))


class RecoveryTests(unittest.TestCase):
    def test_resume_validated_and_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            store=StageStore(temp,dict(input_sha256='same',device='cpu'))
            store.save('asr',dict(segments=[dict(text='Preservado')]))
            self.assertEqual(StageStore(temp,dict(input_sha256='same',device='cpu')).cached('asr')['segments'][0]['text'],'Preservado')
            with self.assertRaises(ValueError):StageStore(temp,dict(input_sha256='changed',device='cpu'))
            (Path(temp)/'asr.json').write_text('{}')
            with self.assertRaises(ValueError):store.cached('asr')

    def test_uncommitted_stage_not_reused(self):
        with tempfile.TemporaryDirectory() as temp:
            store=StageStore(temp,dict(input='x'))
            (Path(temp)/'alignment.json').write_text('{}')
            self.assertIsNone(store.cached('alignment'))

    def test_foreign_directory_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp)/'personal.txt').write_text('keep')
            with self.assertRaises(ValueError):StageStore(temp,dict(input='x'))
            self.assertEqual((Path(temp)/'personal.txt').read_text(),'keep')


if __name__=='__main__':unittest.main()
