from app.theme import C as _C  # r6: compare with the themed palette, not the pre-r3 literals
import copy
from PySide6.QtGui import QTextCursor
from app import transcription_project as data, review_selection as ranges
from test_transcription_project import example
import test_review_096 as base


class Presentation0984(base.SelectionUI):
    def test_headers_are_separate_lines_and_utf16_bodies_are_exact(self):
        project=example();row=project['document']['segments'][3]
        row['speaker_id']='speaker_01' # Ambiguity must override the visual label only.
        row['text']='🙂 café\nsegunda linha';before=copy.deepcopy(project)
        for speakers in (False,True):
            for timecodes in (False,True):
                text,spans,headers,blocks=data.render_review(project,speakers,timecodes)
                encoded=text.encode('utf-16-le')
                for span in spans:
                    actual=encoded[span['start']*2:span['end']*2].decode('utf-16-le')
                    source=next(r for r in project['document']['segments'] if r['id']==span['id'])
                    self.assertEqual(actual,source['text'])
                for header in headers:
                    if header['kind']=='timecode':
                        self.assertEqual(encoded[header['end']*2:(header['end']+1)*2].decode('utf-16-le'),'\n')
                self.assertEqual(len(blocks),text.count('\n')+1)
                if speakers:
                    self.assertIn('Locutor indefinido [Sobreposição]: 🙂 café\nsegunda linha',text)
                    self.assertNotIn('(Locutor',text)
        self.assertEqual(project,before)

    def test_timecode_click_after_free_selection_and_clean_right_panel(self):
        p=self.load();span=p.review_spans[0];self.select(p,span['start']+ranges.units('🙂 '),span['end'])
        self.assertIsNotNone(p.active_range)
        header=p.review_headers[0];cursor=p.preview.textCursor();cursor.clearSelection();cursor.setPosition(header['start']+1);p.preview.setTextCursor(cursor)
        self.assertIsNone(p.active_range);self.assertEqual(p.review_ids,['1','2'])
        self.assertEqual((p.review_player.context['start'],p.review_player.context['end']),(300,303))
        self.assertFalse(hasattr(p,'full_range_button'));self.assertFalse(hasattr(p,'internal_button'))
        self.assertTrue(p.selection_kind.isHidden());self.assertTrue(p.utterance_select.isHidden())
        # r3+: the speaker block ('Definir locutor') is always present when there are speakers.
        p.focus_identifiers(['4'])
        self.assertFalse(p.assignment_box.isHidden());self.assertEqual(p.assignment_buttons[None].toolTip(),'Sem locutor identificado')
        self.assertEqual(p.selection_speaker.text(),'Locutor indefinido [Sobreposição]')
        self.assertTrue(p.selection_info.isHidden())
        self.assertIn('italic',p.selection_timecode.styleSheet());self.assertIn(_C('#62C5E8'),p.selection_timecode.styleSheet())

    def test_unknown_is_retained_without_choice_and_assignments_stay_editable(self):
        p=self.load();before=copy.deepcopy(p.project['document']);p.focus_identifiers(['4'])
        from app.speaker_assignment import choose
        choose(p,None)
        self.assertEqual(p.project['edits']['assignments'],{})
        for key in ('speaker_01','speaker_02'):
            p.assignment_buttons[key].click();self.assertEqual(p.project['edits']['assignments'],{'4':key})
            self.assertFalse(p.assignment_box.isHidden());self.assertIn('[Sobreposição]',p.preview.toPlainText())
            self.assertEqual(p.project['document'],before)
            p.undo_review();p.focus_identifiers(['4']);self.assertEqual(p.project['edits']['assignments'],{})

    def test_native_copy_and_search_use_new_document_without_mutating_project(self):
        p=self.load();before=copy.deepcopy(p.project);p.search_text.setText('café')
        self.assertEqual(len(p.search_hits),2)
        for direction in (1,1,-1):
            p.find_in_text(direction);self.assertEqual(p.project,before)
        cursor=p.preview.textCursor();cursor.select(QTextCursor.SelectionType.Document);p.preview.setTextCursor(cursor)
        p.preview.copy();self.assertEqual(self.app.clipboard().text(),p.preview.toPlainText())
        self.assertIn(']\nLocutor 1:',p.preview.toPlainText())
