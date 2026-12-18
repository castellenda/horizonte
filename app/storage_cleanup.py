"""Cleanup of the app's own temporary data (r6).

Only these folders inside the data directory are ever touched:
  download-temporary/      parts of downloads that failed or were cancelled (kept for resuming)
  playlist-queues/         manifests of playlists that already finished
  jobs/                    job files left behind by an interrupted worker
  review-player/           audio previews of the transcription player
  thumbnails/              only when the cache grows beyond its limit

Never touched: downloaded files, history, settings, the queue, transcription projects
and the audio they need for review, interrupted transcriptions (resumable), partial
downloads still pending in the queue, or anything outside the data directory.

auto=True (at startup): only items older than AUTO_DAYS. auto=False ("Limpar agora"):
everything eligible, except what an active operation may be using.
"""
import json
import os
import shutil
import time
from pathlib import Path

AUTO_DAYS = 14
JOB_HOURS = 24
THUMBNAIL_LIMIT = 300 * 1024 * 1024
THUMBNAIL_TARGET = 200 * 1024 * 1024


def size_of(path):
    path = Path(path)
    if path.is_symlink():
        return 0
    if path.is_file():
        return path.stat().st_size
    total = 0
    for base, dirs, files in os.walk(path, followlinks=False):
        for name in files:
            try:
                file = Path(base) / name
                if not file.is_symlink():
                    total += file.stat().st_size
            except OSError:
                pass
    return total


def _age_days(path, now):
    try:
        return (now - Path(path).stat().st_mtime) / 86400
    except OSError:
        return 0


def _inside(path, root):
    try:
        return not Path(path).is_symlink() and Path(path).resolve().is_relative_to(root)
    except OSError:
        return False


def candidates(data, auto=True, busy=False, keep_partial=(), now=None):
    """Return [(path, bytes, kind)] that may be removed. Pure: never deletes."""
    data = Path(data).resolve()
    now = time.time() if now is None else now
    old = (lambda p: _age_days(p, now) >= AUTO_DAYS) if auto else (lambda p: True)
    found = []

    temporary = data / 'download-temporary'
    if temporary.is_dir() and not busy:
        for entry in temporary.iterdir():
            if entry.name == 'partial':
                for task in entry.iterdir() if entry.is_dir() else ():
                    lock = data / 'partial-downloads' / (task.name + '.lock')  # held while a clip downloads
                    if task.is_dir() and task.name not in keep_partial and not lock.exists() and old(task):
                        found.append((task, size_of(task), 'download-temporary'))
            elif entry.is_dir() and old(entry):
                found.append((entry, size_of(entry), 'download-temporary'))

    queues = data / 'playlist-queues'
    if queues.is_dir():
        for manifest in queues.glob('*.json'):
            try:
                state = json.loads(manifest.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if state.get('status') in ('complete', 'complete_with_errors') and old(manifest):
                found.append((manifest, size_of(manifest), 'playlist-queues'))
                for extra in (manifest.with_suffix('.cancel'),):
                    if extra.exists():
                        found.append((extra, size_of(extra), 'playlist-queues'))

    jobs = data / 'jobs'
    if jobs.is_dir() and not busy:
        for job in jobs.glob('*.json'):
            if _age_days(job, now) * 24 >= (JOB_HOURS if auto else 1):
                found.append((job, size_of(job), 'jobs'))

    previews = data / 'review-player'
    if previews.is_dir():
        for clip in previews.iterdir():
            if clip.is_file() and (_age_days(clip, now) >= 1 if auto else True):
                found.append((clip, size_of(clip), 'review-player'))

    thumbnails = data / 'thumbnails'
    if thumbnails.is_dir():
        files = [p for p in thumbnails.glob('*.png') if p.is_file()]
        total = sum(p.stat().st_size for p in files)
        if total > THUMBNAIL_LIMIT:
            for picture in sorted(files, key=lambda p: p.stat().st_mtime):
                if total <= THUMBNAIL_TARGET:
                    break
                size = picture.stat().st_size
                found.append((picture, size, 'thumbnails'))
                total -= size
    return [(p, s, k) for p, s, k in found if _inside(p, data)]


def remove(items, data):
    """Delete the given candidates; returns (bytes_freed, errors)."""
    data = Path(data).resolve()
    freed, errors = 0, []
    for path, size, _kind in items:
        path = Path(path)
        if not _inside(path, data) or path == data:
            errors.append(str(path))
            continue
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
            freed += size
        except OSError:
            errors.append(str(path))
    return freed, errors


def summary(data):
    """Sizes shown in Settings: what 'Limpar agora' can free, and what stays on purpose."""
    data = Path(data)
    removable = sum(size for _, size, _ in candidates(data, auto=False))
    kept = size_of(data / 'transcription') if (data / 'transcription').exists() else 0
    return dict(removable=removable, transcriptions=kept)


def human(value):
    for unit in ('B', 'KB', 'MB', 'GB'):
        if value < 1024 or unit == 'GB':
            return f'{value:.0f} {unit}' if unit in ('B', 'KB') else f'{value:.1f} {unit}'.replace('.', ',')
        value /= 1024
