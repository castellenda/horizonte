import copy,unittest
from app.audio_tracks import choose_context
from app.speech_language import consensus

def media():
    return dict(language='pt',formats=[
        dict(format_id='video',vcodec='avc1',acodec='none'),
        dict(format_id='original',vcodec='none',acodec='aac',language='en',format_note='English (original)',language_preference=10),
        dict(format_id='original-low',vcodec='none',acodec='aac',language='en'),
        dict(format_id='dub',vcodec='none',acodec='aac',language='pt-BR',format_note='Portuguese dubbed',language_preference=5),
        dict(format_id='ptpt',vcodec='none',acodec='aac',language='pt-PT')])

class AudioPolicy(unittest.TestCase):
    def test_manual_alternative_remains_available_while_automatic_prefers_original(self):
        from app.catalog import summarize,automatic_selection,available_formats,download_plan
        info=media()
        for f in info['formats']:
            f.update(url='https://example.invalid/'+f['format_id'],ext='m4a' if f['vcodec']=='none' else 'mp4')
        catalog=summarize(info);choices=available_formats(catalog,'audio','m4a')
        dubbed=next(f for f in choices if f['format_id']=='dub')
        self.assertEqual(download_plan(catalog,dubbed,'audio','m4a')['format'],'dub')
        self.assertIn(automatic_selection(catalog,'audio','m4a')[0]['format_id'],('original','original-low'))
        video=next(f for f in catalog['formats'] if f['format_id']=='video')
        self.assertNotIn('dub',download_plan(catalog,video,'video','mkv')['format'])
        explicit=summarize(info,'pt-PT')
        self.assertEqual(automatic_selection(explicit,'audio','m4a')[0]['format_id'],'ptpt')
    def test_original_qualities_and_video_preserved_without_mutation(self):
        info=media();before=copy.deepcopy(info);selected,diag=choose_context(info)
        self.assertEqual([f['format_id'] for f in selected['formats']],['video','original','original-low'])
        self.assertEqual(info,before);self.assertEqual(diag['reason'],'identified-original')
    def test_explicit_language_and_regions(self):
        for lang,expected in [('pt-BR','dub'),('pt-PT','ptpt')]:
            selected,diag=choose_context(media(),lang)
            self.assertEqual([f['format_id'] for f in selected['formats']],['video',expected])
            self.assertEqual(diag['reason'],'explicit-language')
        self.assertEqual(choose_context(media(),'de')[1]['reason'],'identified-original')
    def test_single_track_and_incomplete_metadata_fallback(self):
        info=dict(formats=[dict(format_id='one',acodec='aac')]);selected,diag=choose_context(info)
        self.assertIs(selected,info);self.assertEqual(diag['reason'],'extractor-fallback-unidentified-original')
    def test_same_language_dub_does_not_join_original(self):
        info=media();info['formats'].append(dict(format_id='same-dub',acodec='aac',language='en',format_note='English dubbed'))
        self.assertNotIn('same-dub',[f['format_id'] for f in choose_context(info)[0]['formats']])

class LanguagePolicy(unittest.TestCase):
    def sample(self,language='pt',probability=.98,seconds=10):return dict(language=language,probability=probability,speech_seconds=seconds)
    def test_silence_and_low_confidence_are_not_language_evidence(self):
        for samples in ([],[self.sample(seconds=.5)],[self.sample(probability=.4)]):
            with self.assertRaisesRegex(ValueError,'inconclusiva'):consensus(samples)
    def test_consistent_pt_and_english_remain_distinct(self):
        for lang in ('pt','en'):
            self.assertEqual(consensus([self.sample(lang),self.sample(lang)]),lang)
    def test_conflicting_languages_are_reported(self):
        with self.assertRaisesRegex(ValueError,'inconsistentes'):consensus([self.sample('pt'),self.sample('en')])

