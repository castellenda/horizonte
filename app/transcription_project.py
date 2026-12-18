"""Editable speaker references over immutable recognition/alignment data. No ML/Qt."""
import copy
import datetime
import json
import math
import os
import uuid
from pathlib import Path

SCHEMA='horizonte.transcription.project/1'


def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()


def atomic(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temp.open('x',encoding='utf-8',newline='\n') as stream:
            json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False)
            stream.write('\n');stream.flush();os.fsync(stream.fileno())
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)


def create(document,source,options,identifier=None):
    doc=copy.deepcopy(document)
    old=list(doc.get('speakers',{}));mapping={key:f'speaker_{index:02}' for index,key in enumerate(old,1)}
    speakers={}
    for key,value in doc.get('speakers',{}).items():
        item=copy.deepcopy(value);item.update(id=mapping[key],model_speaker_id=key)
        speakers[mapping[key]]=item
    doc['speakers']=speakers
    for row in doc.get('segments',[])+[w for s in doc.get('segments',[]) for w in s.get('words',[])]:
        if row.get('speaker_id') is not None:row['speaker_id']=mapping[row['speaker_id']]
        for candidate in row.get('candidates',[]):candidate['speaker_id']=mapping[candidate['speaker_id']]
    for kind in ('turns','exclusive_turns'):
        for row in doc.get('diarization',{}).get(kind,[]):row['speaker_id']=mapping[row['speaker_id']]
    project=dict(schema=SCHEMA,id=identifier or uuid.uuid4().hex,created_at=now(),source=copy.deepcopy(source),
        options=copy.deepcopy(options),document=doc,edits=dict(names={},aliases={},assignments={}),history=[],audit=[])
    validate(project);return project


def validate(project):
    if project.get('schema')!=SCHEMA:raise ValueError('Formato de resultado inválido.')
    if not isinstance(project.get('id'),str) or len(project['id'])!=32 or any(c not in '0123456789abcdef' for c in project['id']):
        raise ValueError('Identificador de resultado inválido.')
    doc=project['document'];speakers=doc['speakers'];ids=set()
    for row in doc['segments']:
        if row['id'] in ids:raise ValueError('Identificador de fala duplicado.')
        ids.add(row['id'])
        a,b=row['start'],row['end']
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (a,b)) or not 0<=a<=b:
            raise ValueError('Intervalo de fala inválido.')
        if row.get('speaker_id') is not None and row['speaker_id'] not in speakers:raise ValueError('Locutor inválido.')
    for source,target in project['edits']['aliases'].items():
        if source not in speakers or target not in speakers:raise ValueError('União de locutores inválida.')
        canonical(project,source)
    for identifier,label in project['edits']['assignments'].items():
        if identifier not in ids or (label is not None and label not in speakers):raise ValueError('Correção de fala inválida.')
    for identifier,text in project['edits'].get('texts',{}).items():
        if identifier not in ids or not isinstance(text,str):raise ValueError('Texto de revisão inválido.')
    return project


def load(path):
    return validate(json.loads(Path(path).read_text(encoding='utf-8')))


def save(project,path):
    validate(project);path=Path(path)
    if path.exists():
        existing=load(path)
        if existing['id']!=project['id']:raise FileExistsError('Não sobrescreveremos outro resultado.')
    atomic(path,project)


def canonical(project,label):
    seen=set()
    while label in project['edits']['aliases']:
        if label in seen:raise ValueError('União circular de locutores.')
        seen.add(label);label=project['edits']['aliases'][label]
    return label


def name(project,label,translate=lambda s:s):
    if label is None:return translate('Locutor indefinido')
    label=canonical(project,label)
    if label in project['edits']['names']:return project['edits']['names'][label]
    speaker=project['document']['speakers'][label]
    return speaker.get('confirmed_name') or translate('Locutor')+' '+str(int(label.rsplit('_',1)[1]))


def active_speakers(project):
    return list(dict.fromkeys(canonical(project,key) for key in project['document']['speakers']))


def snapshot(project,operation,**details):
    project['history'].append(copy.deepcopy(project['edits']))
    project['audit'].append(dict(operation=operation,at=now(),**details))


