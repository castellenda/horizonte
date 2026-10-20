"""Exact document ranges and conservative word timing. No models or media I/O."""
import math
from . import transcription_project as data


def units(text):return len(text.encode('utf-16-le'))//2


def index(text,offset):
    # Qt positions count UTF-16 code units, Python slices count code points.
    return len(text.encode('utf-16-le')[:max(0,offset)*2].decode('utf-16-le','ignore'))


def selection(project,spans,start,end):
    rows={r['id']:r for r in project['document']['segments']};parts=[];words=[];precise=True
    for span in spans:
        a,b=max(start,span['start']),min(end,span['end'])
        if b<=a:continue
        row=rows[span['id']];text=data.text_for(project,row)
        left,right=index(text,a-span['start']),index(text,b-span['start'])
        parts.append(dict(id=row['id'],start=left,end=right,before=text,text=text[left:right]))
        hits=[];position=0;covered=set()
        for word in row.get('words',[]):
            value=word.get('text',word.get('word','')).strip()
            found=text.find(value,position) if value else -1
            if found<0:precise=False;continue
            position=found+len(value)
            if position<=left or found>=right:continue
            covered.update(range(max(left,found),min(right,position)))
            a,b=word.get('start'),word.get('end')
            score=word.get('alignment_score',1)
            valid=(word.get('alignment_status')=='aligned' and all(isinstance(v,(int,float)) and math.isfinite(v) for v in (a,b,score))
                   and row['start']<=a<b<=row['end']+.01 and score>=.1)
            if not valid:precise=False
            else:hits.append((a,b))
        if any(not text[i].isspace() and i not in covered for i in range(left,right)):precise=False
        if text!=row['text'] or not hits:precise=False
        words.extend(hits)
    identifiers=[p['id'] for p in parts]
    if not identifiers:return None
    # Preserve the visual whitespace between body spans; headers are read-only.
    content='';by_id={s['id']:s for s in spans}
    for i,part in enumerate(parts):
        if i:
            previous=by_id[parts[i-1]['id']]
            current=by_id[part['id']]
            content+=' ' if previous['group_ids']==current['group_ids'] else '\n\n'
        content+=part['text']
    return dict(parts=parts,text=content,ids=identifiers,precise=bool(precise and words),
        start=min(a for a,b in words) if precise and words else min(rows[i]['start'] for i in identifiers),
        end=max(b for a,b in words) if precise and words else max(rows[i]['end'] for i in identifiers))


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
