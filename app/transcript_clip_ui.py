"""r4: "Baixar trecho" / "Gerar corte" from the selected speech, inside the
Fala selecionada card. The selection (text drag or timecode click) fills the
interval; the user may adjust it before confirming."""
import json
import os
import sys
from pathlib import Path
from PySide6.QtCore import QProcess, QTimer, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLineEdit, QProgressBar, QVBoxLayout, QWidget, QFileDialog
from .interface import label, button, compact
from .i18n import tr, message
from . import transcript_clip as clip
from .paths import data_dir, root
from .partial_download_ui import TimecodeEdit
from .partial_download import timestamp as hms, seconds as parse_hms


from PySide6.QtWidgets import QLabel


class StatusLabel(QLabel):
    """Takes no room while empty (r6: no empty band below the buttons)."""
    def setText(self, text):
        super().setText(text); self.setVisible(bool(text))


def build(p, box):
    p.clip_box = QWidget(); p.clip_box.setMinimumWidth(0)
    layout = QVBoxLayout(p.clip_box); layout.setContentsMargins(0, 6, 0, 0); layout.setSpacing(6)
    line = QFrame(); line.setObjectName('separator'); line.setFixedHeight(1); layout.addWidget(line)
    p.clip_title = label(tr('Trecho do vídeo'), 'fieldLabel'); layout.addWidget(p.clip_title)
    times = QHBoxLayout(); times.setSpacing(6)
    # r6: the same timecode field as Baixar > Selecionar trecho (HH:MM:SS, never cut).
    # The precise selection (milliseconds) is kept internally until the user edits a field.
    p.clip_start = TimecodeEdit(); p.clip_end = TimecodeEdit(); p.clip_exact = None
    for caption, field in ((tr('Início'), p.clip_start), (tr('Fim'), p.clip_end)):
        text = label(caption, 'muted'); text.setWordWrap(False); times.addWidget(text)
        field.textEdited.connect(lambda *_: (setattr(p, 'clip_exact', None), refresh(p))); times.addWidget(field)
    times.addStretch(1)
    layout.addLayout(times)
    layout.addSpacing(4)  # r6 revisão: a little more air between the times and the buttons
    p.clip_note = label('', 'muted'); p.clip_note.setWordWrap(True); p.clip_note.setObjectName('error'); layout.addWidget(p.clip_note)
    actions = QHBoxLayout(); actions.setSpacing(6)
    p.clip_action = compact(button(tr('Baixar trecho'), 'download', lambda: run(p)), 28)
    p.clip_enqueue = compact(button(tr('Adicionar à fila'), 'download', lambda: enqueue(p)), 28)
    p.clip_enqueue.setToolTip(tr('Adiciona este trecho direto à fila, com o formato e a resolução escolhidos em Baixar.'))
    p.clip_enqueue_guard = None
    p.clip_folder = compact(button('', 'folder', lambda: choose_folder(p)), 28); p.clip_folder.setFixedWidth(30)
    p.clip_folder.setAccessibleName(tr('Alterar pasta do corte'))
    p.clip_cancel = compact(button(tr('Cancelar'), 'close', lambda: cancel(p)), 28); p.clip_cancel.setObjectName('danger')
    actions.addWidget(p.clip_action); actions.addWidget(p.clip_enqueue); actions.addWidget(p.clip_folder); actions.addWidget(p.clip_cancel); actions.addStretch(1)
    layout.addLayout(actions)
    p.clip_progress = QProgressBar(); p.clip_progress.setRange(0, 100); p.clip_progress.setTextVisible(False); p.clip_progress.setFixedHeight(4)
    layout.addWidget(p.clip_progress)
    p.clip_status = StatusLabel(); p.clip_status.setObjectName('muted'); p.clip_status.setWordWrap(True); p.clip_status.setProperty('i18n_verbatim', True)
    p.clip_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); layout.addWidget(p.clip_status)
    box.addWidget(p.clip_box)
    p.clip_process = None; p.clip_job = None; p.clip_job_path = None; p.clip_buffer = ''; p.clip_destination = None
    p.clip_cancel.hide(); p.clip_progress.hide(); p.clip_box.hide(); p.clip_status.setText('')
    # Every selection already goes through show_selection_time (text drag or timecode click).
    original = p.show_selection_time
    def show_selection_time(start, end, precise=True):
        original(start, end, precise); select(p, start, end, precise)
    p.show_selection_time = show_selection_time


def kind(p):
    return clip.source_of(getattr(p, 'project', None)) if getattr(p, 'project', None) else (None, '')


def select(p, start, end, precise=True):
    if p.clip_process is not None: return  # do not move a running cut
    # Whole seconds on screen (start rounded down, end up: never cuts the speech); exact values kept.
    import math
    p.clip_exact = (float(start), float(end))
    p.clip_start.setText(hms(math.floor(start))); p.clip_end.setText(hms(math.ceil(end)))
    p.clip_shown = (p.clip_start.text(), p.clip_end.text())
    p.clip_precise = bool(precise); p.clip_status.setText(''); refresh(p)


