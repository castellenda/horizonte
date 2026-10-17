"""Presentation metadata and formatting; no media extraction or download logic."""
from urllib.parse import urlsplit


def platform_name(url, extractor=''):
    host = (urlsplit(url or '').hostname or '').lower().removeprefix('www.')
    for domains, name in (
        (('youtube.com', 'youtu.be'), 'YouTube'), (('vimeo.com',), 'Vimeo'),
        (('x.com', 'twitter.com'), 'X'), (('tiktok.com',), 'TikTok'),
        (('instagram.com',), 'Instagram'), (('xvideos.com',), 'XVideos'),
        (('pornhub.com',), 'Pornhub')):
        if any(host == domain or host.endswith('.' + domain) for domain in domains):
            return name
    return str(extractor or host or 'Origem não informada').split(':', 1)[0]


def human_bytes(value):
    value = float(value or 0)
    for suffix in ('B', 'KB', 'MB', 'GB', 'TB'):
        if value < 1024 or suffix == 'TB': return f'{value:.1f} {suffix}'
        value /= 1024


def duration_label(value):
    if value is None: return 'Duração não informada'
    hours, remainder = divmod(max(0, int(float(value))), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f'{hours}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes}:{seconds:02d}'
