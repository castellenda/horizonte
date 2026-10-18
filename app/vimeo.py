"""Bounded Vimeo metadata resolution using native yt-dlp extractors only.

Download failures never trigger URL fallback. Private/unlisted/embed URLs retain
their complete original URL and headers; this module does not obtain credentials.
"""
import re
import time
from urllib.parse import urlsplit, urlunsplit


def is_vimeo(url):
    return (urlsplit(url).hostname or '').lower() in ('vimeo.com', 'www.vimeo.com', 'player.vimeo.com')


def normalize_url(url):
    """Remove only observed sharing pairs on plain public-video URL paths.

    Preserve every other query component byte for byte: parsing and re-encoding
    unknown fields could change signed values, plus signs or duplicate keys.
    Player URLs and unlisted paths are deliberately outside this normalization.
    """
    parsed = urlsplit(url)
    if (parsed.scheme not in ('http', 'https')
            or parsed.netloc.lower() not in ('vimeo.com', 'www.vimeo.com')
            or not re.fullmatch(r'/[0-9]+/?', parsed.path)):
        return url
    fields = parsed.query.split('&')
    kept = [field for field in fields if field not in ('fi=pl', 'fe=sh')]
    if fields == kept:
        return url
    return urlunsplit(parsed._replace(query='&'.join(kept)))


def player_fallback(url):
    parsed = urlsplit(url)
    if parsed.hostname not in ('vimeo.com', 'www.vimeo.com') or parsed.query or parsed.fragment:
        return None
    match = re.fullmatch(r'/(\d+)/?', parsed.path)
    return f'https://player.vimeo.com/video/{match[1]}' if match else None


def http_status(exc):
    """Prefer structured HTTP errors, including yt-dlp's nested causes."""
    seen = set()
    pending = [exc]
    while pending:
        error = pending.pop()
        if id(error) in seen:
            continue
        seen.add(id(error))
        for key in ('status', 'code'):
            value = getattr(error, key, None)
            if isinstance(value, int) and 400 <= value <= 599:
                return value
        pending.extend(value for value in (getattr(error, 'cause', None), getattr(error, '__cause__', None)) if value)
        nested = getattr(error, 'exc_info', None)
        if nested and len(nested) > 1 and nested[1]:
            pending.append(nested[1])
    match = re.search(r'HTTP(?: Error)?[ :]+(\d{3})\b', str(exc), re.I)
    return int(match[1]) if match else None


def metadata_options(options):
    if not options:
        options = {}
    # Bound extraction retries here rather than multiplying native retry loops.
    return dict(options, ignoreerrors=False, socket_timeout=15, extractor_retries=0,
                retries=0, fragment_retries=0)


def extract_metadata(ydl, url, check_cancelled=lambda: None, log=lambda message: None):
    """At most three calls: original + eligible player route + one 503 retry.

    A successful extraction (including warnings about optional manifests) is
    returned unchanged. The caller's existing format planner remains responsible
    for determining whether any usable formats exist.
    """
    normalized = normalize_url(url)
    route = normalized
    fallback = player_fallback(normalized)
    if normalized != url:
        log('Parâmetros de compartilhamento Vimeo fi=pl/fe=sh removidos para a extração; endereço original preservado.')
    used_fallback = False
    retried_503 = False
    for _ in range(3):
        check_cancelled()
        log(('Analisando Vimeo pelo endereço original.' if normalized == url else 'Analisando Vimeo pelo endereço normalizado.')
            if route == normalized else 'Analisando Vimeo pelo player público compatível.')
        # Trace the actual native call without exposing queries, fragments or
        # unlisted access hashes. Never log the arbitrary input URL here.
        target = urlsplit(route)
        public_path = re.fullmatch(r'/(?:video/)?[0-9]+/?', target.path)
        safe_path = target.path if public_path else '/[caminho preservado]'
        suffix = ' [parâmetros/fragmento preservados; valores ocultos]' if target.query or target.fragment else ''
        log(f'Destino efetivo yt-dlp Vimeo: {target.scheme}://{target.hostname}{safe_path}{suffix}')
        try:
            info = ydl.extract_info(route, download=False)
            check_cancelled()
            if not info:
                raise ValueError('O Vimeo não retornou metadados utilizáveis.')
            info['horizonte_original_url'] = url
            info['horizonte_extraction_url'] = route
            return info
        except Exception as exc:
            check_cancelled()
            status = http_status(exc)
            if status == 503 and not retried_503:
                retried_503 = True
                log('Vimeo temporariamente indisponível (HTTP 503). Uma nova tentativa será feita.')
                for _ in range(10):
                    check_cancelled()
                    time.sleep(0.1)
                continue
            if status in (401, 403, 404):
                raise RuntimeError(f'Vimeo respondeu HTTP {status}. O vídeo pode estar indisponível ou exigir autorização; nenhum acesso será contornado.') from exc
            message = str(exc).lower()
            if (status is None and fallback and not used_fallback
                    and 'the web client only works when logged-in' in message
                    # yt-dlp appends generic --password/--cookies suggestions
                    # to the known error. Those suggestions are not evidence
                    # that this particular video is password protected.
                    and not any(word in message for word in (
                        'password required', 'password-protected', 'password protected',
                        'private video', 'private content', 'domain restriction',
                        'domain-restricted', 'unlisted video', 'embed-only', 'drm'))):
                used_fallback = True
                route = fallback
                log('O extrator informou uma incompatibilidade do cliente web; tentando o player público do mesmo vídeo.')
                continue
            if status == 503:
                raise RuntimeError('Vimeo temporariamente indisponível (HTTP 503). Tente novamente mais tarde.') from exc
            if 'the web client only works when logged-in' in message:
                if fallback and used_fallback:
                    log('A análise pelo player também falhou; nenhuma transferência foi iniciada.')
                elif not fallback:
                    log('O endereço contém parâmetros ou não é um link público simples; foi preservado sem conversão automática para o player.')
            raise
    raise RuntimeError('O limite de tentativas de análise do Vimeo foi atingido.')
