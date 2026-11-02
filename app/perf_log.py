"""Lightweight local performance log (r5).

One JSON line per finished task (download, analysis, transcription, local cut),
never one per event. Phase times come from the events the workers already emit;
CPU and memory come from sampling the worker's process tree every 5 s (psutil),
so the cost is a few system calls per task, not per progress update.

Privacy: no URL, title, file name or path is ever written - only the platform
name (YouTube, Vimeo, Arquivo local...), sizes, durations and timings.

Files (inside the app data folder):
  diagnostics/desempenho.jsonl     the log (rotates at 5 MB to desempenho.1.jsonl)
  diagnostics/resumo.md            summary rewritten every 20 downloads or 10 transcriptions
  diagnostics/estado.json          counters for the next summary
"""
import json
import os
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 1
SAMPLE_MS = 5000
MAX_BYTES = 5 * 1024 * 1024
SUMMARY_EVERY = {'download': 20, 'transcription': 10}
SETTING = 'performance_log'


def directory():
    from .paths import data_dir
    path = data_dir() / 'diagnostics'
    path.mkdir(exist_ok=True)
    return path


def enabled(store):
    try:
        return store.get(SETTING, '1') == '1'
    except Exception:
        return False


def _ytdlp_version():
    try:
        from importlib.metadata import version
        return version('yt-dlp')
    except Exception:
        return None


