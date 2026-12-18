"""v1.0.5: Imagens — YouTube thumbnails and Instagram photos.

Network access is bounded (size, time, redirects, host allow-list) and never uses
browser cookies or passwords. Logged-in Instagram content is collected by the
Companion inside the user's own browser and only the image addresses reach the app.
"""
import hashlib
import html
import json
import re
import ssl
import time
from pathlib import Path
from urllib.parse import urlsplit, quote
from urllib.request import Request, build_opener, HTTPSHandler

from .thumbnails import SafeRedirect

MAX_IMAGE_BYTES = 30 * 1024 * 1024
MAX_PAGE_BYTES = 3 * 1024 * 1024
USER_AGENT = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 '
              '(KHTML, like Gecko) Version/17.0 Safari/605.1.15')
YOUTUBE_SIZES = (('maxresdefault', 'Máxima'), ('sddefault', 'Alta'),
                 ('hqdefault', 'Média'), ('mqdefault', 'Pequena'))
FORMATS = ('original', 'jpg', 'png')
IMAGE_HOSTS = ('i.ytimg.com', 'img.youtube.com', 'i9.ytimg.com')
IMAGE_HOST_SUFFIXES = ('.cdninstagram.com', '.fbcdn.net')
PAGE_HOSTS = ('www.youtube.com', 'www.instagram.com')


class ImageError(Exception):
    """`code` is stable (tests, Companion); str() is the Portuguese message shown in the app."""
    def __init__(self, code, text):
        super().__init__(text); self.code = code


# ---------------------------------------------------------------- sources
def _split(url):
    """Links pasted without the scheme ('youtube.com/watch?v=…', 'instagram.com/p/…') are accepted."""
    text = str(url).strip()
    if text and '://' not in text: text = 'https://' + text
    return urlsplit(text)


def youtube_id(url):
    try: parts = _split(url)
    except ValueError: return None
    host = (parts.hostname or '').lower()
    if host in ('youtu.be', 'www.youtu.be'):
        candidate = parts.path.strip('/').split('/')[0]
    elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com'):
        if parts.path == '/watch':
            match = re.search(r'(?:^|&)v=([^&]+)', parts.query); candidate = match.group(1) if match else ''
        else:
            match = re.match(r'^/(?:shorts|live|embed|v)/([^/?#]+)', parts.path); candidate = match.group(1) if match else ''
    else:
        return None
    return candidate if re.fullmatch(r'[A-Za-z0-9_-]{11}', candidate or '') else None


def instagram_code(url):
    try: parts = _split(url)
    except ValueError: return None
    host = (parts.hostname or '').lower()
    if host not in ('instagram.com', 'www.instagram.com', 'm.instagram.com'): return None
    match = re.match(r'^/(?:[A-Za-z0-9._]+/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]{5,64})/?', parts.path)
    return match.group(1) if match else None


def detect(url):
    if youtube_id(url): return 'youtube'
    if instagram_code(url): return 'instagram'
    return None


def allowed_image_url(url):
    try: parts = urlsplit(str(url))
    except ValueError: return False
    host = (parts.hostname or '').lower()
    if parts.scheme != 'https' or parts.username or parts.password or not host: return False
    return host in IMAGE_HOSTS or any(host.endswith(suffix) for suffix in IMAGE_HOST_SUFFIXES)


# ---------------------------------------------------------------- network
def fetch(url, limit=MAX_IMAGE_BYTES, timeout=15, accept_page=False):
    """Bounded HTTPS GET of an allow-listed address; returns bytes (404 → ImageError NOT_FOUND)."""
    host = (urlsplit(url).hostname or '').lower()
    if not (allowed_image_url(url) or (accept_page and host in PAGE_HOSTS and url.startswith('https://'))):
        raise ImageError('INVALID_URL', 'Endereço de imagem não permitido.')
    from urllib.error import HTTPError
    opener = build_opener(SafeRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    try:
        with opener.open(Request(url, headers={'User-Agent': USER_AGENT, 'Accept-Language': 'pt-BR,pt;q=0.9'}), timeout=timeout) as response:
            final = (urlsplit(response.geturl()).hostname or '').lower()
            if not (allowed_image_url(response.geturl()) or (accept_page and final in PAGE_HOSTS)):
                raise ImageError('INVALID_URL', 'Endereço de imagem não permitido.')
            length = response.headers.get('Content-Length')
            if length and length.isdigit() and int(length) > limit:
                raise ImageError('TOO_LARGE', 'A imagem é grande demais.')
            chunks = []; total = 0; deadline = time.monotonic() + timeout * 2
            while True:
                block = response.read(65536)
                if not block: break
                total += len(block)
                if total > limit: raise ImageError('TOO_LARGE', 'A imagem é grande demais.')
                if time.monotonic() > deadline: raise ImageError('TIMEOUT', 'A conexão demorou demais. Tente de novo.')
                chunks.append(block)
            return b''.join(chunks)
    except HTTPError as exc:
        if exc.code == 404: raise ImageError('NOT_FOUND', 'Imagem não encontrada.') from None
        raise ImageError('NETWORK', 'Não foi possível baixar a imagem (erro {}).'.format(exc.code)) from None
    except ImageError: raise
    except Exception:
        raise ImageError('NETWORK', 'Sem conexão com o site. Verifique a internet e tente de novo.') from None


def image_size(data):
    """(width, height, format) decoded by Qt, or None when the bytes are not a valid image."""
    from PySide6.QtCore import QByteArray, QBuffer, QIODevice
    from PySide6.QtGui import QImageReader
    buffer = QBuffer(); buffer.setData(QByteArray(data)); buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer); kind = bytes(reader.format()).decode().lower()
    image = reader.read()
    if image.isNull(): return None
    return image.width(), image.height(), {'jpeg': 'jpg'}.get(kind, kind or 'jpg')


