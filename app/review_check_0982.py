"""Opt-in source/frozen checks of search and inline names; isolated QA data only."""
import copy,time
from pathlib import Path
from PySide6.QtCore import Qt,QSignalBlocker
from PySide6.QtGui import QTextCursor
from . import transcription_project as data
from .review_selection import units


def usability_checks(w,p,base,report,settle):
    saved=copy.deepcopy(p.project);original=copy.deepcopy(saved['document'])
    first=p.project['document']['segments'][0]
    data.edit_text(p.project,first['id'],'🙂 café café FILME filme único.')
    p.render_project();p.focus_identifiers([first['id']])
    span=next(s for s in p.review_spans if s['id']==first['id'])
    cursor=p.preview.textCursor();cursor.setPosition(span['start']+units('🙂 '));cursor.setPosition(span['start']+units('🙂 café'),QTextCursor.MoveMode.KeepAnchor);p.preview.setTextCursor(cursor)
    selection=(cursor.anchor(),cursor.position());review=copy.deepcopy(p.active_range);context=p.review_player.context['key'];draft=p.revision_text.toPlainText()
    p.search_text.setText('filme');assert len(p.search_hits)==2
    assert p.search_active==0;p.search_next.click();assert p.search_active==1;p.search_next.click();assert p.search_active==0
    p.search_previous.click();assert p.search_active==1
    assert (p.preview.textCursor().anchor(),p.preview.textCursor().position())==selection
    assert p.active_range==review and p.review_player.context['key']==context and p.revision_text.toPlainText()==draft
    extras=p.preview.extraSelections();assert extras[-1].format.background().color()!=extras[-2].format.background().color()
    for query,total in (('único',1),('café',sum(data.text_for(p.project,r).casefold().count('café') for r in p.project['document']['segments'])),('sem_resultado_0982',0),('00:05',0),('Locutor',0)):
        p.search_text.setText(query);assert len(p.search_hits)==total,(query,p.search_hits)
    p.search_text.setText('🙂');assert len(p.search_hits)==1
    a,b=p.search_hits[0];assert b-a==2
    p.search_text.setText('filme');p.focus_identifiers([first['id']]);p.revision_text.setPlainText('Uma fala corrigida com filme.');p.apply_text_button.click()
    assert len(p.search_hits)==1 and p.project['document']==original
    report['search_body_only_unicode_navigation_selection_correction']=True
    # Use the existing project fixture, adding detected IDs without changing
    # configured expectations. These are QA-only copies, never user files.
    p.project=copy.deepcopy(saved);p.expected_speakers.setValue(1)
    identifiers=list(p.project['document']['speakers'])
    for n in range(len(identifiers),7):p.project['document']['speakers'][f'speaker_{n+1:02}']={}
    full=copy.deepcopy(p.project)
    for count in (1,2,3,4,7):
        p.project=copy.deepcopy(full);p.project['document']['speakers']={k:v for k,v in list(full['document']['speakers'].items())[:count]}
        # Rows referencing removed speakers are not rendered in this geometry
        # case; use a valid subset instead of manufacturing speaker matches.
        p.project['document']['segments']=[r for r in p.project['document']['segments'] if r.get('speaker_id') in p.project['document']['speakers']]
        p.render_project();w.resize(1672,1000);p.advanced_fold.setChecked(True);settle();p.update_layout_size();settle()
        assert len(p.participant_fields)==count and p.expected_speakers.value()==1
        assert p.rename_button.isHidden() and p.merge_button.isHidden()
        fields=list(p.participant_fields.values());assert all(f.width()>70 and f.height()==34 for f in fields)
        assert p.participant_columns==1  # v1.0.4 redesign: one speaker per row (color, name, count)
        w.grab().save(str(base/f'participants-{count}.png'))
    p.project=copy.deepcopy(full);p.render_project();original=copy.deepcopy(p.project['document'])
    ids=list(p.participant_fields)
    for key,name in zip(ids[:2],('Pedro','Pedro Paulo')):
        field=p.participant_fields[key];field.setText(name);field.setModified(True);field.editingFinished.emit()
        assert data.name(p.project,key)==name
    history=len(p.project['history']);p.participant_fields[ids[0]].editingFinished.emit();assert len(p.project['history'])==history
    p.participant_fields[ids[0]].setText(' ');p.participant_fields[ids[0]].setModified(True);p.participant_fields[ids[0]].editingFinished.emit();assert data.name(p.project,ids[0])=='Pedro'
    assert p.project['document']==original
    path=base/'inline-project.json';data.save(p.project,path);p.load_project(path)
    assert [data.name(p.project,key) for key in ids[:2]]==['Pedro','Pedro Paulo']
    for kind in ('txt','srt','vtt','json'):
        target=base/('inline.'+kind);data.export(p.project,target,kind)
        assert 'Pedro' in target.read_text(encoding='utf-8')
    p.undo_review();assert data.name(p.project,ids[1])!='Pedro Paulo';p.undo_review();assert data.name(p.project,ids[0])!='Pedro'
    data.merge(p.project,ids[1],ids[0]);data.save(p.project,path);p.load_project(path)
    assert ids[1] not in p.participant_fields and len(p.participant_fields)==6
    report['inline_1_2_3_4_7_rename_save_exports_undo_legacy_merge']=True
    p.project=copy.deepcopy(saved);p.render_project();p.search_text.setText('café');p.advanced_fold.setChecked(True)
    from .i18n import tr
    for language in ('pt_BR','en','es','de'):
        w.interface_language.setCurrentIndex(w.interface_language.findData(language))
        for width,height in ((1672,1000),(1100,800),(850,650)):
            w.resize(width,height);settle();p.update_layout_size();settle()
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.text_card);settle()
            assert p.search_text.width()>=80 and p.search_count.width()>=p.search_count.fontMetrics().horizontalAdvance(p.search_count.text())
            assert p.search_previous.width()==p.search_next.width()>=24  # r3+ compact buttons
            for value in (0,67,100):p.ring.present(value,'completed' if value==100 else 'processing');assert p.ring.width()>=40
            p.started=time.monotonic()-65;p.eta=15;p.result=False;p.tick();assert (tr('Tempo estimado')+': ') in p.timing.text()
            p.result=True;p.tick();assert p.timing.text().endswith('—') and '1:05' in p.timing.text()
            w.grab().save(str(base/f'ux0982-{language}-{width}.png'))
            if p.tabbed:p.compact_tabs.setCurrentWidget(p.input_scroller);settle();p.update_layout_size();settle()
            for field in p.participant_fields.values():assert field.width()>=70
            w.grab().save(str(base/f'ux0982-{language}-{width}-participants.png'))
    p.search_text.clear();p.started=0
    report['ux0982_four_languages_three_windows_ring_eta']=True
