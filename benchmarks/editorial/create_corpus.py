import json
from pathlib import Path
root=Path(__file__).parent/'corpus';root.mkdir(exist_ok=True)
original=Path('checkpoints/ai-cuts-v1/synthetic.json')
rows=json.loads(original.read_text());(root/'short.json').write_text(json.dumps(rows,ensure_ascii=False))
# Authored fixtures, not real interviews. IDs and complete narrative arcs fixed BEFORE inference.
stories=[
 ['Como uma padaria conseguiu reduzir o desperdício sem perder vendas? A dona Ana começou medindo as sobras.',
  'Ela descobriu que produzia a mesma quantidade de pão todos os dias, embora nas segundas a procura fosse menor.',
  'Ana registrou a venda por horário durante duas semanas e fez uma fornada menor nos dias de baixa procura.',
  'No primeiro teste faltou pão no fim da tarde. Ela corrigiu o plano mantendo massa pronta para uma fornada extra.',
  'Depois de um mês, as sobras caíram pela metade e as vendas se mantiveram. A lição foi medir a procura antes de aumentar a produção.'],
 ['Por que minha primeira horta morreu? Eu regava todos os dias sem conferir se a terra ainda estava úmida.',
  'As folhas amarelaram e achei que faltava água. Coloquei mais água e as raízes acabaram apodrecendo.',
  'Uma vizinha sugeriu conferir a terra com o dedo e abrir furos de drenagem nos vasos antes de replantar.',
  'Na nova tentativa só reguei quando a camada superficial estava seca. Também deixei os vasos em local com luz pela manhã.',
  'As plantas cresceram e colhi a primeira alface. Aprendi que observar o solo funciona melhor do que seguir uma rega automática.'],
 ['Como a biblioteca do bairro voltou a receber visitantes? A equipe começou ouvindo os moradores que nunca entravam ali.',
  'Muitos trabalhavam no horário de abertura e não conseguiam devolver livros. O problema era acesso, e não falta de interesse.',
  'A biblioteca testou uma noite aberta por semana e instalou uma caixa segura para devoluções fora do expediente.',
  'Após três meses, os empréstimos cresceram e os atrasos diminuíram. A equipe manteve o horário porque a demanda permaneceu.',
  'O resultado mostrou que adaptar o serviço à rotina dos moradores foi mais útil do que apenas comprar mais livros.']]
incomplete=['Foi exatamente aquilo que aconteceu, como eu disse antes. Sem conhecer aquele caso, não dá para entender a decisão.',
 'A consequência foi enorme e todo mundo ficou surpreso. Mas primeiro eu preciso explicar quem estava envolvido.',
 'Na próxima parte vou contar o que resolvemos fazer. Agora vamos ao intervalo antes de revelar o resultado.']
interview=[]
for text in stories[0]+incomplete+stories[1]+stories[0]:
 i=len(interview);interview.append(dict(start=i*20,end=(i+1)*20,text=text))
(root/'interview_synthetic.json').write_text(json.dumps(interview,ensure_ascii=False))
# 30min of timestamped synthetic speech, repeated complete stories and explicit incomplete transitions.
long=[];arcs=[];bad=[]
for block in range(10):
 start=len(long);story=stories[block%3]
 for text in story:
  i=len(long);long.append(dict(start=i*30,end=(i+1)*30,text=text))
 arcs.append([start,start+4])
 for text in incomplete[:1]:
  i=len(long);bad.append(i);long.append(dict(start=i*30,end=(i+1)*30,text=text))
(root/'long_synthetic.json').write_text(json.dumps(long,ensure_ascii=False))
# Long uses max 160 to fit a full 150s narrative; short/interview max130.
truth={'short':dict(complete_arcs=[[0,6]],incomplete_ids=[],min_duration=25,max_duration=130,count=1,window_chars=4000),
'interview_synthetic':dict(complete_arcs=[[0,4],[8,12],[13,17]],incomplete_ids=[5,6,7],min_duration=25,max_duration=130,count=2,window_chars=4000),
'long_synthetic':dict(complete_arcs=arcs,incomplete_ids=bad,min_duration=25,max_duration=160,count=3,window_chars=4000)}
(root/'annotations.json').write_text(json.dumps(dict(provisional=True,source='Authored synthetic fixtures, narrative arc IDs specified before inference; not blind human ratings',cases=truth),ensure_ascii=False,indent=2))