# ---------------------------------------------------------------- analysis
def analyze_youtube(url, fetcher=fetch):
    video = youtube_id(url)
    if not video: raise ImageError('UNSUPPORTED', 'Link do YouTube não reconhecido.')
    title, author = 'Vídeo do YouTube', ''
    try:
        page = fetcher('https://www.youtube.com/oembed?format=json&url=' + quote('https://www.youtube.com/watch?v=' + video, safe=''),
                       limit=256 * 1024, timeout=8, accept_page=True)
        meta = json.loads(page.decode('utf-8', 'replace'))
        title = str(meta.get('title') or title); author = str(meta.get('author_name') or '')
    except Exception:
        pass
    sizes = []; seen = set()
    for key, label in YOUTUBE_SIZES:
        address = 'https://i.ytimg.com/vi/{}/{}.jpg'.format(video, key)
        try: data = fetcher(address)
        except ImageError: continue
        size = image_size(data)
        # YouTube answers missing sizes with a 120×90 grey placeholder.
        if not size or size[:2] in seen or size[0] <= 120: continue
        seen.add(size[:2])
        sizes.append(dict(key=key, label=label, url=address, width=size[0], height=size[1], format=size[2], data=data))
    if not sizes: raise ImageError('NOT_FOUND', 'Este vídeo não tem thumbnail disponível.')
    return dict(source='youtube', url='https://www.youtube.com/watch?v=' + video, id=video,
                title=title, author=author, sizes=sizes)


def _flatten(text):
    """Undo the (often double) JSON string escaping of the embed page script."""
    for _ in range(6):
        flat = text.replace('\\/', '/').replace('\\"', '"').replace('\\\\', '\\')
        if flat == text: break
        text = flat
    return re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text)


def _media(index, kind, url, preview):
    return dict(index=index, kind=kind, url=url, preview=preview)


def parse_instagram_embed(page):
    """Post items in order (photos and videos) and the author, from the public embed page."""
    text = page.decode('utf-8', 'replace') if isinstance(page, bytes) else page
    author = ''
    match = re.search(r'class="UsernameText"[^>]*>([^<]+)<', text)
    if match: author = html.unescape(match.group(1)).strip()
    flat = _flatten(text)
    if not author:
        match = re.search(r'"owner":\{[^{}]*?"username":"([A-Za-z0-9._]+)"', flat)
        if match: author = match.group(1)
    items = []; seen = set()
    def add(kind, url, preview):
        url = html.unescape(url or ''); preview = html.unescape(preview or url)
        if allowed_image_url(url) and allowed_image_url(preview) and url not in seen:
            seen.add(url); items.append(_media(len(items) + 1, kind, url, preview))
    def node(chunk):
        display = re.search(r'"display_url":"([^"]+)"', chunk)
        if not display: return
        if re.search(r'"is_video":true', chunk):
            video = re.search(r'"video_url":"([^"]+)"', chunk)
            add('video', video.group(1) if video else '', display.group(1))
        else:
            add('image', display.group(1), display.group(1))
    sidecar = re.search(r'"edge_sidecar_to_children"', flat)
    if sidecar:
        for chunk in re.split(r'"node":\{', flat[sidecar.end():])[1:]: node(chunk)
    if not items:
        match = re.search(r'"shortcode_media":\{', flat)
        if match: node(flat[match.end():match.end() + 20000])
    if not items:
        for tag in re.finditer(r'<img[^>]+class="EmbeddedMediaImage"[^>]*>', text):
            src = re.search(r'\ssrc="([^"]+)"', tag.group(0))
            if src: add('image', src.group(1), src.group(1))
    return items, author


