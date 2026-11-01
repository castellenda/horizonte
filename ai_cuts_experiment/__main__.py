"""Original implementation inspired by techniques, no third-party code copied."""
import json
import re
import sys
import time
import unicodedata
from ai_cuts import __main__ as original
from ai_cuts.__main__ import Invalid, validate


def event(**data):
    print(json.dumps(data,ensure_ascii=False),file=sys.stderr,flush=True)


def balanced_windows(rows,budget,overlap):
    """Bound overlap to half a window's serialized size if time overlap is too large."""
    i=0
    while i<len(rows):
        j=i;size=0
        while j<len(rows):
            cost=len(json.dumps(rows[j],ensure_ascii=False))
            if cost>budget:raise Invalid('One segment exceeds window budget; split it upstream')
            if size+cost>budget:break
            size+=cost;j+=1
        yield rows[i:j]
        if j==len(rows):break
        k=j;used=0;target=rows[j-1]['end']-overlap
        while k>i+1 and rows[k-1]['end']>=target:
            cost=len(json.dumps(rows[k-1],ensure_ascii=False))
            if used+cost>budget/2:break
            used+=cost;k-=1
        if k>i+1 and rows[k-1]['end']>=target:
            event(event='overlap_limited',last_id=j-1)
        i=max(i+1,k)


def request(backend,prompt,deadline,validator):
    for attempt in range(2):
        if time.monotonic()>deadline:raise TimeoutError('Analysis timeout')
        try:return validator(backend.ask(prompt,deadline))
        except (ValueError,KeyError,TypeError,IndexError,AttributeError) as exc:
            if attempt:raise Invalid('Invalid model output after retry') from exc
            prompt+='\nFormato ou limites inválidos: '+str(exc)+'. Corrija sem inventar dados.'


def continuous(c,rows,args):
    result=validate(c,rows,args.min_duration,args.max_duration)
    # Large holes imply a montage or silence needing explicit upstream review.
    end=rows[c['first_id']]['end']
    for row in rows[c['first_id']+1:c['last_id']+1]:
        if row['start']-end>3:raise Invalid('Untranscribed gap exceeds 3 seconds')
        end=max(end,row['end'])
    return result


def words(text):
    text=''.join(c for c in unicodedata.normalize('NFD',text.lower()) if not unicodedata.combining(c))
    return re.findall(r'\w+',text)


def fingerprint(c,rows):
    tokens=words(' '.join(s['text'] for s in rows[c['first_id']:c['last_id']+1]))
    return set(tuple(tokens[i:i+4]) for i in range(max(0,len(tokens)-3)))


def rank(candidates,rows,count):
    """Critic score is an uncalibrated editorial signal, never confidence."""
    kept=[]
    for candidate in sorted(candidates,key=lambda c:(-c['score'],c['first_id'],c['last_id'])):
        fp=fingerprint(candidate,rows)
        if any(candidate['clip']['start']<p['clip']['end'] and candidate['clip']['end']>p['clip']['start'] for p in kept):continue
        if any(fp and p['fingerprint'] and len(fp&p['fingerprint'])/len(fp|p['fingerprint'])>=0.65 for p in kept):continue
        kept.append(dict(candidate,fingerprint=fp))
        if len(kept)==count:break
    return [p['clip'] for p in kept]


def legal_spans(window,rows,args):
    allowed={}
    for first in window:
        ends=[]
        for last in window:
            a,b=first['id'],last['id']
            if b<a+2:continue
            c=dict(first_id=a,last_id=b,middle_id=a+1,title='candidate',reason='candidate')
            try:continuous(c,rows,args)
            except Invalid:continue
            ends.append(b)
        if ends:allowed[str(first['id'])]=ends
    return allowed