def interval(p):
    if getattr(p, 'clip_exact', None) and getattr(p, 'clip_shown', None) == (p.clip_start.text(), p.clip_end.text()):
        start, end = p.clip_exact  # untouched fields: the precise selection
    else:
        start = parse_hms(p.clip_start.text()); end = parse_hms(p.clip_end.text())
    clip.check_interval(start, end, None)  # the engines validate against the real media duration
    return start, end


def refresh(p):
    project = getattr(p, 'project', None)
    p.clip_box.setVisible(bool(project and p.clip_start.text()))
    if not project: return
    what, value = kind(p); running = p.clip_process is not None
    p.clip_folder.setVisible(what == 'local' and not running)
    p.clip_cancel.setVisible(running); p.clip_progress.setVisible(running)
    p.clip_action.setText(tr('Gerar corte') if what == 'local' else tr('Baixar trecho'))
    p.clip_enqueue.setVisible(what == 'url' and youtube_id(value) is not None)
    from .visuals import icon
    p.clip_action.setIcon(icon('file' if what == 'local' else 'download'))
    try:
        start, end = interval(p); error = ''
    except ValueError as exc:
        error = str(exc)
    if what is None: error = error or value
    p.clip_action.setEnabled(not error and not running and not p.busy())
    import time
    guarded = bool(p.clip_enqueue_guard and time.monotonic() < p.clip_enqueue_guard)
    p.clip_enqueue.setEnabled(not error and not running and not guarded)
    if running: return
    # r6: no permanent explanation - only real errors, and a warning when the interval is
    # approximate (selection inside a phrase without word timings), so a cut is never wrong silently.
    warning = '' if error or getattr(p, 'clip_precise', True) or getattr(p, 'clip_exact', None) is None or getattr(p, 'clip_shown', None) != (p.clip_start.text(), p.clip_end.text()) \
        else tr('Aproximado: usa os limites das frases selecionadas.')
    p.clip_note.setText(message(error) if error else warning); p.clip_note.setVisible(bool(error or warning))
    if what == 'local': p.clip_folder.setToolTip(tr('Salvar em') + ' ' + str(destination(p)))


def destination(p):
    what, value = kind(p)
    if p.clip_destination: return Path(p.clip_destination)
    return (value.parent / 'Cortes') if what == 'local' else Path.home()


def choose_folder(p):
    chosen = QFileDialog.getExistingDirectory(p, tr('Pasta do corte'), str(destination(p) if destination(p).exists() else destination(p).parent))
    if chosen: p.clip_destination = chosen; refresh(p)


def run(p):
    what, value = kind(p)
    try: start, end = interval(p)
    except ValueError as exc: p.clip_status.setText(message(str(exc))); return
    if what == 'url': send_to_download(p, value, start, end)
    elif what == 'local': start_cut(p, value, start, end)
    else: p.clip_status.setText(message(value))


def send_to_download(p, url, start, end):
    """Reuse the history "Baixar novamente" path: Baixar opens with the interval filled."""
    w = p.window; record = clip.download_record(url, start, end)
    if w.busy() and not (w.catalog and w.catalog_url == url and not w.playlist):
        p.clip_status.setText(tr('Aguarde a operação atual em Baixar terminar e tente de novo.')); return
    if hasattr(w, 'card_controller'): w.card_controller.allow_repeat()
    w.navigate('download')
    if w.catalog and not w.playlist and w.catalog_url == url:
        w.url.setText(url); w.auto_timer.stop()  # metadata still valid: no new analysis
        w.partial_controls.restore(record); w.update_download_state()
    else:
        w.partial_controls.restore(record); w._partial_repeat_record = record
        w.prepare_redownload(url)
    p.clip_status.setText('')  # Baixar is now open with the interval filled


def youtube_id(url):
    from urllib.parse import urlparse, parse_qs
    try: parsed = urlparse(str(url))
    except ValueError: return None
    host = (parsed.hostname or '').lower()
    if host == 'youtu.be': value = parsed.path.strip('/').split('/')[0]
    elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com'):
        value = (parse_qs(parsed.query).get('v') or [''])[0]
        if not value and parsed.path.startswith(('/shorts/', '/live/')): value = parsed.path.split('/')[2]
    else: return None
    import re
    return value if re.fullmatch(r'[A-Za-z0-9_-]{11}', value or '') else None


