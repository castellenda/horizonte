from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from app.i18n import tr
import test_review_096 as base
from test_review_0983 import Device


class PlaybackSpeed0985(base.SelectionUI):
    def player(self):
        p=self.load();v=p.review_player;v.preview_delay.stop();v.timer.stop()
        v.device=Device();v.clip=Path(self.temp.name)/'clip.wav';v.clip.write_bytes(b'fixture')
        v.context=dict(key=('fixture',));v.loaded_key=('fixture',);v.duration=10;v.begin=300
        v.timeline.setRange(0,10000);v.timeline.setValue(2000);v.selection_playable=True
        return v

    def test_default_menu_and_context_typography(self):
        v=self.player();self.assertEqual(v.rate,1);v.populate_speeds()
        self.assertEqual([a.text() for a in v.speed_menu.actions()],['1×','1,5×','2×'])
        self.assertEqual([a.isChecked() for a in v.speed_menu.actions()],[True,False,False])
        self.assertFalse(hasattr(v,'stop_button'))
        for control in v.context_options.buttons:
            self.assertEqual(control.height(),v.play_button.height());self.assertIn('font-size:12px',control.styleSheet())

    def test_pause_uses_native_source_position_and_continue_preserves_it(self):
        v=self.player();v.rate=2;v.device_scale=2;v.device.pos=1234;v.playing=True
        v.rate_ready=(v.clip,2);v.play_clip=v.clip;v.toggle()
        self.assertEqual(v.timeline.value(),2468);self.assertEqual(v.play_button.text(),tr('Continuar'))
        self.assertEqual(v.play_button.property('playback_icon'),'play')
        v.toggle();self.assertEqual(v.device.plays[-1],(1234,5000))
        self.assertTrue(v.playing);self.assertEqual(v.play_button.property('playback_icon'),'pause')

    def test_rate_change_does_not_restart_or_autoplay_a_paused_selection(self):
        v=self.player();v.device.pos=2345;v.playing=False
        def ready(original,rate,factory,done):done(original,5,None)
        with patch.object(v.tempo,'request',side_effect=ready):v.set_rate(2)
        self.assertEqual(v.timeline.value(),2345);self.assertFalse(v.playing);self.assertFalse(v.device.opened)
        self.assertEqual(v.device.plays,[]);self.assertEqual(v.device_scale,2)
        v.play_loaded();self.assertEqual(v.device.plays[-1],(1172,5000));self.assertTrue(v.playing)
        v.set_rate(3);self.assertEqual(v.rate,2)

    def test_slider_drag_uses_source_time_at_double_speed(self):
        v=self.player();self.w.show();self.w.navigate('transcribe');QTest.qWait(30)
        v.rate=2;v.device_scale=2;v.rate_ready=(v.clip,2);v.play_clip=v.clip;v.playing=True;v.timeline.setEnabled(True)
        v.wave_seek(.7);self.assertEqual(v.device.plays[-1],(3500,5000))
        v.tick();self.assertAlmostEqual(v.waveform.position,.7);self.assertTrue(v.clock.text().startswith('00:05:07.000'))

    def test_speed_label_follows_language_without_resizing(self):
        p=self.load();v=p.review_player;v.preview_delay.stop();v.set_rate(1.5)
        try:
            self.w.interface_language.setCurrentIndex(self.w.interface_language.findData('en'));QTest.qWait(20)
            self.assertEqual(v.speed_button.text(),'1.5×');self.assertEqual(v.speed_button.toolTip(),'Playback speed')
            self.w.interface_language.setCurrentIndex(self.w.interface_language.findData('de'));QTest.qWait(20)
            self.assertEqual(v.speed_button.text(),'1,5×');self.assertEqual(v.speed_button.toolTip(),'Wiedergabegeschwindigkeit')
        finally:self.w.interface_language.setCurrentIndex(self.w.interface_language.findData('pt_BR'))
