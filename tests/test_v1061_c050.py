"""v1.0.6.1 c050 (05/12) - "Adicionar à fila" in the chat throws a chip to "Fila · N" at the top (the transcript clips'
flight) instead of a line of text under the buttons; with reduced motion the line stays (never a silent add)."""
import os
from unittest.mock import patch

import tests.test_v106 as base


class Toss(base.Base):
    def ready(self):
        w = self.window(); w.resize(1200, 860); w.show(); p = w.chat_download; q = w.download_queue
        p.composer.field.setText('https://example.org/v')
        with self.fake_start(w): p.send()
        self.catalog(w); self.app.processEvents()
        return w, p, q

    def add(self, w, p, q):
        with patch.object(w.card_controller, 'submit', side_effect=lambda: q.model.add(['https://example.org/v'], q.policy())), \
             patch.object(w.enqueue_button, 'isEnabled', return_value=True), \
             patch.object(type(p.queue_button), 'isVisible', return_value=True), \
             patch('app.clip_card.fly_to_queue') as fly:
            p.start(False)
        return fly

    def test_chip_flies_and_no_line_of_text(self):
        w, p, q = self.ready()
        with patch.dict(os.environ, HORIZON_REDUCE_MOTION='0'):
            fly = self.add(w, p, q)
        fly.assert_called_once(); self.assertIs(fly.call_args[0][1], p.queue_button)
        self.assertTrue(fly.call_args[0][2].startswith('⤓ '))
        self.assertEqual(p.options_note.text(), ''); self.assertTrue(p.options_note.isHidden())
        self.assertEqual(p.state, 'options')

    def test_reduced_motion_keeps_the_line(self):
        w, p, q = self.ready()
        fly = self.add(w, p, q)   # base.Base runs with HORIZON_REDUCE_MOTION=1
        fly.assert_not_called(); self.assertIn('Adicionado à fila', p.options_note.text())
