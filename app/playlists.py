"""Lightweight playlist discovery and per-item quality policy."""
import re
from urllib.parse import parse_qs, urlparse
from .catalog import validate_url, automatic_selection


def mixed_video_playlist(url):
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    return bool(query.get('list') and (query.get('v') or (parsed.hostname or '').lower() in ('youtu.be', 'www.youtu.be') and parsed.path.strip('/')))


def safe_folder_name(title):
    value = re.sub(r'[<>:"/\\|?*%\x00-\x1f]', '_', str(title or 'Playlist'))
    value = re.sub(r'\s+', ' ', value).strip(' .')[:80].rstrip(' .') or 'Playlist'
    if re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])', value.split('.')[0], re.I):
        value = '_' + value
    return value


def playlist_summary(info, url, on_discovery=None, limit=None):
    items = []
    entries=info.get('entries') or []
    if limit is not None:
        from itertools import islice
        if type(limit) is not int or limit not in (10,20,50,100):raise ValueError('Invalid Mix limit')
        entries=islice(entries,limit)
    seen=set()
    for position, raw in enumerate(entries, 1):
        entry = raw or {}
        candidate = entry.get('webpage_url') or entry.get('url')
        multi_video = (info.get('_type') == 'multi_video' or
                       str(info.get('extractor_key') or info.get('extractor') or '').lower() == 'twitter'
                       and re.search(r'/(?:status|statuses)/\d+', urlparse(url).path) is not None)
        if multi_video and raw:
            candidate = url
        if candidate and not str(candidate).startswith(('http://', 'https://')):
            candidate = None
        if not candidate and entry.get('id') and str(entry.get('ie_key') or entry.get('extractor_key') or '').lower() == 'youtube':
            candidate = 'https://www.youtube.com/watch?v=' + str(entry['id'])
        if limit is not None and candidate:
            identity=str(entry.get('id') or candidate)
            if identity in seen:break
            seen.add(identity)
        availability = entry.get('availability')
        available = bool(candidate) and availability not in ('private', 'premium_only', 'subscriber_only', 'needs_auth')
        title = entry.get('title') or f'Vídeo {position}'
        if title.lower() in ('[private video]', '[deleted video]'):
            available = False
        items.append({'index': position, 'id': str(entry.get('id') or position), 'title': title,
                      'url': candidate, 'available': available,
                      'entry_index': position if multi_video else None,
                      'reason': '' if available else 'Privado, removido ou indisponível',
                      'duration': entry.get('duration')})
        if on_discovery and position % 100 == 0: on_discovery(position)
    if not items:
        raise ValueError('A playlist está vazia ou nenhum item pôde ser listado.')
    return {'id': str(info.get('id') or ''), 'title': info.get('title') or 'Playlist',
            'url': validate_url(url), 'items': items, 'count': len(items),
            'reported_count': info.get('playlist_count') or info.get('n_entries'),
            'thumbnail': info.get('thumbnail') or next((t['url'] for t in reversed(info.get('thumbnails') or []) if t.get('url')), None),
            'author': info.get('uploader') or info.get('channel') or info.get('creator'),
            'extractor': info.get('extractor_key') or info.get('extractor')}


def select_playlist_format(catalog, kind, container, height=None, audio_language=None):
    if kind == 'video' and height is not None:
        # This is a maximum per item, never an upscale or permission to exceed it.
        catalog = dict(catalog, formats=[f for f in catalog['formats']
                       if not f['has_video'] or f.get('height') and f['height'] <= height])
    return automatic_selection(catalog, kind, container)
