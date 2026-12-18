"""Sequential, durable playlist queue independent of Qt and yt-dlp internals."""
import contextlib
import ctypes
import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from .paths import data_dir
from .playlists import safe_folder_name, select_playlist_format


class QueueCancelled(Exception):
    pass


class UnverifiedOutputError(Exception):
    """An interrupted/unverified final was preserved aside; one retry is safe."""


def fingerprint(path):
    path = Path(path)
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''): digest.update(block)
    stat = path.stat()
    return {'bytes': stat.st_size, 'sha256': digest.hexdigest(), 'mtime_ns': stat.st_mtime_ns}


def unchanged(path, expected):
    """r6: an untouched file (same size and modification time) is accepted without
    re-reading it; only a file whose size/time changed is hashed again."""
    path = Path(path)
    stat = path.stat()
    if expected.get('mtime_ns') == stat.st_mtime_ns and expected.get('bytes') == stat.st_size:
        return True
    current = fingerprint(path)
    return current['bytes'] == expected.get('bytes') and current['sha256'] == expected.get('sha256')


def process_alive(pid):
    if os.name == 'nt':
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x1000, False, int(pid))
        if not handle: return ctypes.get_last_error() == 5
        code = ctypes.c_ulong()
        try:
            return bool(kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))) and code.value == 259
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


class QueueFile:
    def __init__(self, path, state):
        self.path = Path(path).resolve()
        self.state = state

    @classmethod
    def create(cls, playlist, selected, policy, destination):
        wanted = set(selected)
        items = [dict(item, status='pending', result=None, error='') for item in playlist['items']
                 if item['index'] in wanted and item['available']]
        if not items: raise ValueError('Selecione pelo menos um vídeo disponível.')
        base = Path(destination).resolve(); base.mkdir(parents=True, exist_ok=True)
        name = safe_folder_name(playlist['title'])
        suffix = 1
        while True:
            directory = base / (name if suffix == 1 else f'{name} ({suffix})')
            try:
                directory.mkdir()
                break
            except FileExistsError:
                suffix += 1
        queues = data_dir() / 'playlist-queues'; queues.mkdir(exist_ok=True)
        state = {'schema': 1, 'id': uuid.uuid4().hex, 'playlist': playlist, 'policy': policy,
                 'directory': str(directory), 'items': items, 'status': 'pending', 'created': time.time()}
        queue = cls(queues / (state['id'] + '.json'), state)
        queue.save()
        return queue

    @classmethod
    def load(cls, path):
        state = json.loads(Path(path).read_text(encoding='utf-8'))
        if state.get('schema') != 1 or not state.get('items'):
            raise ValueError('Arquivo de retomada de playlist inválido.')
        return cls(path, state)

    @property
    def cancel_path(self): return self.path.with_suffix('.cancel')

    def save(self):
        temporary = self.path.with_suffix('.' + uuid.uuid4().hex + '.tmp')
        with temporary.open('x', encoding='utf-8') as stream:
            json.dump(self.state, stream, ensure_ascii=True, indent=2)
            stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, self.path)

    @contextlib.contextmanager
    def lease(self):
        lock = self.path.with_suffix('.lock')
        try:
            with lock.open('x') as stream: stream.write(str(os.getpid()))
        except FileExistsError:
            try: alive = process_alive(int(lock.read_text()))
            except (ValueError, OSError): alive = True
            if alive: raise RuntimeError('Esta fila já está em execução em outra janela.')
            lock.unlink()
            with lock.open('x') as stream: stream.write(str(os.getpid()))
        try: yield
        finally: lock.unlink(missing_ok=True)

    _pending_cache = None

    @staticmethod
    def resumable(state):
        """r5: a queue that ran to its end ('complete' or 'complete_with_errors') is
        resolved; items that failed for good (private/removed videos) no longer keep
        "Retomar playlist" on screen forever. Interrupted or cancelled queues resume."""
        if state.get('status') in ('complete', 'complete_with_errors'): return False
        return any(item['status'] != 'verified' for item in state['items'])

    @classmethod
    def latest_pending(cls):
        directory = data_dir() / 'playlist-queues'
        try:
            entries = sorted(((p.stat().st_mtime_ns, p) for p in directory.glob('*.json')), reverse=True)
        except OSError:
            entries = []
        # r5: the UI asks several times per operation; re-read manifests only when
        # a manifest was added, removed or rewritten.
        key = (str(directory), tuple((m, p.name) for m, p in entries))
        if cls._pending_cache and cls._pending_cache[0] == key:
            path = cls._pending_cache[1]
            return cls.load(path) if path else None
        found = None
        for _, path in entries:
            try:
                queue = cls.load(path)
                if cls.resumable(queue.state): found = queue; break
            except (OSError, ValueError, KeyError): continue
        cls._pending_cache = (key, found.path if found else None)
        return found


