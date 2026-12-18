"""Horizonte's personality: the lines it says when something finishes well (c043).

Each bank is a JSON file in personality/messages/ ("<bank>_messages.json"): a list of messages, each with a permanent
id (never its position, so the bank can be edited and grown without losing the history) and its text.

Rules (prompt "Sistema de personalidade", 02/12):
  - one line per success, chosen at random, with no repeat until every line of the bank has been used;
  - then a new shuffled round whose first line is never the last line of the round before;
  - what has been used is kept on disk (the app's data folder, outside the build), so closing, updating or
    reinstalling the app does not start over; writing happens in the background, never on the interface's time;
  - several successes at the same time each get a different line (one lock around the choice);
  - a missing or broken bank gives the bank's fallback line ("Figurinha criada."); a broken state file is kept aside
    (renamed, never deleted) and a new round starts.
Offline, no AI, no services. Today only the "sticker_success" bank exists; the same class serves the future banks
(video, audio, playlist, transcription, clip, conversion, queue, errors, cancellations, start-up, updates).
"""
import json
import random
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MESSAGES = HERE / 'messages'
FALLBACK = 'Pronto.'
_LOCK = threading.RLock()          # one choice at a time, across every bank
_WRITE = threading.Lock()          # one write of the state file at a time
_SEQ = [0, 0]                      # [last snapshot made, last snapshot written]: an older snapshot never overwrites a newer one
_MANAGERS = {}
_PENDING = []


def flush():
    """Waits for the background writes (tests, and the app when it quits)."""
    while _PENDING: _PENDING.pop().join(timeout=5)


def state_path():
    from ..paths import data_dir
    return data_dir() / 'personality' / 'state.json'


def load_bank(name, folder=None):
    """[(id, text)] and the fallback line. Invalid entries (no id, no text, repeated id or text) are left out."""
    path = Path(folder or MESSAGES) / f'{name}_messages.json'
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return [], FALLBACK
    fallback = str(doc.get('fallback') or FALLBACK).strip() or FALLBACK
    seen_ids, seen_texts, out = set(), set(), []
    for item in doc.get('messages') or []:
        if not isinstance(item, dict): continue
        key = str(item.get('id') or '').strip(); text = str(item.get('text') or '').strip()
        if not key or not text or key in seen_ids or text in seen_texts: continue
        seen_ids.add(key); seen_texts.add(text); out.append((key, text))
    return out, fallback


class MessageManager:
    def __init__(self, bank, folder=None, state_file=None, rng=None):
        self.bank = bank; self.folder = folder; self._state_file = state_file
        self.rng = rng or random.SystemRandom()
        self.messages, self.fallback = load_bank(bank, folder)
        self.by_id = dict(self.messages)
        self.state = None

    # -- state on disk
    def path(self):
        return Path(self._state_file) if self._state_file else state_path()

    def read_state(self):
        path = self.path()
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(data, dict) or not isinstance(data.get('banks', {}), dict): raise ValueError('state')
            return data
        except FileNotFoundError:
            return {'schema': 1, 'banks': {}}
        except (OSError, ValueError):
            try: path.replace(path.with_name(f'{path.name}.broken-{time.strftime("%Y%m%d-%H%M%S")}'))   # kept aside, not deleted
            except OSError: pass
            return {'schema': 1, 'banks': {}}

    def save(self, snapshot, wait=False):
        """Atomic write (temporary file, then replace) in the background."""
        path = self.path(); text = json.dumps(snapshot, ensure_ascii=False, indent=1)
        _SEQ[0] += 1; seq = _SEQ[0]
        def write():
            with _WRITE:
                if seq < _SEQ[1]: return
                _SEQ[1] = seq
                try:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    temp = path.with_name(path.name + '.tmp'); temp.write_text(text, encoding='utf-8'); temp.replace(path)
                except OSError:
                    pass
        if wait: write(); return
        thread = threading.Thread(target=write, name='personality-state', daemon=True); _PENDING[:] = [t for t in _PENDING if t.is_alive()]; _PENDING.append(thread); thread.start()

    # -- the choice
    def next(self, wait=False):
        """The next line of the bank (never repeated within a round); the fallback when the bank is empty."""
        with _LOCK:
            if not self.messages: return self.fallback
            if self.state is None: self.state = self.read_state()
            banks = self.state.setdefault('banks', {})
            mine = banks.get(self.bank) if isinstance(banks.get(self.bank), dict) else {}
            # what this round has used, by id: lines added to the bank join the round, removed ones are forgotten
            used = [key for key in dict.fromkeys(mine.get('used', [])) if key in self.by_id]
            last = mine.get('last'); round_no = int(mine.get('round') or 0)
            left = [key for key, _ in self.messages if key not in set(used)]
            if not left:
                used, left, round_no = [], [key for key, _ in self.messages], round_no + 1
                if len(left) > 1 and last in left: left.remove(last)   # the first of a round is never the last of the one before
            elif round_no == 0: round_no = 1
            choice = left[self.rng.randrange(len(left))]; used.append(choice)
            banks[self.bank] = {'used': used, 'last': choice, 'round': round_no, 'used_at': time.strftime('%Y-%m-%dT%H:%M:%S')}
            self.state['schema'] = 1
            self.save(json.loads(json.dumps(self.state)), wait=wait)
            return self.by_id[choice]


def say(bank):
    """The next line of a bank, for the interface (the manager of each bank is made once)."""
    with _LOCK:
        manager = _MANAGERS.get(bank)
        if manager is None: manager = _MANAGERS[bank] = MessageManager(bank)
    try:
        return manager.next()
    except Exception:
        return manager.fallback