def enqueue(p):
    """r6: add the selected interval straight to the download queue, without leaving the
    transcription. Times and download settings are captured now; a later selection never
    changes a task already added."""
    import math, time
    from .partial_download import create
    what, url = kind(p); w = p.window; q = w.download_queue
    if what != 'url' or not youtube_id(url):
        p.clip_status.setText(tr('Trechos de vídeo podem ir para a fila só quando a origem é do YouTube.')); return
    if p.clip_enqueue_guard and time.monotonic() < p.clip_enqueue_guard: return  # double click
    try:
        start, end = interval(p)
        project = getattr(p, 'project', None) or {}
        duration = float((project.get('document') or {}).get('metadata', {}).get('duration') or 0) or None
        if duration is None: raise ValueError(tr('A duração da mídia não é conhecida; use Baixar trecho.'))
        clip.check_interval(start, end, duration)
        if q.model is None: raise ValueError(tr('Fila indisponível.'))
        job = q.policy()
        job['url'] = url
        job['clip'] = create(url, youtube_id(url), duration, hms(math.floor(start)), hms(min(math.ceil(end), int(duration))))
        if not q.confirm(job): return
        title = (project.get('source') or {}).get('title') or w.windowTitle()
        ids = q.add([url], job, title)
        if not ids or any(q.model.get(i) is None for i in ids): raise ValueError(tr('A fila não confirmou a tarefa.'))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.clip_status.setText(message(str(exc))); return
    p.clip_enqueue_guard = time.monotonic() + 1.0
    from .partial_download import label as interval_label
    fly = getattr(p, 'clip_fly', None)
    if fly is not None:   # c035: the chip flies to "Fila" at the top instead of a line of text under the buttons
        p.clip_status.setText('')
        try: fly('⤓ ' + interval_label(job['clip']))
        except Exception: p.clip_status.setText(tr('Trecho adicionado à fila: ') + interval_label(job['clip']))
    else: p.clip_status.setText(tr('Trecho adicionado à fila: ') + interval_label(job['clip']))
    refresh(p); QTimer.singleShot(1050, p.clip_enqueue, lambda: refresh(p))


def start_cut(p, source, start, end):
    job = clip.new_job(source, start, end, destination(p))
    folder = data_dir() / 'jobs'; folder.mkdir(parents=True, exist_ok=True)
    p.clip_job = job; p.clip_job_path = folder / f'cut-{job["id"]}.json'
    p.clip_job_path.write_text(json.dumps(job, ensure_ascii=False), encoding='utf-8')
    p.clip_buffer = ''; p.clip_temporary = None; p.clip_result = None
    process = QProcess(p); p.clip_process = process
    process.readyReadStandardOutput.connect(lambda: read(p)); process.finished.connect(lambda *a: finished(p, *a))
    args = ['--cut-worker', str(p.clip_job_path)]
    if not getattr(sys, 'frozen', False): args.insert(0, str(root() / 'main.py'))
    p.clip_progress.setValue(0); p.clip_status.setText(tr('Gerando corte…')); refresh(p)
    process.start(sys.executable, args)
    from .perf_log import Meter
    p.clip_meter = Meter('cut').attach(process, p)


def read(p):
    if not p.clip_process: return
    p.clip_buffer += bytes(p.clip_process.readAllStandardOutput()).decode('utf-8', 'replace')
    *lines, p.clip_buffer = p.clip_buffer.split('\n')
    for line in lines:
        try: event = json.loads(line)
        except ValueError: continue
        name = event.get('event')
        if getattr(p, 'clip_meter', None): p.clip_meter.observe(event)
        if name == 'cut_started': p.clip_temporary = event.get('temporary')
        elif name == 'cut_progress': p.clip_progress.setValue(int(event.get('percent') or 0))
        elif name == 'cut_stage': p.clip_status.setText(message(event['message']))
        elif name == 'cut_complete':
            p.clip_result = event['path']; p.clip_progress.setValue(100)
            height = event.get('height'); detail = f' · {height}p' if height else ''
            p.clip_status.setText(tr('Corte salvo: ') + Path(event['path']).name + detail)
            p.clip_status.setToolTip(event['path'])
        elif name in ('cut_error', 'cut_cancelled'): p.clip_status.setText(message(event.get('message', '')))


def cancel(p):
    process = p.clip_process
    if not process: return
    p.clip_status.setText(tr('Cancelando o corte…')); p.clip_cancel.setEnabled(False)
    pid = process.processId()
    try:
        if os.name != 'nt' and pid: os.killpg(pid, 15)  # worker + FFmpeg share a process group
        elif pid:  # Windows: whole tree (worker + FFmpeg), same as the transcription cancel
            import subprocess
            subprocess.Popen(['taskkill', '/PID', str(pid), '/T', '/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        else: process.kill()
    except (OSError, ProcessLookupError): process.kill()
    QTimer.singleShot(3000, lambda: p.clip_process is process and process.kill())


def finished(p, code, *unused):
    process = p.clip_process
    if process is None: return
    read(p); p.clip_process = None; process.deleteLater()
    cancelled = not p.clip_cancel.isEnabled()
    p.clip_cancel.setEnabled(True)
    meter = getattr(p, 'clip_meter', None); p.clip_meter = None
    if meter: meter.finish(p.window.store, 'cancelled' if cancelled else 'completed' if code == 0 and getattr(p, 'clip_result', None) else 'failed')
    for path in (getattr(p, 'clip_temporary', None),):
        if path: Path(path).unlink(missing_ok=True)  # never leave partial files behind
    if p.clip_job_path: p.clip_job_path.unlink(missing_ok=True)
    if cancelled: p.clip_status.setText(tr('Corte cancelado. Nenhum arquivo foi criado.'))
    elif code and not p.clip_status.text(): p.clip_status.setText(tr('O corte falhou.'))
    refresh(p)


def busy(p):
    return getattr(p, 'clip_process', None) is not None
