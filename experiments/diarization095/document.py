"""Portable transcript representation; no Qt, ML imports, or inferred names."""
import copy
import math


def interval(row):
    a, b = row.get('start'), row.get('end')
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in (a, b)):
        return None
    return (float(a), float(b)) if 0 <= a < b else None


def overlap(a, b):
    return max(0., min(a[1], b[1]) - max(a[0], b[0]))


def aligned_segment(raw, result, dictionary):
    """Keep lexical text, reject invented/interpolated timings and label scores."""
    words=[]
    for source in result.get('word_segments',[]):
        text=source.get('word','')
        word=dict(text=text,start=source.get('start'),end=source.get('end'))
        score=source.get('score')
        unknown=any(c.isalnum() and c.lower() not in dictionary for c in text)
        valid=interval(word) and isinstance(score,(int,float)) and math.isfinite(score) and not unknown
        word['alignment_status']='aligned' if valid else 'unaligned'
        word['alignment_score']=float(score) if isinstance(score,(int,float)) and math.isfinite(score) else None
        if not valid:word.update(start=None,end=None)
        words.append(word)
    # Missing/split words must not disappear from structured exports. If the
    # aligner changes lexical coverage, retain original words without timings.
    if [w['text'] for w in words]!=raw['text'].split():
        words=[dict(text=text,start=None,end=None,alignment_status='unaligned',alignment_score=None)
               for text in raw['text'].split()]
    spans=[interval(w) for w in words]
    all_aligned=bool(spans) and all(spans)
    return dict(raw,asr_start=raw['start'],asr_end=raw['end'],words=words,
                start=min(s[0] for s in spans) if all_aligned else raw['start'],
                end=max(s[1] for s in spans) if all_aligned else raw['end'],
                timing_source='whisperx-forced-alignment' if all_aligned else 'whisper-segment-fallback',
                word_timing_source='whisperx-forced-alignment')


def attribute(row, turns):
    """Keep all intersecting labels; never assign nearest voice across silence.

    Speaker overlap means simultaneous annotations, not merely a change of
    speaker somewhere in the word/segment. Relative overlap is evidence in
    seconds, never a fabricated confidence probability.
    """
    span = interval(row)
    if span is None:
        return dict(speaker_id=None, candidates=[], overlap=False, ambiguous=True)
    totals, intersections = {}, []
    for turn in turns:
        other = interval(turn)
        if other is None:
            raise ValueError('Invalid diarization interval')
        amount = overlap(span, other)
        if amount:
            label = turn['speaker_id']
            totals.setdefault(label, []).append((max(span[0],other[0]),min(span[1],other[1])))
            intersections.append((label, other))
    # Union intervals per label so duplicate/overlapping annotations cannot
    # inflate the evidence for a speaker.
    evidence = {}
    for label, spans in totals.items():
        merged = []
        for a, b in sorted(spans):
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
            else:
                merged.append((a,b))
        evidence[label] = sum(b-a for a,b in merged)
    ranked = sorted(evidence, key=lambda label: (-evidence[label], label))
    simultaneous = any(x != y and overlap((max(a[0],span[0]),min(a[1],span[1])),
                                         (max(b[0],span[0]),min(b[1],span[1]))) > 0
                       for i,(x,a) in enumerate(intersections) for y,b in intersections[i+1:])
    ambiguous = len(ranked) != 1
    # A word crossing a change, a tie, or overlapping speech remains ambiguous.
    return dict(speaker_id=ranked[0] if len(ranked)==1 else None,
                candidates=[dict(speaker_id=k, overlap_seconds=round(evidence[k],6)) for k in ranked],
                overlap=simultaneous, ambiguous=ambiguous)


def assemble(metadata, aligned, diarization):
    document = dict(schema_version=1, metadata=copy.deepcopy(metadata), speakers={},
                    segments=[], diarization=copy.deepcopy(diarization),
                    limitations=list(diarization.get('limitations', [])))
    turns = document['diarization']['turns']
    labels = list(dict.fromkeys(t['speaker_id'] for t in sorted(turns,key=lambda t:t['start'])))
    for index,label in enumerate(labels,1):
        document['speakers'][label] = dict(id=label, automatic_label=f'Locutor {index}',
                                          confirmed_name=None, name_hypotheses=[])
    for index, source in enumerate(aligned['segments']):
        segment = copy.deepcopy(source)
        segment['id'] = f'utterance-{index+1}'
        segment.update(attribute(segment, turns))
        for word in segment.get('words', []):
            word.update(attribute(word, turns))
            if diarization.get('overlap_detection')=='unsupported':word['overlap']=None
        if diarization.get('overlap_detection')=='unsupported':segment['overlap']=None
        # Mixed ASR segments are intentionally retained verbatim; word labels
        # permit future display grouping without rewriting recognized text.
        document['segments'].append(segment)
    return document


def rename(document, speaker_id, name):
    """References remain stable; one confirmed name applies to every occurrence."""
    if speaker_id not in document['speakers']:
        raise KeyError(speaker_id)
    document['speakers'][speaker_id]['confirmed_name'] = name.strip() or None


def display_name(document, label):
    if label is None:
        return 'Locutor indefinido'
    speaker = document['speakers'][label]
    return speaker['confirmed_name'] or speaker['automatic_label']


def timecode(seconds):
    ms = round(seconds * 1000)
    minutes, ms = divmod(ms, 60000)
    hours, minutes = divmod(minutes, 60)
    seconds, ms = divmod(ms, 1000)
    return f'{hours:02}:{minutes:02}:{seconds:02}.{ms:03}'


def render_txt(document):
    lines = ['Horizonte Downloader — protótipo 0.9.5',
             'Locutores são agrupamentos automáticos; revise ambiguidades.']
    for segment in document['segments']:
        label = display_name(document, segment['speaker_id'])
        if segment['ambiguous'] and segment['candidates']:
            label += ' (' + ' / '.join(display_name(document,c['speaker_id']) for c in segment['candidates']) + ')'
        flags = ' [sobreposição]' if segment['overlap'] else ''
        span = interval(segment)
        stamp = f'{timecode(span[0])} --> {timecode(span[1])}' if span else 'tempo indisponível'
        lines.append(f'\n[{stamp}] {label}{flags}\n{segment["text"]}')
    return '\n'.join(lines) + '\n'
