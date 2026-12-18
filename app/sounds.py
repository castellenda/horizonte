"""v1.0.4: short confirmation sounds.

Three events, each with its own sound: a download finished, a transcription finished, something
failed. The hidden pink mode (hold the Horizonte logo for 3 s) has its own, softer set, chosen
automatically; nothing in Settings mentions it. Sounds are synthesised once into small WAV files
in the data folder (no binary assets in the repo) and played with `afplay` on macOS (QSoundEffect elsewhere). Every event can be switched off in Settings; with "only at the end of the
queue" a batch plays one sound when the last item finishes instead of one per item.
"""
import math
import struct
import sys
import wave

RATE = 44100

# (frequency Hz, start s, length s, waveform, glide-to Hz, volume)
NORMAL = {
    'download': [(880, 0, .35), (1318.5, .11, .6)],
    'transcription': [(659.3, 0, .5, 'triangle'), (784, .09, .5, 'triangle'), (987.8, .18, .5, 'triangle'), (1318.5, .27, .9, 'triangle')],
    'error': [(392, 0, .3), (311.1, .14, .5)],
}
PINK = {
    'pink_on': [(1046.5, 0, .25), (1318.5, .06, .25), (1568, .12, .25), (2093, .18, .5), (2637, .26, .6, 'sine', 0, .1), (3136, .34, .7, 'sine', 0, .07)],
    'download': [(520, 0, .16, 'sine', 900), (700, .12, .18, 'sine', 1250), (2093, .28, .45, 'sine', 0, .1), (2637, .34, .5, 'sine', 0, .07)],
    'transcription': [(1318.5, 0, .5, 'triangle'), (1661.2, .1, .5, 'triangle'), (1975.5, .2, .5, 'triangle'), (2637, .3, .9, 'triangle'), (3322.4, .42, .9, 'sine', 0, .06)],
    'error': [(880, 0, .55, 'sine', 560, .16), (660, .18, .6, 'sine', 420, .12)],
}
SETTINGS = {'download': 'sound_download', 'transcription': 'sound_transcription', 'error': 'sound_error'}
_effects = {}


def _note(n):
    freq, start, length = n[0], n[1], n[2]
    kind = n[3] if len(n) > 3 else 'sine'
    glide = n[4] if len(n) > 4 else 0
    volume = n[5] if len(n) > 5 else .18
    return freq, start, length, kind, glide, volume


def synthesize(notes):
    """16-bit mono samples for a list of notes (exponential attack/decay, optional pitch glide)."""
    end = max(_note(n)[1] + _note(n)[2] for n in notes) + .05
    out = [0.0] * int(end * RATE)
    for n in notes:
        freq, start, length, kind, glide, volume = _note(n)
        phase = 0.0; first = int(start * RATE); count = int(length * RATE)
        for i in range(count):
            t = i / RATE
            f = freq * (glide / freq) ** min(1.0, t / (length * .6)) if glide else freq
            phase += 2 * math.pi * f / RATE
            if kind == 'triangle':
                s = 2 / math.pi * math.asin(math.sin(phase))
            else:
                s = math.sin(phase)
            attack = min(1.0, t / .01)
            envelope = attack * volume * (0.0001 / volume) ** (t / length) if volume else 0
            if first + i < len(out): out[first + i] += s * envelope
    return [max(-32767, min(32767, int(v * 32767))) for v in out]


def path_for(name, pink=False):
    from .paths import data_dir
    folder = data_dir() / 'sounds'; folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{'pink_' if pink else ''}{name}.wav"
    if not target.exists():
        notes = (PINK if pink else NORMAL)[name]
        samples = synthesize(notes)
        tmp = target.with_suffix('.tmp')
        with wave.open(str(tmp), 'wb') as handle:
            handle.setnchannels(1); handle.setsampwidth(2); handle.setframerate(RATE)
            handle.writeframes(struct.pack('<%dh' % len(samples), *samples))
        tmp.replace(target)
    return target


def _pink():
    try:
        from . import theme
        return theme.mode() == 'pink'
    except Exception:
        return False


def play(name, store=None, force=False, pink=None):
    """Play `name` ('download', 'transcription', 'error', 'pink_on'). Respects the switch in
    Settings unless `force` (the "Ouvir" buttons). Never raises."""
    try:
        if not force and store is not None and name in SETTINGS and store.get(SETTINGS[name], '1') != '1':
            return False
        pink = _pink() if pink is None else pink
        if name == 'pink_on': pink = True
        path = path_for(name, pink)
        if sys.platform == 'darwin':
            # macOS: the system player, in its own process - nothing of Qt Multimedia stays alive in
            # the app (a QSoundEffect left behind could keep a test process from exiting)
            import subprocess
            subprocess.Popen(['/usr/bin/afplay', str(path)], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return True
        from PySide6.QtCore import QCoreApplication, QUrl
        if QCoreApplication.instance() is None: return False
        from PySide6.QtMultimedia import QSoundEffect
        effect = _effects.get(str(path))
        if effect is None:
            effect = QSoundEffect(); effect.setSource(QUrl.fromLocalFile(str(path))); effect.setVolume(.8)
            _effects[str(path)] = effect
        effect.play()
        return True
    except Exception:
        pass
    return False


def warm():
    """Write the WAV files ahead of time (and, outside macOS, load the effects: QSoundEffect loads
    asynchronously, so the first play() of an unloaded effect can be silent). Safe to call again."""
    try:
        for pink in (False, True):
            for name in ('download', 'transcription', 'error') + (('pink_on',) if pink else ()):
                path = str(path_for(name, pink))
                if sys.platform == 'darwin' or path in _effects: continue
                from PySide6.QtCore import QCoreApplication, QUrl
                if QCoreApplication.instance() is None: return
                from PySide6.QtMultimedia import QSoundEffect
                effect = QSoundEffect(); effect.setSource(QUrl.fromLocalFile(path)); effect.setVolume(.8)
                _effects[path] = effect
    except Exception:
        pass
