from .theme import C, qss
"""Presentation-only task colors; mirrored and checked against Companion CSS."""
# v1.0.3 (option A): one colour for activity. Analysing/processing are neutral text (the green light
# on the task line shows the work); downloading/finishing/completed are green; red only for failures.
_RAW = dict(waiting='#8999AD', analyzing='#A1A1A8', downloading='#55E2AB',
              processing='#A1A1A8', finishing='#55E2AB', completed='#55E2AB', failed='#ED707A', cancelled='#667382')
_WORKING = ('analyzing', 'processing')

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
        return {'analyzing':'analyzing','downloading':'downloading','processing':'processing','finishing':'finishing'}.get(phase,'waiting') if item['id']==active_id else 'waiting'
    return 'waiting' if status=='pending' else status

def colorize(widget,state):
    color=COLORS[state];bar=COLORS['downloading'] if state in _WORKING else color   # bars: the activity green
    widget.setProperty('taskState',state)
    widget.setStyleSheet(qss(f'QLabel#queueStatus {{color:{color};background:transparent;}} QProgressBar::chunk {{background:{bar};}}'))
