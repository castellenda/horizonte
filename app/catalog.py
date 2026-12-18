from urllib.parse import urlparse


def resolution(width, height):
    """The "p" of a picture is its SHORT side: a vertical Short of 1080x1920 is 1080p, like a
    1920x1080 video. v1.0.2 (05/11): heights were compared raw, so "360p" on a Short picked 144x256
    and "1080p" picked 608x1080. Unknown width keeps the reported height."""
    if width and height:
        return min(int(width), int(height))
    return height


def unknown_codec(value):
    return value in (None, '', 'unknown')


def mp4_video(format):
    codec = (format.get('vcodec') or '').lower()
    return (codec.startswith(('avc', 'h264', 'hev', 'hvc', 'hevc', 'h265', 'av01', 'av1', 'mpeg4'))
            or unknown_codec(codec) and format.get('ext') == 'mp4')


def mp4_audio(format):
    codec = (format.get('acodec') or '').lower()
    return (codec.startswith(('mp4a', 'aac', 'mp3', 'ac-3', 'ec-3'))
            or unknown_codec(codec) and format.get('ext') in ('mp4', 'm4a'))


def validate_url(value):
    value = value.strip()
    parsed = urlparse(value)
    if parsed.scheme not in ('https', 'http') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Insira uma URL HTTP ou HTTPS válida, sem credenciais no endereço.')
    return value


def summarize(info, audio_language=None):
    from .audio_tracks import choose_context
    _,audio_selection=choose_context(info,audio_language)
    if info.get('has_drm'):
        raise ValueError('Este conteúdo foi identificado como protegido por DRM.')
    if info.get('_type') in ('playlist', 'multi_video') or info.get('entries') is not None:
        raise ValueError('Esta versão aceita um vídeo por vez. Abra o link de um vídeo individual.')
    if info.get('is_live'):
        raise ValueError('Transmissões ao vivo ainda não são suportadas nesta versão.')
    fields = ('format_id', 'ext', 'width', 'height', 'fps', 'vcodec', 'acodec',
              'abr', 'vbr', 'tbr', 'quality', 'dynamic_range', 'filesize', 'filesize_approx',
              'audio_channels', 'language', 'format_note','language_preference')
    formats = []
    source = info.get('formats') or [info]
    # YoutubeDL returns formats sorted worst-to-best using its codec, FPS,
    # preference, bitrate and quality policy. Preserve that order across JSON IPC.
    for rank, f in enumerate(source):
        if f.get('has_drm') or not f.get('url') or f.get('vcodec') == 'images':
            continue
        item = {key: f.get(key) for key in fields}
        item['frame_height'] = f.get('height'); item['height'] = resolution(f.get('width'), f.get('height'))
        item['format_id'] = str(f.get('format_id') or info.get('format_id') or '0')
        item['selection_rank'] = rank
        # Missing codec information is kept unknown rather than inventing an audio track.
        item['has_video'] = (f.get('vcodec') not in (None, 'none') or bool(f.get('height'))
                             or (f.get('vcodec') is None and f.get('ext') in ('mp4', 'mkv', 'webm', 'mov')))
        # Native HLS extractors can explicitly identify an audio-only rendition
        # via audio_ext while leaving its codec unknown (e.g. Vimeo). Preserve
        # that declared track without inventing AAC or treating video as audio.
        declared_audio_only = (f.get('vcodec') == 'none' and unknown_codec(f.get('acodec'))
                               and f.get('audio_ext') not in (None, 'none'))
        item['has_audio'] = (f.get('acodec') not in (None, 'none')
                             or bool(f.get('audio_channels')) or declared_audio_only)
        if item['has_video'] or item['has_audio']:
            formats.append(item)
    if not formats:
        raise ValueError('Nenhum formato acessível sem DRM foi encontrado.')
    return {'audio_selection':audio_selection,'id': info.get('id'), 'title': info.get('title') or 'Vídeo sem título',
            'duration': info.get('duration'), 'webpage_url': info.get('webpage_url'),
            'author': info.get('uploader') or info.get('channel') or info.get('creator'),
            'thumbnail': info.get('thumbnail'), 'extractor': info.get('extractor_key') or info.get('extractor'),
            'formats': formats}


