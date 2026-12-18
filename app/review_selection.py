"""Exact document ranges and conservative word timing. No models or media I/O."""
import math
from . import transcription_project as data


def units(text):return len(text.encode('utf-16-le'))//2


def index(text,offset):
    # Qt positions count UTF-16 code units, Python slices count code points.
    return len(text.encode('utf-16-le')[:max(0,offset)*2].decode('utf-16-le','ignore'))


def selection(project,spans,start,end):
    rows={r['id']:r for r in project['document']['segments']};parts=[];words=[];precise=True;edges=[];partial=False
    for span in spans:
        a,b=max(start,span['start']),min(end,span['end'])
        if b<=a:continue
        row=rows[span['id']];text=data.text_for(project,row)
        left,right=index(text,a-span['start']),index(text,b-span['start'])
        parts.append(dict(id=row['id'],start=left,end=right,before=text,text=text[left:right]))
        hits=[];position=0;covered=set();reliable=set();tokens=set()
        for word in row.get('words',[]):
            value=word.get('text',word.get('word','')).strip()
            found=text.find(value,position) if value else -1
            if found<0:precise=False;continue
            position=found+len(value);tokens.update(range(found,position))
            if position<=left or found>=right:continue
            covered.update(range(max(left,found),min(right,position)))
            a,b=word.get('start'),word.get('end')
            score=word.get('alignment_score',1)
            valid=(word.get('alignment_status')=='aligned' and all(isinstance(v,(int,float)) and math.isfinite(v) for v in (a,b,score))
                   and row['start']<=a<b<=row['end']+.01 and score>=.1)
            if not valid:partial=True
            else:
                hits.append((a,b));reliable.update(range(max(left,found),min(right,position)))
        # r6: characters of word tokens and letters/digits count; loose punctuation and spaces
        # between words are not words (they used to flag whole phrases as "partially aligned").
        selected=[i for i in range(left,right) if not text[i].isspace() and (i in tokens or text[i].isalnum())]
        if selected:
            edges.append((selected[0] in reliable,selected[-1] in reliable))
            if any(i not in covered for i in selected):partial=True
        if text!=row['text']:precise=False
        words.extend(hits)
    identifiers=[p['id'] for p in parts]
    if not identifiers:return None
    # Interior gaps/low scores do not discard reliable first/last word bounds.
    # Uncertain edges, edited mappings or backwards/overlapping timings still
    # require the explicit full-timecode action; no timestamps are invented.
    precise=bool(precise and words and edges and edges[0][0] and edges[-1][1]
                 and all(current[0]>=previous[1]-.01 for previous,current in zip(words,words[1:])))
    # Preserve the visual whitespace between body spans; headers are read-only.
    content='';by_id={s['id']:s for s in spans}
    for i,part in enumerate(parts):
        if i:
            previous=by_id[parts[i-1]['id']]
            current=by_id[part['id']]
            content+=' ' if previous['group_ids']==current['group_ids'] else '\n\n'
        content+=part['text']
    # r6: without reliable word timings the interval is the touched segments (never invented);
    # it is exact when whole segments are selected, approximate when only part of one is.
    def rest(part):
        text=data.text_for(project,rows[part['id']]);return text[:part['start']]+text[part['end']:]
    whole=all(not any(c.isalnum() for c in rest(p)) for p in parts)
    return dict(parts=parts,text=content,ids=identifiers,precise=precise,partial=bool(precise and partial),approximate=bool(not precise and not whole),
        start=min(a for a,b in words) if precise and words else min(rows[i]['start'] for i in identifiers),
        end=max(b for a,b in words) if precise and words else max(rows[i]['end'] for i in identifiers))


def complete(project,identifiers):
    """A full displayed timecode can contain several immutable utterance IDs."""
    rows={row['id']:row for row in project['document']['segments']}
    parts=[]
    for identifier in identifiers:
        text=data.text_for(project,rows[identifier])
        parts.append(dict(id=identifier,start=0,end=len(text),before=text,text=text))
    return dict(parts=parts,text=' '.join(part['text'] for part in parts),ids=list(identifiers))


def replace(project,value,replacement):
    """One undoable edit; every unselected character and original timestamp survives."""
    rows={r['id']:r for r in project['document']['segments']};updates={}
    for n,part in enumerate(value['parts']):
        text=data.text_for(project,rows[part['id']])
        if text!=part['before']:raise ValueError('A seleção mudou. Selecione o trecho novamente.')
        updates[part['id']]=text[:part['start']]+(replacement if n==0 else '')+text[part['end']:]
    if not any(v.strip() for v in updates.values()):raise ValueError('Selecione uma fala e informe o texto.')
    if all(data.text_for(project,rows[k])==v for k,v in updates.items()):return
    data.snapshot(project,'text-range',segment_ids=list(updates))
    project['edits'].setdefault('texts',{}).update(updates)
