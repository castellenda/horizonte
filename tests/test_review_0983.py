import copy,tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QCheckBox
from app.ui import STYLE
from app import transcription_project as data,review_selection as ranges
from app.switch import Switch
import test_review_096 as base


class Device:
    def __init__(self):self.opened=True;self.pos=1000;self.plays=[];self.pauses=0
    def open(self,path):self.opened=True
    def play(self,position=0,end=None):self.pos=position;self.plays.append((position,end))
    def position(self):return self.pos
    def mode(self):return 'playing'
    def pause(self):self.pauses+=1
    def close(self):self.opened=False


class Refinements0983(base.SelectionUI):
    def setUp(self):super().setUp();self.w.setStyleSheet(STYLE)

    def test_switches_have_no_old_boxes_and_keep_options_keyboard_and_dependencies(self):
        p=self.load();self.w.show();self.w.navigate('transcribe');p.advanced_fold.setChecked(True)
        self.assertEqual(p.advanced_group.findChildren(QCheckBox),[])
        for switch in (p.identify_speakers,p.include_timecodes,p.range_enabled):self.assertIsInstance(switch,Switch)
        p.identify_speakers.setChecked(False);p.identify_speakers.setFocus();QTest.keyClick(p.identify_speakers,Qt.Key.Key_Space)
        self.assertTrue(p.identify_speakers.isChecked());self.assertTrue(p.expected_speakers.isEnabled())
        p.include_timecodes.setChecked(True);p.range_enabled.setChecked(True);p.range_start.setText('00:01:00');p.range_end.setText('00:01:20')
        options=p.advanced_settings();self.assertEqual((options['speakers'],options['timecodes'],options['start'],options['end']),(True,True,60,80))
        p.lock_advanced(True);self.assertFalse(p.range_enabled.isEnabled());self.assertFalse(p.identify_speakers.isEnabled());p.lock_advanced(False)
        p.identify_speakers.setChecked(False);self.assertFalse(p.expected_speakers.isEnabled());self.assertTrue(p.range_enabled.isEnabled())

    def test_assignment_is_explicit_scoped_reversible_and_keeps_overlap(self):
        p=self.load();original=copy.deepcopy(p.project['document']);rows=p.project['document']['segments'];other=copy.deepcopy(rows[3]);other.update(id='6',start=320,end=321);rows.append(other)
        original=copy.deepcopy(p.project['document']);data.rename(p.project,'speaker_01','João');p.render_project();p.focus_identifiers(['4'])
        self.assertIn('João',p.assignment_buttons['speaker_01'].toolTip());self.assertFalse(p.assignment_apply.isEnabled())
        p.assignment_buttons['speaker_01'].click();self.assertTrue(p.assignment_apply.isEnabled());self.assertNotIn('4',p.project['edits']['assignments'])
        with patch.object(p,'start',side_effect=AssertionError('No ML')):p.assignment_apply.click()
        self.assertEqual(p.project['edits']['assignments'],{'4':'speaker_01'});self.assertEqual(p.project['document'],original)
        self.assertIn('Sobreposição',p.preview.toPlainText());self.assertFalse(p.assignment_apply.isEnabled())
        p.save_project();p.load_project(p.project_path)
        for kind in ('txt','srt','vtt','json'):
            target=Path(self.temp.name)/('assigned.'+kind);data.export(p.project,target,kind);self.assertIn('João',target.read_text(encoding='utf-8'))
        p.undo_review();self.assertNotIn('4',p.project['edits']['assignments']);self.assertEqual(p.project['document'],original)
        p.focus_identifiers(['4']);p.assignment_buttons['speaker_02'].click();p.assignment_apply.click();self.assertEqual(p.project['edits']['assignments'],{'4':'speaker_02'})
        self.assertNotIn(None,p.assignment_buttons);p.undo_review()
        self.assertNotIn('4',p.project['edits']['assignments']);self.assertNotIn('6',p.project['edits']['assignments']);self.assertTrue(rows[3]['overlap'])

    def test_partial_words_never_relabel_unselected_remainder(self):
        p=self.load();s=p.review_spans[0];a=s['start']+ranges.units('🙂 ');self.select(p,a,a+4)
        self.assertIsNotNone(p.active_range);before=copy.deepcopy(p.project)
        self.assertFalse(p.assignment_apply.isEnabled());self.assertIsNone(p.assignment_state)
        p.assignment_apply.click();self.assertEqual(p.project,before)
        self.assertIn('00:05:',p.selection_timecode.text());self.assertIn('#62C5E8',p.selection_timecode.styleSheet());self.assertIn('italic',p.selection_timecode.styleSheet())
        cursor=p.preview.textCursor();cursor.clearSelection();cursor.setPosition(p.review_headers[0]['start']+1);p.preview.setTextCursor(cursor);self.assertIsNotNone(p.assignment_state)
        self.assertFalse(hasattr(p,'internal_button'));self.assertTrue(p.utterance_select.isHidden())

    def test_stale_assignment_choice_does_not_leak_to_another_utterance(self):
        p=self.load();p.focus_identifiers(['4']);p.assignment_buttons['speaker_02'].click();self.assertTrue(p.assignment_apply.isEnabled())
        p.focus_identifiers(['1']);self.assertFalse(p.assignment_apply.isEnabled());p.assignment_apply.click();self.assertEqual(p.project['edits']['assignments'],{})

    def prepared(self,playing=False):
        p=self.load();self.w.resize(1672,1000);self.w.show();self.w.navigate('transcribe');QTest.qWait(40)
        player=p.review_player;player.preview_delay.stop();player.timer.stop();player.device=Device()
        player.context=dict(key=('test',));player.loaded_key=('test',);player.clip=Path(self.temp.name)/'clip.wav';player.clip.write_bytes(b'unit fixture')
        player.begin=300;player.duration=12;player.timeline.setRange(0,12000);player.timeline.setValue(1000);player.timeline.setEnabled(True);player.playing=playing
        return player

    def test_slider_click_drag_preview_and_one_real_seek_on_release(self):
        player=self.prepared(True);slider=player.timeline;width=slider.width();y=slider.height()//2
        QTest.mousePress(slider,Qt.MouseButton.LeftButton,pos=QPoint(round(width*.25),y));self.assertTrue(slider.isSliderDown());self.assertEqual(player.device.pauses,1)
        initial=player.waveform.position;self.assertIn('00:05:0',player.clock.text())
        QTest.mouseMove(slider,QPoint(round(width*.65),y));self.assertGreater(player.waveform.position,initial);self.assertEqual(player.device.plays,[])
        preview=slider.sliderPosition();player.tick();self.assertEqual(slider.sliderPosition(),preview)
        QTest.mouseRelease(slider,Qt.MouseButton.LeftButton,pos=QPoint(round(width*.65),y))
        self.assertTrue(player.playing);self.assertEqual(len(player.device.plays),1);self.assertLess(abs(slider.value()-7800),350)
        self.assertEqual(player.play_button.property('playback_icon'),'pause');self.assertEqual(player.play_button.text(),'Pausar')
        player.toggle();self.assertFalse(player.playing);self.assertEqual(player.play_button.property('playback_icon'),'play')

    def test_paused_drag_clamps_bounds_and_does_not_autoplay(self):
        player=self.prepared(False);slider=player.timeline;y=slider.height()//2
        QTest.mousePress(slider,Qt.MouseButton.LeftButton,pos=QPoint(slider.width()//2,y));QTest.mouseMove(slider,QPoint(slider.width()+200,y))
        self.assertTrue(player.clock.text().startswith('00:05:12.000'))
        QTest.mouseRelease(slider,Qt.MouseButton.LeftButton,pos=QPoint(slider.width()+200,y));self.assertEqual(slider.value(),12000);self.assertEqual(player.device.plays,[])
        player.wave_seek(-1);self.assertEqual(slider.value(),0);player.wave_seek(2);self.assertEqual(slider.value(),12000)
        player.stop();self.assertEqual(player.play_button.property('playback_icon'),'play')
