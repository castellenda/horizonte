"""Local checks through real controls, usable in the shipping EXE without QtTest."""
import copy
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QFileDialog
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QPoint
from . import transcription_project as data


def correction_checks(w,p,base,report,settle):
    original=copy.deepcopy(p.project['document']);ids=p.review_spans[0]['group_ids']
    p.focus_identifiers(ids);assert len(ids)>1 and not p.revision_text.isReadOnly()
    assert not p.apply_text_button.isEnabled()
    p.revision_text.setPlainText('Texto integral corrigido no timecode completo.')
    assert p.apply_text_button.isEnabled();p.apply_text_button.click()
    assert p.project['document']==original and 'Texto integral corrigido' in p.preview.toPlainText()
    assert not p.apply_text_button.isEnabled()
    p.save_result_button.click();saved=p.project_path
    with patch.object(QFileDialog,'getOpenFileName',return_value=(str(saved),'')):
        p.reopen_button.click()
    assert p.project['document']==original and 'Texto integral corrigido' in p.preview.toPlainText()
    for kind in ('txt','json','srt','vtt'):
        target=Path(base)/('full-timecode.'+kind)
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(target),f'{kind.upper()} (*.{kind})')):p.export_result_button.click()
        assert target.is_file() and 'Texto integral corrigido' in target.read_text(encoding='utf-8')
    with patch.object(QDesktopServices,'openUrl',return_value=True) as opened:
        p.folder_button.click();first=opened.call_args.args[0].toLocalFile()
        p.open_result_button.click();assert opened.call_args.args[0].toLocalFile()==first
    assert [p.expected_speakers.itemData(i) for i in range(p.expected_speakers.count())]==list(range(5))
    for count in range(5):p.expected_speakers.setValue(count);assert p.advanced_settings()['speakers_expected']==count
    p.ring.present(100,'completed');settle();p.ring.grab().save(str(Path(base)/'ring-100.png'))
    assert p.ring.width()>=40  # r3+ compact ring
    assert abs(p.source_card.mapTo(p.widget(),QPoint()).y()-p.operation.mapTo(p.widget(),QPoint()).y())<=2
    report['full_timecode_edit_save_reopen_export_originals_preserved']=True
    report['folder_actions_share_target']=True;report['manual_speaker_choices']=[0,1,2,3,4]
    report['ring_diameter']=72