def available_formats(catalog, kind, container, height=None):
    values = catalog['formats']
    if kind == 'audio':
        return sorted([f for f in values if f['has_audio']], key=lambda f: (not f['has_video'], f.get('selection_rank', 0), f.get('abr') or f.get('tbr') or 0), reverse=True)
    values = [f for f in values if f['has_video']]
    if container == 'mp4':
        values = [f for f in values if mp4_video(f) and (not f['has_audio'] or mp4_audio(f))]
    if height is not None:
        values = [f for f in values if f.get('height') == height]
    return sorted(values, key=lambda f: (f.get('height') or 0, f.get('fps') or 0, codec_comfort(f), f.get('selection_rank', 0), f.get('tbr') or 0), reverse=True)


def codec_comfort(format):
    """v1.0.6.1 c028: at the same size and frame rate, H.264 first (plays in the built-in player, QuickTime,
    Premiere and Resolve), then HEVC/VP9, and AV1 last - Macs without an AV1 decoder played those as sound only."""
    codec = (format.get('vcodec') or '').lower()
    if codec.startswith(('avc', 'h264')): return 3
    if codec.startswith(('av01', 'av1')): return 0
    if unknown_codec(codec): return 1
    return 2


def download_plan(catalog, selected, kind, container):
    if kind == 'audio':
        if not selected['has_audio']:
            raise ValueError('O formato escolhido não contém áudio. Selecione uma faixa de áudio.')
        return {'format': selected['format_id'], 'expect_audio': True, 'expect_video': False,
                'parts': [_part(selected)]}
    if not selected['has_video']:
        raise ValueError('O formato escolhido não contém vídeo.')
    if selected not in available_formats(catalog, kind, container):
        raise ValueError('Este formato não é compatível com MP4 sem recodificar. Escolha MKV ou outro formato.')
    selector = selected['format_id']
    parts = [_part(selected)]
    expect_audio = selected['has_audio']
    if not expect_audio:
        audios = [f for f in policy_formats(catalog) if f['has_audio'] and not f['has_video']]
        if container == 'mp4':
            audios = [f for f in audios if mp4_audio(f)]
            if not audios and any(f['has_audio'] for f in catalog['formats']):
                raise ValueError('Não há faixa de áudio AAC separada compatível com esta seleção MP4. Escolha MKV ou um formato que já contenha áudio.')
        if audios:
            audio = max(audios, key=lambda f: (f.get('selection_rank', 0), f.get('abr') or f.get('tbr') or 0))
            selector += '+' + audio['format_id']
            parts.append(_part(audio))
            expect_audio = True
        elif any(f['has_audio'] for f in catalog['formats']):
            raise ValueError('Não há faixa de áudio separada para combinar. Escolha um formato que já contenha áudio.')
    return {'format': selector, 'expect_video': True, 'expect_audio': expect_audio, 'parts': parts}


def _part(format):
    return {'id': format['format_id'], 'size': format.get('filesize') or format.get('filesize_approx')}


def policy_formats(catalog):
    """Apply the default audio policy without removing explicit manual choices."""
    chosen=set(catalog.get('audio_selection',{}).get('format_ids',[]))
    return [f for f in catalog['formats'] if not chosen or not f['has_audio'] or f['format_id'] in chosen]


def automatic_selection(catalog, kind, container, height=None):
    """Choose an exact, playable combination; never upscale or silently drop sound."""
    catalog=dict(catalog,formats=policy_formats(catalog))
    for candidate in available_formats(catalog, kind, container, height):
        try:
            return candidate, download_plan(catalog, candidate, kind, container)
        except ValueError:
            continue
    raise ValueError('Não há combinação compatível com esta seleção. Experimente outro formato de saída.')


def available_resolutions(catalog, container):
    heights = {f.get('height') for f in available_formats(catalog, 'video', container) if f.get('height')}
    result = []
    for height in sorted(heights, reverse=True):
        try:
            automatic_selection(catalog, 'video', container, height)
            result.append(height)
        except ValueError:
            continue
    return result


def resolution_label(height):
    names = {4320: '8K', 2160: '4K', 1440: '2K', 1080: 'Full HD', 720: 'HD'}
    return f'{names[height]} — {height}p' if height in names else f'{height}p'