class Meter:
    """Measures one worker run. Cheap: a dict update per event, a 5 s sampler."""

    def __init__(self, kind, process=None, **fields):
        self.kind = kind
        self.started = time.monotonic()
        self.phases = {}
        self.current = None
        self.fields = dict(fields)
        self.peak_rss = 0
        self.cpu = {}          # pid -> last seen user+system seconds
        self.samples = 0
        self.process = process
        self.timer = None
        self.done = False
        self.sampler_error = None
        self.rusage0 = _children_cpu()

    # -- lifecycle ---------------------------------------------------------
    def attach(self, process, parent=None):
        """Start sampling a QProcess's tree every 5 s (no-op without psutil)."""
        self.process = process
        try:
            import psutil  # noqa: F401
        except ImportError:
            # The macOS environment has no psutil (that is why the Mac logs had
            # samples: 0). The worker leads its own process group, so one `ps`
            # call reads the memory of the whole tree (worker + FFmpeg).
            if os.name == 'nt':
                return self
            self.use_ps = True
        from PySide6.QtCore import QTimer
        self.timer = QTimer(parent)
        self.timer.setInterval(SAMPLE_MS)
        self.timer.timeout.connect(self.sample)
        self.timer.start()
        QTimer.singleShot(1000, self.sample)  # r6: short tasks get at least one memory sample
        return self

    def pid(self):
        try:
            return int(self.process.processId()) if self.process is not None else 0
        except (RuntimeError, AttributeError, TypeError):
            return 0

    def sample_ps(self, pid):
        import subprocess
        try:
            out = subprocess.run(['ps', '-A', '-o', 'pgid=,rss='], capture_output=True, text=True, timeout=2).stdout
            rss = 0
            for line in out.splitlines():  # same syntax on macOS and Linux
                group, _, size = line.strip().partition(' ')
                if group == str(pid) and size.strip().isdigit():
                    rss += int(size.strip()) * 1024
        except Exception as exc:
            self.sampler_error = self.sampler_error or type(exc).__name__
            return
        if rss:
            self.peak_rss = max(self.peak_rss, rss); self.samples += 1
            self.fields['memory_source'] = 'ps'

    def sample(self):
        pid = self.pid()
        if not pid:
            return
        if getattr(self, 'use_ps', False):
            return self.sample_ps(pid)
        try:
            import psutil
            root = psutil.Process(pid)
            tree = [root]
            try:
                tree += root.children(recursive=True)
            except Exception as exc:  # children listing can be refused; keep the worker itself
                self.sampler_error = self.sampler_error or type(exc).__name__
        except Exception as exc:
            self.sampler_error = self.sampler_error or type(exc).__name__
            return
        rss = 0; measured = False
        for proc in tree:
            try:
                times = proc.cpu_times()
                self.cpu[proc.pid] = times.user + times.system
                measured = True
            except Exception as exc:
                self.sampler_error = self.sampler_error or type(exc).__name__
            try:
                rss += proc.memory_info().rss
            except Exception as exc:
                self.sampler_error = self.sampler_error or type(exc).__name__
        if measured or rss:
            self.peak_rss = max(self.peak_rss, rss)
            self.samples += 1

    # -- phases and facts --------------------------------------------------
    def phase(self, name):
        if name == self.current:
            return
        now = time.monotonic()
        if self.current is not None:
            self.phases[self.current] = self.phases.get(self.current, 0.0) + now - self._phase_start
        self.current = name
        self._phase_start = now

    def note(self, **values):
        for key, value in values.items():
            if value is not None:
                self.fields[key] = value

    def observe(self, event):
        """Map existing worker events to phases. Unknown events are ignored."""
        try:
            name = event.get('event')
            if self.kind in ('download', 'analysis'):
                self._download_event(name, event)
            elif self.kind == 'transcription':
                self._transcription_event(name, event)
            elif self.kind == 'cut':
                self._cut_event(name, event)
        except Exception:
            pass  # diagnostics must never disturb the real work

    def _download_event(self, name, event):
        if name in ('catalog', 'playlist'):
            self.phase('analysis')
            data = event.get(name) or {}
            self.note(media_s=data.get('duration'), platform=data.get('extractor'))
        elif name == 'progress':
            self.phase('transfer')
        elif name == 'stage':
            text = str(event.get('message', ''))
            self.phase('merge' if text.startswith('Combinando') else 'verify' if text.startswith('Verificando') else 'postprocess')
        elif name == 'queue_item' and event.get('status') == 'verified':
            self.fields['items'] = self.fields.get('items', 0) + 1
        elif name in ('complete', 'item_complete'):
            verification = event.get('verification') or {}
            metadata = event.get('metadata') or {}
            self.fields['bytes'] = self.fields.get('bytes', 0) + int(verification.get('bytes') or 0)
            try:
                duration = float(verification.get('duration') or 0)
            except (TypeError, ValueError):
                duration = 0
            if duration:
                self.fields['media_s'] = self.fields.get('media_s', 0) + duration if name == 'item_complete' else duration
            self.note(height=verification.get('height'), video_codec=(verification.get('video') or [None])[0],
                      audio_codec=(verification.get('audio') or [None])[0], platform=metadata.get('platform'),
                      content=metadata.get('content_type'), partial=bool(metadata.get('partial')) or None)
        elif name == 'error':
            self.fields['failed_in'] = self.current

    def _transcription_event(self, name, event):
        if name == 'stage':
            text = str(event.get('message', ''))
            if text.startswith('Analisando'):
                self.phase('analysis')
            elif text.startswith(('Extraindo', 'Preparando o áudio')):
                self.phase('audio')
            elif text.startswith(('Carregando', 'CPU:')):
                self.phase('model_load')
            elif text.startswith('Transcrevendo'):
                self.phase('recognition')
            elif text.startswith('Exportando'):
                self.phase('export')
        elif name == 'advanced_progress':
            stage = event.get('stage')
            self.phase({'extraction': 'audio', 'transcription': 'recognition'}.get(stage, stage or 'advanced'))
        elif name == 'audio_progress':
            self.phase('audio')
        elif name == 'transcription_progress':
            self.phase('recognition')
        elif name == 'metadata':
            self.note(media_s=event.get('duration'), platform=event.get('platform'))
        elif name == 'device':
            self.note(device=event.get('device'), compute=event.get('compute_type'))
        elif name == 'complete':
            self.note(media_s=event.get('duration'), segments=event.get('segments'), device=event.get('device'))
        elif name == 'error':
            self.fields['failed_in'] = self.current

    def _cut_event(self, name, event):
        if name == 'cut_started':
            self.phase('encode')
            self.note(height=event.get('height'))
        elif name == 'cut_stage':
            self.phase('verify')
        elif name == 'cut_complete':
            self.note(media_s=event.get('duration'))
        elif name == 'cut_error':
            self.fields['failed_in'] = self.current

    # -- result --------------------------------------------------------------
    def record(self, outcome):
        self.phase(None)
        wall = time.monotonic() - self.started
        cpu = sum(self.cpu.values())
        # r6: CPU of finished (reaped) children from the OS - exact for the worker and the
        # FFmpeg it waited for; sampling only adds memory. Shared if two tasks overlapped.
        children = _children_cpu()
        if children is not None and self.rusage0 is not None and children > self.rusage0:
            cpu = max(cpu, children - self.rusage0)
            self.fields['cpu_source'] = 'rusage'
        if self.sampler_error:
            self.fields['sampler_error'] = self.sampler_error
        media = self.fields.get('media_s')
        try:
            media = float(media) if media else None
        except (TypeError, ValueError):
            media = None
        phases = {k: round(v, 2) for k, v in self.phases.items() if k is not None and v >= 0.005}
        entry = dict(v=SCHEMA, at=datetime.now(timezone.utc).isoformat(timespec='seconds'), kind=self.kind,
                     outcome=outcome, wall_s=round(wall, 2), phases=phases, **self.fields)
        from .version import VERSION
        entry.update(app=VERSION, yt_dlp=_ytdlp_version(), machine=platform.machine(),
                     cpu_s=round(cpu, 2) if cpu else None,
                     peak_rss_mb=round(self.peak_rss / 1048576, 1) if self.samples else None,
                     samples=self.samples)
        if media:
            entry['media_s'] = round(media, 2)
            if self.kind != 'analysis':  # an analysis only reads metadata; a speed would be meaningless
                entry['realtime_x'] = round(media / wall, 3) if wall > 0 else None
            if cpu and self.kind != 'analysis':
                entry['cpu_s_per_media_min'] = round(cpu / (media / 60), 2)
        transfer = phases.get('transfer')
        if transfer and self.fields.get('bytes'):
            entry['mb_s'] = round(self.fields['bytes'] / 1048576 / transfer, 2)
        return entry

    def finish(self, store, outcome):
        if self.done:
            return None
        self.done = True
        if self.timer is not None:
            self.timer.stop()
        if not enabled(store):
            return None
        try:
            self.sample()
        except Exception:
            pass
        entry = self.record(outcome)
        try:
            write(entry)
            if outcome == 'completed':
                count(entry['kind'])
        except OSError:
            return None
        return entry


