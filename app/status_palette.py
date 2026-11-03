from .theme import C, qss
"""Presentation-only task colors; mirrored and checked against Companion CSS."""
# r6 (03/11): downloading is green (it is going well); yellow/orange is kept for analysing and for
# a transcription processing. A download's finishing step is painted green by the queue.
_RAW = dict(waiting='#8999AD', analyzing='#E6B65E', downloading='#55E2AB',
              processing='#E6B65E', completed='#55E2AB', failed='#ED707A', cancelled='#667382')

class _ThemedColors(dict):
    """Raw values for comparisons/export; themed values when read for painting."""
    def __getitem__(self, key):
        return C(super().__getitem__(key))
    def get(self, key, default=None):
        return C(super().get(key, default)) if key in self else default


COLORS = _ThemedColors(_RAW)


def display_state(item, active_id=None, phase=None):
    status=item['status']
    if status=='running':
        return {'analyzing':'analyzing','downloading':'downloading','processing':'processing'}.get(phase,'waiting') if item['id']==active_id else 'waiting'
    return 'waiting' if status=='pending' else status

def colorize(widget,state):
    color=COLORS[state]
    widget.setProperty('taskState',state)
    widget.setStyleSheet(qss(f'QLabel#queueStatus {{color:{color};background:transparent;}} QProgressBar::chunk {{background:{color};}}'))