def _best(candidates):
    usable = [c for c in candidates or [] if isinstance(c, dict) and c.get('url')]
    return max(usable, key=lambda c: (c.get('width') or 0) * (c.get('height') or 0))['url'] if usable else None


def items_from_product(product):
    """Items (photo/video, post order) from Instagram's media 'product' (API / yt-dlp)."""
    nodes = product.get('carousel_media') or [product]
    items = []
    for node in nodes:
        if not isinstance(node, dict): continue
        preview = _best((node.get('image_versions2') or {}).get('candidates'))
        if node.get('media_type') == 2 or node.get('video_versions'):
            video = _best(node.get('video_versions'))
            if video and preview and allowed_image_url(video) and allowed_image_url(preview):
                items.append(_media(len(items) + 1, 'video', video, preview))
        elif preview and allowed_image_url(preview):
            items.append(_media(len(items) + 1, 'image', preview, preview))
    return items, str((product.get('user') or {}).get('username') or '')


def instagram_product(url):
    """Public post read by yt-dlp's Instagram extractor (no login, no cookies); the raw media
    'product' is captured before yt-dlp drops the photos (it only keeps videos)."""
    from yt_dlp import YoutubeDL
    from yt_dlp.extractor.instagram import InstagramIE

    class Capture(InstagramIE):
        captured = None
        def _extract_product(self, product, *args, **kwargs):
            self.captured = product
            return {'_type': 'playlist', 'id': str(product.get('code') or 'post'), 'entries': []}

    with YoutubeDL({'quiet': True, 'no_warnings': True, 'socket_timeout': 20, 'cachedir': False}) as ydl:
        extractor = Capture(ydl); extractor.extract(url)
        return extractor.captured


def analyze_instagram(url, fetcher=fetch, reader=None):
    code = instagram_code(url)
    if not code: raise ImageError('UNSUPPORTED', 'Link do Instagram não reconhecido.')
    post_url = 'https://www.instagram.com/p/{}/'.format(code)
    items, author = [], ''
    try:
        product = (reader or instagram_product)(post_url)
        if isinstance(product, dict): items, author = items_from_product(product)
    except Exception:
        items = []
    if not items:
        try:
            page = fetcher('https://www.instagram.com/p/{}/embed/captioned/'.format(code), limit=MAX_PAGE_BYTES, timeout=12, accept_page=True)
            items, author = parse_instagram_embed(page)
        except ImageError:
            items = []
    if not items:
        raise ImageError('NEEDS_BROWSER', 'Não foi possível ler as fotos deste post pelo link. '
                         'Se o post for privado ou pedir login, abra-o no navegador e use '
                         '“Baixar imagens” no Horizonte Companion.')
    return media_from_items(items, author, post_url, code, fetcher)


def media_from_items(items, author, post_url, code, fetcher=fetch):
    """Fetch every photo (and the cover of every video) so the page can preview them."""
    result = []
    for item in items[:20]:
        try: data = fetcher(item['preview'])
        except ImageError: continue
        size = image_size(data)
        if not size: continue
        result.append(dict(item, width=size[0], height=size[1], format=size[2], data=data))
    if not result: raise ImageError('NOT_FOUND', 'As fotos deste post não puderam ser baixadas.')
    return dict(source='instagram', url=post_url, id=code, author=author or 'instagram',
                title='{} – post {}'.format(author or 'instagram', code), images=result)


def images_from_addresses(addresses, author, post_url, code, fetcher=fetch):
    return media_from_items([_media(i, 'image', a, a) for i, a in enumerate(addresses, 1)], author, post_url, code, fetcher)


def analyze(url, fetcher=fetch):
    kind = detect(url)
    if kind == 'youtube': return analyze_youtube(url, fetcher)
    if kind == 'instagram': return analyze_instagram(url, fetcher)
    raise ImageError('UNSUPPORTED', 'Cole um link de vídeo do YouTube ou de um post do Instagram.')


# ---------------------------------------------------------------- saving
_UNSAFE = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')


def safe_name(text, limit=120):
    name = _UNSAFE.sub(' ', str(text)).strip().strip('.')
    name = re.sub(r'\s+', ' ', name)
    return (name[:limit].rstrip() or 'imagem')


def unique_path(folder, stem, extension):
    path = Path(folder) / '{}.{}'.format(stem, extension); number = 2
    while path.exists():
        path = Path(folder) / '{} ({}).{}'.format(stem, number, extension); number += 1
    return path