def _children_cpu():
    try:
        import resource
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        return usage.ru_utime + usage.ru_stime
    except Exception:
        return None


def write(entry, folder=None):
    folder = Path(folder) if folder else directory()
    path = folder / 'desempenho.jsonl'
    try:
        if path.stat().st_size > MAX_BYTES:
            os.replace(path, folder / 'desempenho.1.jsonl')  # keeps one previous file; the older one is dropped
    except FileNotFoundError:
        pass
    line = json.dumps({k: v for k, v in entry.items() if v is not None}, ensure_ascii=False, separators=(',', ':'))
    with path.open('a', encoding='utf-8') as stream:
        stream.write(line + '\n')


def count(kind, folder=None):
    """Advance the per-kind counter; rewrite resumo.md when a threshold is reached."""
    group = 'transcription' if kind == 'transcription' else 'download' if kind == 'download' else None
    if group is None:
        return False
    folder = Path(folder) if folder else directory()
    state_path = folder / 'estado.json'
    try:
        state = json.loads(state_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        state = {}
    state[group] = state.get(group, 0) + 1
    due = state[group] >= SUMMARY_EVERY[group]
    if due:
        summarize(folder)
        state = {key: 0 for key in SUMMARY_EVERY}
        state['last_summary'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    temporary = state_path.with_suffix('.tmp')
    temporary.write_text(json.dumps(state), encoding='utf-8')
    os.replace(temporary, state_path)
    return due


def load(folder=None):
    folder = Path(folder) if folder else directory()
    rows = []
    for name in ('desempenho.1.jsonl', 'desempenho.jsonl'):
        path = folder / name
        if not path.is_file():
            continue
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def _median(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return statistics.median(values) if values else None


def _p90(values):
    values = sorted(v for v in values if isinstance(v, (int, float)))
    if not values:
        return None
    return values[min(len(values) - 1, int(round(0.9 * (len(values) - 1))))]


def _fmt(value, unit=''):
    if value is None:
        return '—'
    return (f'{value:.2f}' if isinstance(value, float) else str(value)) + unit


def summarize(folder=None):
    """Rewrite resumo.md from the log: medians and worst cases per kind, mode and version."""
    folder = Path(folder) if folder else directory()
    rows = [r for r in load(folder) if r.get('outcome') == 'completed']
    groups = {}
    for row in rows:
        if row.get('kind') == 'transcription':
            mode = row.get('mode') or 'simples'
            key = ('Transcrição', f"{mode} · {row.get('device') or '?'}", row.get('app', '?'))
        elif row.get('kind') == 'download':
            key = ('Download', f"{row.get('content') or '?'} · {row.get('height') or 'áudio'}p" if row.get('height') else f"{row.get('content') or 'áudio'}", row.get('app', '?'))
        elif row.get('kind') == 'cut':
            key = ('Corte local', f"{row.get('height') or 'áudio'}", row.get('app', '?'))
        else:
            continue
        groups.setdefault(key, []).append(row)
    lines = ['# Resumo de desempenho', '',
             f"Gerado em {datetime.now(timezone.utc).isoformat(timespec='seconds')} a partir de {len(rows)} tarefas concluídas. "
             'Medianas; “pior 10%” é o percentil 90. Velocidade de transcrição = minutos de mídia por minuto de relógio.', '',
             '| Tipo | Variante | Versão | Tarefas | Tempo total (mediana / pior 10%) | Velocidade | CPU por minuto de mídia | Memória pico |',
             '|---|---|---|---|---|---|---|---|']
    for (kind, variant, version), items in sorted(groups.items()):
        wall = [r.get('wall_s') for r in items]
        if kind == 'Download':
            speed = _fmt(_median([r.get('mb_s') for r in items]), ' MB/s')
        else:
            speed = _fmt(_median([r.get('realtime_x') for r in items]), '×')
        lines.append(f"| {kind} | {variant} | {version} | {len(items)} | {_fmt(_median(wall), ' s')} / {_fmt(_p90(wall), ' s')} | "
                     f"{speed} | {_fmt(_median([r.get('cpu_s_per_media_min') for r in items]), ' s')} | "
                     f"{_fmt(_median([r.get('peak_rss_mb') for r in items]), ' MB')} |")
    phase_lines = []
    for (kind, variant, version), items in sorted(groups.items()):
        names = sorted({name for r in items for name in (r.get('phases') or {})})
        if names:
            parts = [f"{name} {_fmt(_median([(r.get('phases') or {}).get(name) for r in items]), ' s')}" for name in names]
            phase_lines.append(f"- {kind} · {variant} · {version}: " + ', '.join(parts))
    if phase_lines:
        lines += ['', '## Tempo por fase (mediana)', ''] + phase_lines
    failures = [r for r in load(folder) if r.get('outcome') == 'failed']
    if failures:
        where = {}
        for r in failures:
            label = f"{r.get('kind')} · {r.get('failed_in') or '?'}"
            where[label] = where.get(label, 0) + 1
        lines += ['', '## Falhas por etapa', ''] + [f'- {k}: {v}' for k, v in sorted(where.items())]
    path = folder / 'resumo.md'
    temporary = path.with_suffix('.tmp')
    temporary.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    os.replace(temporary, path)
    return path