def rename(project,label,value):
    label=canonical(project,label);value=value.strip()
    if label not in project['document']['speakers'] or not value:raise ValueError('Informe um nome de locutor.')
    snapshot(project,'rename',speaker_id=label);project['edits']['names'][label]=value


def assign(project,identifiers,label):
    if label is not None and label not in project['document']['speakers']:raise ValueError('Locutor inválido.')
    known={s['id'] for s in project['document']['segments']}
    if not identifiers or not set(identifiers)<=known:raise ValueError('Selecione uma fala.')
    snapshot(project,'assign',segment_ids=list(identifiers),speaker_id=label)
    for identifier in identifiers:project['edits']['assignments'][identifier]=label


def edit_text(project,identifier,text):
    if identifier not in {s['id'] for s in project['document']['segments']} or not text.strip():raise ValueError('Selecione uma fala e informe o texto.')
    snapshot(project,'text',segment_id=identifier)
    project['edits'].setdefault('texts',{})[identifier]=text.strip()


def replace_text(project,find,replacement,identifiers=None):
    """v1.0.6.1 "Corrigir em todas": replaces `find` (any case) in the edited text of every utterance, or only
    in `identifiers` (one occurrence each: "Nesta ocorrência"). The original recognition stays untouched;
    one undo step. Returns how many were replaced."""
    import re
    find=(find or '').strip();replacement=(replacement or '').strip()
    if not find or not replacement:raise ValueError('Informe o texto e a correção.')
    pattern=re.compile(re.escape(find),re.IGNORECASE)
    targets=[s for s in project['document']['segments'] if (identifiers is None or s['id'] in identifiers) and pattern.search(text_for(project,s))]
    if not targets:return 0
    snapshot(project,'replace',find=find,replacement=replacement,segment_ids=[s['id'] for s in targets])
    total=0
    for segment in targets:
        value,count=pattern.subn(lambda match:replacement,text_for(project,segment),count=1 if identifiers is not None else 0)
        project['edits'].setdefault('texts',{})[segment['id']]=value;total+=count
    return total


def text_for(project,segment):return project['edits'].get('texts',{}).get(segment['id'],segment['text'])


def merge(project,source,target):
    source,target=canonical(project,source),canonical(project,target)
    if source==target:return
    if source not in project['document']['speakers'] or target not in project['document']['speakers']:raise ValueError('Locutor inválido.')
    snapshot(project,'merge',source=source,target=target);project['edits']['aliases'][source]=target


def undo(project):
    if not project['history']:return False
    project['edits']=project['history'].pop();project['audit'].append(dict(operation='undo',at=now()));return True


def effective(project,segment):
    overrides=project['edits']['assignments']
    label=overrides.get(segment['id'],segment.get('speaker_id'))
    return canonical(project,label) if label is not None else None


def groups(project):
    """Presentation-only aggregation; original segments and word times survive."""
    result=[]
    for segment in project['document']['segments']:
        label=effective(project,segment)
        reviewed=segment['id'] in project['edits']['assignments']
        ambiguous=bool(segment.get('ambiguous')) and not reviewed
        row=dict(start=segment['start'],end=segment['end'],text=text_for(project,segment),speaker_id=label,
            overlap=bool(segment.get('overlap')),ambiguous=ambiguous,reviewed=reviewed,
            candidates=segment.get('candidates',[]),ids=[segment['id']])
        previous=result[-1] if result else None
        # r6 fix: only a RELIABLE speaker joins consecutive segments into one paragraph.
        # Without diarization every Whisper segment keeps its own block and timestamps (simple
        # transcripts used to be glued into 45-second blocks; advanced ones escaped only
        # because their segments are flagged "ambiguous").
        if (previous and not (reviewed or previous['reviewed']) and label is not None and project['options'].get('speakers') and previous['speaker_id']==label and not (row['overlap'] or row['ambiguous'] or
                previous['overlap'] or previous['ambiguous']) and 0<=row['start']-previous['end']<=1.5 and
                row['end']-previous['start']<=45 and len(previous['text'])+len(row['text'])<1000):
            previous['text']+=' '+row['text'];previous['end']=row['end'];previous['ids']+=row['ids']
        else:result.append(row)
    return result