def run_queue(queue, metadata, download, emit, cancelled=None):
    """Callbacks use the existing downloader. Only one item is hydrated at a time."""
    state = queue.state
    cancelled = cancelled or queue.cancel_path.exists
    with queue.lease():
        queue.cancel_path.unlink(missing_ok=True)
        state['status'] = 'running'; queue.save()
        emit('queue_created', manifest=str(queue.path), directory=state['directory'], playlist=state['playlist'])
        items = state['items']; total = len(items); done = 0
        last_path = None
        try:
            for position, item in enumerate(items, 1):
                if cancelled(): raise QueueCancelled()
                context = {'index': item['index'], 'position': position, 'total': total, 'title': item['title']}
                result = item.get('result')
                if result and item.get('fingerprint'):
                    path = Path(result['path'])
                    if path.is_file() and unchanged(path, item['fingerprint']):
                        item.update(status='verified', error=''); queue.save()
                        done += 1; last_path = str(path)
                        emit('queue_item', **context, status='verified', skipped=True, path=str(path))
                        emit('queue_progress', done=done, total=total, percent=100 * done / total)
                        continue
                    if path.exists():
                        item['status'] = 'failed'; item['error'] = 'O arquivo concluído foi modificado. Mova-o ou renomeie-o antes de tentar novamente.'
                        queue.save(); done += 1
                        emit('queue_item', **context, status='failed', error=item['error'])
                        emit('queue_progress', done=done, total=total, percent=100 * done / total)
                        continue
                item['status'] = 'running'; item['error'] = ''; queue.save()
                emit('queue_item', **context, status='running')
                try:
                    catalog = (metadata(item['url'], item['entry_index'], item['id'])
                               if item.get('entry_index') else metadata(item['url']))
                    if cancelled(): raise QueueCancelled()
                    selected, plan = select_playlist_format(catalog, **state['policy'])
                    width = max(4, len(str(state['playlist']['count'])))
                    job = {'action': 'download', 'url': item['url'], 'kind': state['policy']['kind'],
                           'container': state['policy']['container'], 'plan': plan, 'destination': state['directory'],
                           'selected_has_video': selected['has_video'], 'filename_prefix': f"{item['index']:0{width}d} - ",
                           '_playlist_item': context, '_queue_done': done, '_cancel_path': str(queue.cancel_path)}
                    if item.get('entry_index'):
                        job.update(entry_index=item['entry_index'], entry_id=item['id'])
                    for attempt in range(2):
                        try:
                            result = download(job)
                            break
                        except UnverifiedOutputError:
                            if attempt: raise
                    item.update(status='verified', result=result, fingerprint=fingerprint(result['path']),
                                actual_height=selected.get('height'))
                    last_path = result['path']
                    queue.save()
                    emit('queue_item', **context, status='verified', path=last_path, actual_height=selected.get('height'))
                except QueueCancelled:
                    raise
                except Exception as exc:
                    item.update(status='failed', error=str(exc))
                    queue.save(); emit('queue_item', **context, status='failed', error=str(exc))
                done += 1
                emit('queue_progress', done=done, total=total, percent=100 * done / total)
                if position < total:
                    # Keep sequential requests paced, and cancellation responsive between items.
                    for _ in range(5):
                        if cancelled(): raise QueueCancelled()
                        time.sleep(.1)
        except QueueCancelled:
            state['status'] = 'cancelled'; queue.save()
            emit('queue_cancelled', manifest=str(queue.path), directory=state['directory'])
            return state
        verified = sum(item['status'] == 'verified' for item in items)
        state['status'] = 'complete' if verified == total else 'complete_with_errors'
        queue.save()
        emit('queue_complete', verified=verified, failed=total - verified, total=total,
             unavailable=sum(not item['available'] for item in state['playlist']['items']),
             directory=state['directory'], manifest=str(queue.path), last_path=last_path)
        return state
