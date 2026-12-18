"""v1.0.6.1: animations in the rhythm of the screen.

Qt's own animations run on a 16 ms timer that does not follow the display (60 or 120 Hz on ProMotion Macs)
and, after a busy moment (a worker starting, a picture being rendered), jump ahead to "where they should be".
On the recordings that looked like a stiff, stuttering movement. This clock advances every animation of a
window once per frame of that window (QWindow.requestUpdate - CVDisplayLink on macOS) and never by more
than one frame's worth of time, so a pause only delays the movement, it never skips part of it.

It also writes how regular the frames were (diagnostics/animacoes.jsonl, no personal data) so a stutter on
a real machine can be measured instead of guessed from a screen recording.
"""
import json
import time

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtGui import QGuiApplication

MAX_STEP = 1000.0 / 50   # ms: the most the movement advances in one frame (a stall is a pause, not a jump)
_clocks = {}


def clock_for(widget):
    if QGuiApplication.platformName() in ('offscreen', 'minimal'): return None
    from PySide6.QtWidgets import QWidget
    top = QWidget.window(widget)   # (pages keep the main window in a `window` attribute: never call widget.window())
    handle = top.windowHandle() if top is not None else None
    if handle is None: return None
    key = id(handle)
    clock = _clocks.get(key)
    if clock is None or clock.handle is not handle:
        clock = FrameClock(handle); _clocks[key] = clock
    return clock


class FrameClock(QObject):
    def __init__(self, handle):
        super().__init__(handle); self.handle = handle; self.jobs = []; self.last = None
        self.intervals = []; self.started = None
        handle.installEventFilter(self)
        self.backup = QTimer(self); self.backup.setInterval(16); self.backup.timeout.connect(self.fallback)   # a hidden or covered window gets no frames

    def add(self, job):
        if job not in self.jobs: self.jobs.append(job)
        if self.started is None: self.started = time.monotonic(); self.intervals = []; self.last = None
        self.handle.requestUpdate()
        if not self.backup.isActive(): self.backup.start()

    def remove(self, job):
        if job in self.jobs: self.jobs.remove(job)

    def eventFilter(self, obj, event):
        if obj is self.handle and event.type() == QEvent.Type.UpdateRequest and self.jobs: self.frame()
        return False

    def fallback(self):
        if not self.jobs: self.backup.stop(); return
        if self.last is None or (time.monotonic() - self.last) * 1000 > 50: self.frame()

    def frame(self):
        now = time.monotonic()
        real = 0.0 if self.last is None else (now - self.last) * 1000
        if self.last is not None: self.intervals.append(real)
        self.last = now; step = min(real, MAX_STEP)
        for job in list(self.jobs):
            try: job.tick(step)
            except Exception: job.running = False
            if not job.running: self.remove(job)
        # apply the new sizes now, so this frame already paints them (not one frame later)
        from PySide6.QtWidgets import QApplication
        QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        if self.jobs: self.handle.requestUpdate()
        else: self.finish()

    def finish(self):
        self.backup.stop()
        intervals, self.intervals = self.intervals, []; started, self.started = self.started, None; self.last = None
        if len(intervals) < 4: return
        try:
            from .perf_log import directory
            ordered = sorted(intervals)
            line = {'t': round(time.time()), 'frames': len(intervals), 'ms_total': round((time.monotonic() - started) * 1000),
                    'ms_median': round(ordered[len(ordered) // 2], 1), 'ms_p95': round(ordered[int(len(ordered) * .95) - 1], 1),
                    'ms_max': round(ordered[-1], 1), 'over_25ms': sum(1 for x in intervals if x > 25),
                    'screen_hz': round(self.handle.screen().refreshRate()) if self.handle.screen() else None}
            path = directory() / 'animacoes.jsonl'
            if path.exists() and path.stat().st_size > 1024 * 1024: path.replace(path.with_suffix('.1.jsonl'))
            with path.open('a', encoding='utf-8') as handle: handle.write(json.dumps(line) + '\n')
        except Exception:
            pass