def timestamp(seconds,vtt=False):
    value=round(max(0,seconds)*1000);hours,value=divmod(value,3600000);minutes,value=divmod(value,60000);secs,ms=divmod(value,1000)
    return f'{hours:02}:{minutes:02}:{secs:02}'+('.' if vtt else ',')+f'{ms:03}'


def render(project,speakers=True,timecodes=True,translate=lambda s:s):
    lines=[];mapping=[]
    for row in groups(project):
        header=[]
        if timecodes:header.append('['+timestamp(row['start'],True)+' → '+timestamp(row['end'],True)+']')
        if speakers:
            label=name(project,row['speaker_id'],translate)
            if row['ambiguous'] and row['candidates']:
                label+=' ('+' / '.join(dict.fromkeys(name(project,c['speaker_id'],translate) for c in row['candidates']))+')'
            header.append(label)
        if row['overlap'] and (speakers or timecodes):header.append('['+translate('Sobreposição')+']')
        block=(' '.join(header)+'\n' if header else '')+row['text']
        # Map every visual text block to underlying segment IDs for corrections.
        lines.append(block);mapping.extend([row['ids']]*(block.count('\n')+2))
    return '\n\n'.join(lines),mapping


def render_review(project,speakers=True,timecodes=True,translate=lambda s:s):
    """Presentation only; UTF-16 body/header offsets retain immutable utterance IDs."""
    def size(value):return len(value.encode('utf-16-le'))//2
    chunks=[];spans=[];headers=[];blocks=[];position=0
    by_id={row['id']:row for row in project['document']['segments']}
    for group in groups(project):
        if chunks:chunks.append('\n\n');position+=2;blocks.append([])
        group_start=position
        if timecodes:
            value='['+timestamp(group['start'],True)+' → '+timestamp(group['end'],True)+']'
            headers.append(dict(start=position,end=position+size(value),speaker_id=None,kind='timecode',group_ids=group['ids']))
            chunks.append(value+'\n');position+=size(value)+1;blocks.append(group['ids'])
        prefix=[];speaker=None if group['ambiguous'] else group['speaker_id']
        if speakers:prefix.append(name(project,speaker,translate))
        if group['overlap'] and (speakers or timecodes):prefix.append('['+translate('Sobreposição')+']')
        if prefix:
            heading=' '.join(prefix)+':'
            headers.append(dict(start=position,end=position+size(heading),speaker_id=speaker if speakers else None,kind='speaker',group_ids=group['ids']))
            chunks.append(heading+' ');position+=size(heading)+1
        for index,identifier in enumerate(group['ids']):
            if index:chunks.append(' ');position+=1
            text=text_for(project,by_id[identifier]);start=position;chunks.append(text);position+=size(text)
            spans.append(dict(id=identifier,start=start,end=position,group_start=group_start,group_end=None,group_ids=group['ids']))
        for span in spans[-len(group['ids']):]:span['group_end']=position
        blocks.extend([group['ids']]*(group['text'].count('\n')+1))
    return ''.join(chunks),spans,headers,blocks



def export(project,path,kind,speakers=True,timecodes=True,translate=lambda s:s):
    path=Path(path)
    if path.exists():raise FileExistsError('O arquivo já existe. Escolha outro nome.')
    if kind=='json':atomic(path,project);return
    if kind=='txt':text=render(project,speakers,timecodes,translate)[0]+'\n'
    elif kind in ('srt','vtt'):
        blocks=[]
        for index,segment in enumerate(project['document']['segments'],1):
            a,b=segment['start'],segment['end']
            if b<=a:continue
            label=name(project,effective(project,segment),translate)
            content=(label+': ' if speakers else '')+text_for(project,segment)
            if segment.get('overlap'):content='['+translate('Sobreposição')+'] '+content
            blocks.append(f"{index}\n{timestamp(a,kind=='vtt')} --> {timestamp(b,kind=='vtt')}\n{content}")
        text=('WEBVTT\n\n' if kind=='vtt' else '')+'\n\n'.join(blocks)+'\n'
    else:raise ValueError('Formato de exportação inválido.')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as stream:stream.write(text)


def sample(project,label):
    label=canonical(project,label)
    candidates=[s for s in project['document']['segments'] if effective(project,s)==label and
        not s.get('overlap') and s['end']>s['start']]
    if not candidates:return None
    return max(candidates,key=lambda s:min(s['end']-s['start'],8))
