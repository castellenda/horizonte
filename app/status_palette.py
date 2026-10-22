"""Presentation-only task colors; mirrored and checked against Companion CSS."""
COLORS = dict(waiting='#8999AD', analyzing='#62C5E8', downloading='#E6B65E',
              processing='#E6B65E', completed='#55E2AB', failed='#ED707A', cancelled='#667382')

def display_state(item, active_id=None, phase=None):
    status=item['status']
    if status=='running':
        return {'analyzing':'analyzing','downloading':'downloading','processing':'processing'}.get(phase,'waiting') if item['id']==active_id else 'waiting'
    return 'waiting' if status=='pending' else status

def colorize(widget,state):
    color=COLORS[state]
    widget.setProperty('taskState',state)
    widget.setStyleSheet(f'QLabel#queueStatus {{color:{color};background:#243241;}} QProgressBar::chunk {{background:{color};}}')
