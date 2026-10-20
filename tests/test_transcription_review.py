import copy,tempfile,unittest
from pathlib import Path
from app import transcription_project as data
from test_transcription_project import example
import test_companion_queue as base


class ReviewData(unittest.TestCase):
    def test_edit_undo_save_export_preserve_raw_words_and_times(self):
        value=example();original=copy.deepcopy(value['document']);data.edit_text(value,'1','Correção com nova pontuação!')
        self.assertEqual(value['document'],original)
        self.assertIn('Correção',data.render_review(value)[0])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'result.json';data.save(value,path);loaded=data.load(path)
            for kind in ('txt','srt','vtt'):
                target=Path(folder)/('result.'+kind);data.export(loaded,target,kind)
                self.assertIn('Correção com nova pontuação!',target.read_text(encoding='utf-8'))
            self.assertIn('00:05:00,000 --> 00:05:01,000',(Path(folder)/'result.srt').read_text(encoding='utf-8'))
        self.assertTrue(data.undo(value));self.assertEqual(data.text_for(value,value['document']['segments'][0]),'Texto um.')

    def test_utf16_offsets_select_exact_utterance_with_emoji(self):
        value=example();value['document']['segments'][0]['text']='🙂 Texto um.'
        text,spans,headers,blocks=data.render_review(value)
        encoded=text.encode('utf-16-le')
        for span in spans:
            row=next(r for r in value['document']['segments'] if r['id']==span['id'])
            self.assertEqual(encoded[span['start']*2:span['end']*2].decode('utf-16-le'),row['text'])
        self.assertEqual(len(blocks),text.count('\n')+1)
        self.assertEqual(spans[0]['group_ids'],['1','2'])

    def test_unknown_speaker_and_overlap_remain_visible(self):
        value=example();text,*_=data.render_review(value)
        self.assertIn('Sobreposição',text);self.assertIn('Locutor indefinido',text)
        with self.assertRaises(ValueError):data.edit_text(value,'missing','Text')
        with self.assertRaises(ValueError):data.edit_text(value,'1',' ')


class ReviewUI(unittest.TestCase):
    setUpClass=classmethod(base.CompanionQueue.setUpClass.__func__)
    setUp=base.CompanionQueue.setUp
    tearDown=base.CompanionQueue.tearDown

    def load(self):
        p=self.w.transcription_page;value=example();path=Path(self.temp.name)/'result.json';data.save(value,path);p.load_project(path);return p

    def test_full_timecode_uses_group_and_internal_list_keeps_individual(self):
        p=self.load();second=next(s for s in p.review_spans if s['id']=='2')
        cursor=p.preview.textCursor();cursor.setPosition(second['start']+2);p.preview.setTextCursor(cursor)
        self.assertEqual(p.review_ids,['1','2']);self.assertEqual(p.review_player.context['start'],300)
        index=next(i for i in range(p.utterance_select.count()) if p.utterance_select.itemData(i)==['2'])
        p.utterance_select.setCurrentIndex(index)
        self.assertEqual(p.review_ids,['2']);self.assertEqual(p.revision_text.toPlainText(),'Texto dois.')
        self.assertEqual(p.review_player.context['start'],301.5)
        all_index=next(i for i in range(p.utterance_select.count()) if p.utterance_select.itemData(i)==['1','2'])
        p.utterance_select.setCurrentIndex(all_index)
        self.assertEqual(p.review_ids,['1','2']);self.assertFalse(p.revision_text.isReadOnly())
        self.assertEqual(p.review_player.context['start'],300);self.assertEqual(p.review_player.context['end'],303)

    def test_apply_save_pending_drafts_reopen_without_ml(self):
        p=self.load();original=copy.deepcopy(p.project['document']);p.focus_identifiers(['1'])
        p.revision_text.setPlainText('Texto revisado.');p.apply_text_button.click()
        self.assertIn('Texto revisado.',p.preview.toPlainText());self.assertEqual(p.project['document'],original)
        p.focus_identifiers(['2']);p.revision_text.setPlainText('Outro ajuste.');p.save_result_button.click()
        p.load_project(p.project_path)
        self.assertEqual(p.project['edits']['texts'],{'1':'Texto revisado.','2':'Outro ajuste.'})
        self.assertEqual(p.project['document'],original)

    def test_plain_copy_and_search_do_not_require_model(self):
        p=self.load();p.view_speakers.setChecked(False);p.view_timecodes.setChecked(False)
        self.assertTrue(p.copy_text());self.assertNotIn('Locutor',self.app.clipboard().text())
        previous=list(p.review_ids);selection=p.preview.textCursor().selectedText()
        p.search_text.setText('Outro participante');p.find_in_text()
        self.assertEqual(p.review_ids,previous);self.assertEqual(len(p.search_hits),1)
        self.assertEqual(p.preview.textCursor().selectedText(),selection)

    def test_simple_result_offers_visible_undo_without_participant_panel(self):
        p=self.w.transcription_page;p.task_id='b'*32
        p.load_simple_result(dict(duration=10,review_segments=[dict(start=0,end=3,text='Texto simples.')],review_source=dict(kind='local',file='local.wav'),paths=[]))
        p.revision_text.setPlainText('Texto corrigido.');p.apply_text_button.click()
        self.assertTrue(p.speaker_box.isHidden());self.assertFalse(p.undo_button.isHidden());self.assertTrue(p.undo_button.isEnabled())
        p.undo_button.click();self.assertIn('Texto simples.',p.preview.toPlainText())

    def test_long_name_is_fully_available_in_wrapped_label(self):
        p=self.load();name='Participante com nome completo bastante longo para testar a apresentação'
        data.rename(p.project,'speaker_01',name);p.render_project();p.speaker_select.setCurrentIndex(p.speaker_select.findData('speaker_01'))
        field=p.participant_fields['speaker_01']
        self.assertEqual(field.text(),name);self.assertEqual(field.toolTip(),name);self.assertFalse(field.isReadOnly())

    def test_missing_media_disables_play_instead_of_offering_inert_action(self):
        p=self.load();self.assertFalse(p.listen_button.isEnabled())

    def test_group_correction_dialog_uses_current_revised_excerpt(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QInputDialog
        p=self.load();data.edit_text(p.project,'1','Texto atualizado da fala.');p.render_project();p.focus_identifiers(['1','2'])
        with patch.object(QInputDialog,'getItem',side_effect=lambda *a,**k:(a[3][0],True)) as dialog:p.correct_speaker()
        self.assertTrue(any('Texto atualizado da fala.' in item for item in dialog.call_args_list[0].args[3]))
