import copy,json
from pathlib import Path
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from app import transcription_project as data
import test_review_096 as base

class OneClick(base.SelectionUI):
    def test_reading_anchor_identity_and_direct_switch(self):
        p=self.load();self.w.resize(1672,1000);self.w.show();self.w.navigate('transcribe');QTest.qWait(50)
        # Repeated fixture utterances make a real, scrollable editor.
        project=p.project;original=copy.deepcopy(project['document']['segments']);rows=[]
        for n in range(30):
            row=copy.deepcopy(original[3]);row.update(id=str(100+n),start=400+n*3,end=402+n*3,text='Fala para preservar posição de leitura e identificação estável.')
            rows.append(row)
        project['document']['segments']=rows;p.render_project();p.focus_identifiers(['115']);QTest.qWait(30)
        before=copy.deepcopy(project['document']);groups=[g['ids'] for g in data.groups(project)]
        span=next(s for s in p.review_spans if s['id']=='115');cursor=QTextCursor(p.preview.document());cursor.setPosition(span['start']);cursor.setPosition(span['end'],QTextCursor.MoveMode.KeepAnchor);p.preview.setTextCursor(cursor)
        p.preview.verticalScrollBar().setValue(max(0,p.preview.verticalScrollBar().value()-2))
        def top():
            s=next(s for s in p.review_spans if s['id']=='115');c=QTextCursor(p.preview.document());c.setPosition(s['start']);return p.preview.cursorRect(c).top()
        anchor=top();selected=p.preview.textCursor().selectedText()
        self.assertGreaterEqual(anchor,0);self.assertLess(anchor,p.preview.viewport().height())
        output=Path('data/companion-09103/speaker');output.mkdir(parents=True,exist_ok=True)
        p.preview.grab().save(str(output/'before.png'));positions=[]
        self.assertFalse(hasattr(p,'assignment_apply'))
        for key in ('speaker_01','speaker_02','speaker_01'):
            p.assignment_buttons[key].click();QTest.qWait(30)
            self.assertEqual(project['edits']['assignments'],{'115':key});self.assertEqual(project['document'],before)
            self.assertEqual([g['ids'] for g in data.groups(project)],groups)
            self.assertEqual(p.review_ids,['115']);self.assertEqual(p.preview.textCursor().selectedText(),selected)
            self.assertEqual(top(),anchor);self.assertFalse(p.assignment_box.isHidden())
            positions.append(dict(speaker=key,anchor_y=top(),scroll=p.preview.verticalScrollBar().value()))
            p.preview.grab().save(str(output/(key+'.png')))
        (output/'validation.json').write_text(json.dumps(dict(passed=True,fixture=True,anchor_before=anchor,positions=positions,preserved=['text','timestamps','segment IDs','selection','highlight','group boundaries']),indent=2),encoding='utf-8')
        p.save_project();p.load_project(p.project_path);self.assertEqual(p.project['edits']['assignments'],{'115':'speaker_01'})
        p.undo_review();self.assertEqual(p.project['edits']['assignments'],{'115':'speaker_02'})
