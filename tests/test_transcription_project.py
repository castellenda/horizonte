import copy,json,tempfile,unittest
from pathlib import Path
from app import transcription_project as p
from app.advanced_runtime import parse_time


def example():
    def row(i,a,b,text,label,overlap=False):
        return dict(id=str(i),start=a,end=b,text=text,speaker_id=label,ambiguous=overlap,overlap=overlap,
                    candidates=[dict(speaker_id='A',overlap_seconds=.5),dict(speaker_id='B',overlap_seconds=.5)] if overlap else [],
                    words=[dict(text=text,start=a,end=b,speaker_id=label,candidates=[])])
    doc=dict(metadata=dict(models={}),speakers={key:dict(confirmed_name=None,name_hypotheses=[]) for key in ('A','B','C')},
        segments=[row(1,300,301,'Texto um.','A'),row(2,301.5,303,'Texto dois.','A'),
                  row(3,305,306,'Outro participante.','B'),row(4,307,308,'Fala simultânea.',None,True),row(5,310,311,'Terceira voz.','C')],
        diarization=dict(turns=[dict(start=300,end=303,speaker_id='A')],exclusive_turns=[]))
    return p.create(doc,dict(file='local.wav',sample_audio_offset=300),dict(speakers=True,timecodes=True))


class Projects(unittest.TestCase):
    def test_stable_ids_and_model_ids_retained(self):
        value=example();self.assertEqual(list(value['document']['speakers']),['speaker_01','speaker_02','speaker_03'])
        self.assertEqual(value['document']['speakers']['speaker_01']['model_speaker_id'],'A')
        self.assertEqual(value['document']['segments'][0]['words'][0]['speaker_id'],'speaker_01')

    def test_rename_and_merge_do_not_mutate_recognition(self):
        value=example();original=copy.deepcopy(value['document'])
        p.rename(value,'speaker_01','Pedro');p.merge(value,'speaker_02','speaker_01')
        self.assertEqual(value['document'],original)
        text,_=p.render(value);self.assertIn('Pedro',text);self.assertNotIn('Locutor 2',text)
        self.assertEqual(p.active_speakers(value),['speaker_01','speaker_03'])

    def test_override_preserves_ambiguity_candidates_and_overlap(self):
        value=example();before=copy.deepcopy(value['document']['segments'][3]);p.assign(value,['4'],'speaker_02')
        self.assertEqual(value['document']['segments'][3],before)
        self.assertEqual(p.effective(value,before),'speaker_02');self.assertIn('[Sobreposição]',p.render(value)[0])
        self.assertEqual(value['edits']['assignments'],{'4':'speaker_02'})

    def test_undo_and_persistence_no_models(self):
        with tempfile.TemporaryDirectory() as temp:
            value=example();p.rename(value,'speaker_01','Pedro');p.save(value,Path(temp)/'project.json')
            loaded=p.load(Path(temp)/'project.json');self.assertEqual(p.name(loaded,'speaker_01'),'Pedro')
            self.assertTrue(p.undo(loaded));self.assertEqual(p.name(loaded,'speaker_01'),'Locutor 1')
            self.assertEqual(loaded['document'],value['document'])

    def test_paragraph_grouping_keeps_segments_words_and_boundaries(self):
        value=example();doc=copy.deepcopy(value['document']);groups=p.groups(value)
        self.assertEqual(groups[0]['ids'],['1','2']);self.assertEqual(len(groups),4)
        self.assertEqual(value['document'],doc)
        self.assertEqual(groups[2]['speaker_id'],None);self.assertTrue(groups[2]['overlap'])

    def test_plain_copy_has_no_added_labels_and_keeps_every_word(self):
        value=example();text,_=p.render(value,False,False)
        expected=' '.join(s['text'] for s in value['document']['segments'])
        self.assertEqual(' '.join(text.split()),expected)

    def test_all_exports_keep_absolute_times_and_review_data(self):
        with tempfile.TemporaryDirectory() as temp:
            value=example();p.rename(value,'speaker_01','Pedro');p.assign(value,['4'],'speaker_02')
            for kind in ('txt','srt','vtt','json'):p.export(value,Path(temp)/('output.'+kind),kind)
            srt=(Path(temp)/'output.srt').read_text(encoding='utf-8');vtt=(Path(temp)/'output.vtt').read_text(encoding='utf-8')
            self.assertIn('00:05:00,000 --> 00:05:01,000',srt);self.assertIn('Pedro: Texto um.',srt)
            self.assertTrue(vtt.startswith('WEBVTT\n\n'));self.assertIn('00:05:00.000',vtt)
            self.assertEqual(p.load(Path(temp)/'output.json'),value)
            with self.assertRaises(FileExistsError):p.export(value,Path(temp)/'output.txt','txt')

    def test_save_refuses_to_overwrite_foreign_result(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'foreign.json';p.save(example(),path)
            with self.assertRaises(FileExistsError):p.save(example(),path)

    def test_invalid_alias_cycles_and_segment_assignments_rejected(self):
        value=example();value['edits']['aliases']={'speaker_01':'speaker_02','speaker_02':'speaker_01'}
        with self.assertRaises(ValueError):p.validate(value)
        with self.assertRaises(ValueError):p.assign(example(),['missing'],'speaker_01')

    def test_sample_uses_unambiguous_voice(self):
        value=example();self.assertEqual(p.sample(value,'speaker_01')['id'],'2')
        self.assertEqual(p.sample(value,'speaker_01')['start'],301.5)

    def test_time_ranges_support_hours_without_24h_limit(self):
        self.assertEqual(parse_time('25:01:02'),90062);self.assertIsNone(parse_time(''))
        for text in ('00:60:00','-1:00:00','3:xx:00'):
            with self.assertRaises(ValueError):parse_time(text)

if __name__=='__main__':unittest.main()