def save(data, folder, stem, output='original'):
    """Write the image (as received, or converted with Qt) and verify it decodes. Returns a dict."""
    if output not in FORMATS: raise ValueError('INVALID_FORMAT')
    size = image_size(data)
    if not size: raise ImageError('INVALID_IMAGE', 'O arquivo recebido não é uma imagem válida.')
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    extension = size[2] if output == 'original' else output
    if extension not in ('jpg', 'png', 'webp', 'gif', 'heic', 'avif'): extension = 'jpg'
    path = unique_path(folder, safe_name(stem), extension)
    temporary = path.with_name('.' + path.name + '.part')
    try:
        if output == 'original':
            temporary.write_bytes(data)
        else:
            from PySide6.QtGui import QImage
            image = QImage.fromData(data)
            if output == 'jpg' and image.hasAlphaChannel():
                from PySide6.QtGui import QPainter, QColor
                flat = QImage(image.size(), QImage.Format.Format_RGB32); flat.fill(QColor('#ffffff'))
                painter = QPainter(flat); painter.drawImage(0, 0, image); painter.end(); image = flat
            if not image.save(str(temporary), 'JPG' if output == 'jpg' else 'PNG', 95 if output == 'jpg' else -1):
                raise ImageError('WRITE_FAILED', 'Não foi possível salvar a imagem.')
        written = temporary.read_bytes()
        check = image_size(written)
        if not check: raise ImageError('INVALID_IMAGE', 'A imagem salva não pôde ser verificada.')
        temporary.replace(path)
    except OSError as exc:
        temporary.unlink(missing_ok=True)
        raise ImageError('WRITE_FAILED', 'Não foi possível salvar a imagem: ' + str(exc)) from None
    except Exception:
        temporary.unlink(missing_ok=True); raise
    return dict(path=str(path), width=check[0], height=check[1], format=extension,
                verification=dict(decoded_without_errors=True, image=True, width=check[0], height=check[1]))


MAX_VIDEO_BYTES = 2 * 1024 * 1024 * 1024


def save_video(url, folder, stem, fetch_to=None):
    """Instagram carousel video (direct MP4 from the CDN), verified with FFmpeg like any download."""
    if not allowed_image_url(url): raise ImageError('INVALID_URL', 'Endereço de imagem não permitido.')
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    path = unique_path(folder, safe_name(stem), 'mp4')
    temporary = path.with_name('.' + path.name + '.part')
    try:
        (fetch_to or fetch_file)(url, temporary)
        from .paths import media_tools
        from .verification import verify
        ffmpeg, ffprobe = media_tools()
        verification = verify(temporary, ffmpeg, ffprobe, True, False, mode='fast')
        temporary.replace(path)
    except ImageError:
        temporary.unlink(missing_ok=True); raise
    except Exception as exc:
        temporary.unlink(missing_ok=True)
        raise ImageError('INVALID_VIDEO', 'O vídeo recebido não pôde ser verificado.') from exc
    return dict(path=str(path), width=None, height=verification.get('height'), format='mp4', video=True,
                verification=verification)


def fetch_file(url, target, limit=MAX_VIDEO_BYTES, timeout=30):
    from urllib.error import HTTPError
    if not allowed_image_url(url): raise ImageError('INVALID_URL', 'Endereço de imagem não permitido.')
    opener = build_opener(SafeRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    try:
        with opener.open(Request(url, headers={'User-Agent': USER_AGENT}), timeout=timeout) as response, open(target, 'wb') as out:
            if not allowed_image_url(response.geturl()): raise ImageError('INVALID_URL', 'Endereço de imagem não permitido.')
            total = 0
            while True:
                block = response.read(1024 * 1024)
                if not block: break
                total += len(block)
                if total > limit: raise ImageError('TOO_LARGE', 'O vídeo é grande demais.')
                out.write(block)
    except HTTPError as exc:
        raise ImageError('NETWORK', 'Não foi possível baixar o vídeo (erro {}).'.format(exc.code)) from None
    except ImageError: raise
    except Exception:
        raise ImageError('NETWORK', 'Sem conexão com o site. Verifique a internet e tente de novo.') from None


def record(store, result, source_url, title, author, thumbnail_url=None):
    """Verified history entry for a saved image (content_type 'image')."""
    key = 'image:' + hashlib.sha256((str(source_url) + '|' + result['path']).encode()).hexdigest()
    platform = 'Instagram' if instagram_code(source_url) else 'YouTube' if youtube_id(source_url) else None
    return store.record_verified(key, title, result['path'], result['verification'],
                                 dict(source_url=source_url, content_type='video' if result.get('video') else 'image', height=result['height'],
                                      platform=platform, author=author, thumbnail_url=thumbnail_url))


def youtube_stem(analysis, size):
    return '{} – thumbnail'.format(analysis.get('title') or analysis.get('id'))


def instagram_stem(analysis, index):
    return '{} – post {} – {}'.format(analysis.get('author') or 'instagram', analysis.get('id'), index)


def images_folder(destination):
    return Path(destination) / 'Imagens'
