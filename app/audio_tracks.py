"""Shared conservative audio-track selection, using extractor metadata only."""
import re

def language(value):
    value=(value or '').lower().replace('_','-')
    return re.sub(r'-(?:orig|default)$','',value)

def choose_context(info,preferred=None):
    formats=info.get('formats') or []
    audio=[f for f in formats if f.get('acodec') not in (None,'none') or f.get('audio_channels') or f.get('audio_ext') not in (None,'none')]
    preferred=language(preferred)
    chosen=[];reason='extractor-fallback-unidentified-original'
    if preferred:
        # Exact regional preference first; only an explicitly generic language
        # accepts its regional variants. pt-PT never silently becomes pt-BR.
        chosen=[f for f in audio if language(f.get('language'))==preferred]
        if not chosen and '-' not in preferred:chosen=[f for f in audio if language(f.get('language')).split('-')[0]==preferred]
        if chosen:reason='explicit-language'
    if not chosen:
        chosen=[f for f in audio if '(original)' in (f.get('format_note') or '').lower() or (f.get('language') or '').endswith('-orig') or (f.get('language_preference') or 0)>=10]
        if chosen:reason='identified-original'
    if chosen:
        languages={language(f.get('language')) for f in chosen if f.get('language')}
        # Keep other qualities/containers of the same original track, but not
        # translated audio or audio-description variants.
        chosen=[f for f in audio if f in chosen or language(f.get('language')) in languages and 'dub' not in (f.get('format_note') or '').lower() and not (f.get('language') or '').endswith('-desc')]
        filtered=[f for f in formats if f not in audio or f in chosen]
    else:filtered=formats
    diagnostic=dict(requested_language=preferred or None,media_language=info.get('language'),reason=reason,
        format_ids=[str(f.get('format_id',''))[:80] for f in chosen],languages=sorted({str(f.get('language')) for f in chosen if f.get('language')}))
    if filtered==formats:return info,diagnostic
    return dict(info,formats=filtered),diagnostic

def selected_diagnostic(info):
    tracks=info.get('requested_formats') or info.get('requested_downloads') or [info]
    return dict(format_ids=[str(f.get('format_id',''))[:80] for f in tracks],
                languages=[str(f.get('language'))[:40] for f in tracks if f.get('language')])