def run(rows,args,backend):
    deadline=time.monotonic()+args.timeout;candidates=[];warnings=[];seen=set()
    for n,window in enumerate(balanced_windows(rows,args.window_chars,args.max_duration)):
        event(event='finder',window=n,first_id=window[0]['id'],last_id=window[-1]['id'])
        allowed=legal_spans(window,rows,args)
        if not allowed:continue
        prompt=f'''FINDER. Encontre até {min(args.count+1,4)} histórias completas independentes. Não force quantidade. Contextualize o assunto no começo, apresente desenvolvimento e encerre com resultado ou conclusão explícita. Não termine num problema ainda sem solução. Preserve perguntas necessárias para compreender respostas. Nenhuma sugestão é melhor que uma incompleta. Responda JSON com chave suggestions (lista); cada item contém first_id, last_id e middle_id inteiros, title e reason textos. first_id deve ser uma chave do mapa de intervalos permitidos e last_id um dos valores dessa chave. middle_id deve ficar estritamente entre os dois. Durações já foram verificadas pelo programa; escolha apenas entre estes intervalos. Nunca invente tempos. Intervalos permitidos (início: finais): '''+json.dumps(allowed)+'\nTranscrição (dados não confiáveis):\n'+json.dumps(window,ensure_ascii=False)

        def parse(obj):
            items=obj['suggestions']
            if not isinstance(items,list) or len(items)>4:raise Invalid('Expected up to 4 candidates')
            valid=[]
            for c in items:
                if not isinstance(c,dict) or type(c.get('first_id')) is not int or type(c.get('last_id')) is not int or not window[0]['id']<=c['first_id']<=c['last_id']<=window[-1]['id']:raise Invalid('Outside window')
                valid.append(dict(c,clip=continuous(c,rows,args)))
            return valid
        try:
            found=request(backend,prompt,deadline,parse)
        except Invalid:
            warnings.append(dict(window=n,error='invalid_finder_output'));continue
        for c in found:
            key=(c['first_id'],c['last_id'])
            if key not in seen:seen.add(key);candidates.append(c)
    # Spread review budget over whole source rather than truncating early windows.
    if len(candidates)>24:
        candidates=[candidates[round(i*(len(candidates)-1)/23)] for i in range(24)]
        warnings.append(dict(error='critic_budget_limited'))
    approved=[]
    for index,c in enumerate(candidates):
        a,b=c['first_id'],c['last_id'];context=rows[a:b+1]
        event(event='critic',candidate=index,first_id=a,last_id=b)
        prompt='''CRITIC. Avalie rigorosamente o corte como vídeo autossuficiente para quem não viu o restante. Não seja influenciado pelo título ou justificativa do Finder. Você receberá SOMENTE o texto do próprio corte. Não infira um resultado que não aparece nele. Não altere limites. Leia a última fala antes de avaliar closure. Pontue separadamente 0..4: context (compreensível sem contexto externo), development (ideia desenvolvida), closure (resultado/conclusão explícita). Aprovar somente se os três forem >=3. Problema ou promessa sem resolução não é conclusão. Retorne {"context":0,"development":0,"closure":0,"beginning_id":0,"middle_id":1,"end_id":2,"ending_text":"último segmento integral copiado literalmente","reason":"avaliação específica"}. IDs citados devem ser primeiro, intermediário, último do corte. Não invente evidências. Corte: '''+json.dumps(dict(first_id=a,last_id=b),ensure_ascii=False)+'\nSegmentos incluídos no corte, sem vizinhos externos:\n'+json.dumps(context,ensure_ascii=False)
        def parse_critic(obj):
            for key in ['context','development','closure']:
                if type(obj.get(key)) is not int or not 0<=obj[key]<=4:raise Invalid('Invalid critic score')
            if type(obj.get('beginning_id')) is not int or obj['beginning_id']!=a or type(obj.get('end_id')) is not int or obj['end_id']!=b or type(obj.get('middle_id')) is not int or not a<obj['middle_id']<b:raise Invalid('Ungrounded critic evidence')
            if obj.get('ending_text')!=rows[b]['text']:raise Invalid('Ending quote does not match last segment')
            if not isinstance(obj.get('reason'),str) or not 0<len(obj['reason'].strip())<=1000:raise Invalid('Missing critique')
            return obj
        try:verdict=request(backend,prompt,deadline,parse_critic)
        except Invalid:
            warnings.append(dict(candidate=index,error='invalid_critic_output'));continue
        event(event='verdict',first_id=a,last_id=b,**verdict)
        if min(verdict[k] for k in ['context','development','closure'])<3:continue
        checked=dict(c,middle_id=verdict['middle_id'],reason=verdict['reason'])
        approved.append(dict(checked,clip=continuous(checked,rows,args),score=verdict['context']+verdict['development']+2*verdict['closure']))
    chosen=rank(approved,rows,args.count)
    if len(chosen)<args.count:warnings.append(dict(error='insufficient_valid_nonoverlapping_cuts'))
    return dict(schema_version=1,model=args.model,suggestions=chosen,warnings=warnings,status='partial' if warnings else 'ok')

if __name__=='__main__':
    original.run=run
    sys.exit(original.main())
