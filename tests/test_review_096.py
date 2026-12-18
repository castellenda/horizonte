from app.theme import C as _C  # r6: compare with the themed palette, not the pre-r3 literals
import copy,tempfile,unittest
from pathlib import Path
from PySide6.QtGui import QTextCursor
from app import transcription_project as data,review_selection as ranges
from app.review_player import source_media,browser_url
from test_transcription_project import example
import test_companion_queue as base


def aligned():
    p=example()
    for row in p['document']['segments']:
        text='🙂 café, café! fim.' if row['id']=='1' else 'Outra fala com acentuação.'
        row['text']=text;words=text.split();length=(row['end']-row['start'])/len(words)
        row['words']=[dict(text=w,start=row['start']+i*length,end=row['start']+(i+1)*length,
                         alignment_status='aligned',alignment_score=.9) for i,w in enumerate(words)]
    return p


class ExactSelection(unittest.TestCase):
    def test_browser_links_preserve_access_parameters_without_launching_browser(self):
        self.assertEqual(browser_url(dict(url='https://vimeo.com/123?h=access&token=keep#chapter'),63),'https://vimeo.com/123?h=access&token=keep#t=63s&chapter')
        self.assertEqual(browser_url(dict(url='https://www.youtube.com/watch?v=abc&t=2s&extra=keep'),63),'https://www.youtube.com/watch?v=abc&extra=keep&t=63s')
        self.assertIsNone(browser_url(dict(url='https://user:secret@vimeo.com/123'),0))
        self.assertIsNone(browser_url(dict(url='https://example.invalid/'),0))
    def test_second_repeated_word_uses_real_position_and_time(self):
        p=aligned();text,spans,*_=data.render_review(p);span=spans[0]
        a=span['start']+ranges.units('🙂 café, ');b=a+ranges.units('café!')
        value=ranges.selection(p,spans,a,b)
        self.assertEqual(value['text'],'café!');self.assertTrue(value['precise'])
        self.assertEqual((value['start'],value['end']),(300.5,300.75))
        before=copy.deepcopy(p['document']);ranges.replace(p,value,'CHÁ')
        self.assertEqual(data.text_for(p,p['document']['segments'][0]),'🙂 café, CHÁ fim.')
        self.assertEqual(p['document'],before);data.undo(p)
        self.assertEqual(data.text_for(p,p['document']['segments'][0]),'🙂 café, café! fim.')

    def test_cross_segments_preserve_prefix_suffix_speakers_times(self):
        p=aligned();original=copy.deepcopy(p['document']);text,spans,*_=data.render_review(p)
        value=ranges.selection(p,spans,spans[0]['end']-4,spans[1]['start']+5)
        self.assertEqual(value['text'],'fim. Outra');self.assertTrue(value['precise'])
        ranges.replace(p,value,'corrigido')
        self.assertEqual(data.text_for(p,p['document']['segments'][0]),'🙂 café, café! corrigido')
        self.assertEqual(data.text_for(p,p['document']['segments'][1]),' fala com acentuação.')
        self.assertEqual(p['document'],original)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'project.json';data.save(p,path);loaded=data.load(path)
            self.assertEqual(loaded,p)
            for kind in ('txt','srt','vtt','json'):
                target=Path(folder)/('export.'+kind);data.export(loaded,target,kind)
                self.assertIn('corrigido',target.read_text(encoding='utf-8'))

    def test_missing_low_confidence_or_edited_words_do_not_invent_precision(self):
        for kind in ('missing','score','edited'):
            p=aligned();row=p['document']['segments'][0]
            if kind=='missing':row['words']=[]
            if kind=='score':row['words'][0]['alignment_score']=.001
            if kind=='edited':data.edit_text(p,row['id'],'Texto corrigido.')
            text,spans,*_=data.render_review(p);s=spans[0]
            value=ranges.selection(p,spans,s['start'],s['end'])
            self.assertFalse(value['precise']);self.assertEqual((value['start'],value['end']),(300,301))

    def test_cross_paragraph_protects_headers_and_other_segments(self):
        p=aligned();text,spans,headers,_=data.render_review(p);before=copy.deepcopy(p['document'])
        value=ranges.selection(p,spans,spans[1]['end']-11,spans[2]['start']+5)
        self.assertEqual(value['ids'],['2','3']);self.assertNotIn('Locutor',value['text'])
        ranges.replace(p,value,'Ajuste')
        self.assertEqual(data.text_for(p,p['document']['segments'][0]),before['segments'][0]['text'])
        self.assertEqual(p['document'],before)

    def test_delete_whole_internal_segment_is_reversible_and_loadable(self):
        p=aligned();text,spans,*_=data.render_review(p)
        value=ranges.selection(p,spans,spans[0]['start'],spans[1]['end']);ranges.replace(p,value,'único')
        self.assertEqual(data.text_for(p,p['document']['segments'][1]),'');data.validate(p)
        self.assertTrue(data.undo(p));self.assertEqual(data.text_for(p,p['document']['segments'][1]),'Outra fala com acentuação.')

    def test_stale_selection_cannot_overwrite_a_later_edit(self):
        p=aligned();text,spans,*_=data.render_review(p);value=ranges.selection(p,spans,spans[0]['start'],spans[0]['end'])
        data.edit_text(p,'1','Depois');before=copy.deepcopy(p)
        with self.assertRaises(ValueError):ranges.replace(p,value,'Antes')
        self.assertEqual(p,before)

    def test_changed_original_identity_is_not_played(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'media.wav';path.write_bytes(b'old');s=path.stat()
            source=dict(file=str(path),original_identity=dict(bytes=s.st_size,mtime_ns=s.st_mtime_ns))
            self.assertEqual(source_media(source)[0],path)
            path.write_bytes(b'replaced');self.assertFalse(source_media(source)[0].is_file())


class SelectionUI(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    setUp=base.CompanionQueue.setUp
    tearDown=base.CompanionQueue.tearDown
    def load(self):
        p=self.w.transcription_page;path=Path(self.temp.name)/'project.json';data.save(aligned(),path);p.load_project(path);return p
    def select(self,p,a,b):
        c=p.preview.textCursor();c.setPosition(a);c.setPosition(b,QTextCursor.MoveMode.KeepAnchor);p.preview.setTextCursor(c)

    def test_drag_selection_preserved_and_exact_edit_applied(self):
        p=self.load();s=p.review_spans[0];a=s['start']+ranges.units('🙂 café, ');b=a+5
        self.select(p,a,b)
        self.assertEqual(p.preview.textCursor().selectionStart(),a);self.assertEqual(p.preview.textCursor().selectionEnd(),b)
        self.assertEqual(p.review_mode.currentData(),'selection');self.assertEqual(p.revision_text.toPlainText(),'café!')
        self.assertEqual(p.review_player.context['start'],300.5)
        p.playback_position(300.6);self.assertEqual(p.preview.textCursor().selectedText(),'café!')
        p.revision_text.setPlainText('CHÁ');p.apply_text_button.click();self.assertIn('🙂 café, CHÁ fim.',p.preview.toPlainText())

    def test_header_uses_complete_displayed_interval_and_no_context(self):
        p=self.load();header=next(h for h in p.review_headers if h['kind']=='timecode')
        c=p.preview.textCursor();c.setPosition(header['start']+2);p.preview.setTextCursor(c)
        self.assertEqual(p.review_ids,['1','2']);self.assertEqual((p.review_player.context['start'],p.review_player.context['end']),(300,303))
        self.assertEqual(p.review_player.context_options.currentData(),0)
        for entries in p.highlighter.headers.values():
            for a,b,color,kind in entries:
                if kind=='timecode':self.assertEqual(color,_C('#62C5E8'))
                elif color!=_C('#A8BDD0'):self.assertIn(color,(_C('#E98ACF'),_C('#E6B65E'),_C('#70D2B4')))

    def test_return_to_full_mode_restores_whole_visual_range(self):
        p=self.load();s=p.review_spans[0];a=s['start']+ranges.units('🙂 café, ')
        self.select(p,a,a+5);self.assertIsNotNone(p.active_range)
        p.review_mode.setCurrentIndex(p.review_mode.findData('full'))
        self.assertIsNone(p.active_range);self.assertEqual(p.review_ids,['1','2'])
        self.assertIn('🙂 café, café! fim.',p.preview.textCursor().selectedText())
        self.assertEqual((p.review_player.context['start'],p.review_player.context['end']),(300,303))

    def test_cross_segment_draft_saved_without_models_and_undo(self):
        p=self.load();original=copy.deepcopy(p.project['document']);a,b=p.review_spans[:2]
        self.select(p,a['end']-4,b['start']+5);self.assertEqual(p.revision_text.toPlainText(),'fim. Outra')
        p.revision_text.setPlainText('correção');p.save_project();p.load_project(p.project_path)
        self.assertEqual(p.project['document'],original);self.assertIn('correção',p.preview.toPlainText())
        self.assertNotIn('fim. Outra',p.preview.toPlainText());p.undo_review();self.assertEqual(p.project['edits'].get('texts',{}),{})

    def test_input_url_never_rebinds_loaded_project_media(self):
        p=self.load();source=copy.deepcopy(p.project['source']);key=p.review_player.context['key']
        p.url.setText('https://example.invalid/another-video')
        self.assertEqual(p.project['source'],source);self.assertEqual(p.review_player.context['key'],key)
