import argparse,json,unittest
from ai_cuts.__main__ import transcript, Invalid
from ai_cuts_experiment.__main__ import balanced_windows,continuous,rank,run,legal_spans
class ExperimentTests(unittest.TestCase):
 def setUp(self):
  self.rows=transcript(json.dumps([dict(start=i*10,end=(i+1)*10,text='Uma história com contexto desenvolvimento e resultado específico '+str(i)) for i in range(15)]))
  self.args=argparse.Namespace(timeout=10,window_chars=10000,max_duration=60,min_duration=25,count=1,model='light')
 def candidate(self,a=0,b=2,score=12):
  c=dict(first_id=a,last_id=b,middle_id=a+1,title='História',reason='Resultado');return dict(c,clip=continuous(c,self.rows,self.args),score=score)
 def test_continuity(self):
  self.rows[2]['start']=25
  with self.assertRaises(Invalid):continuous(self.candidate(),self.rows,self.args)
 def test_ranking_not_chronological(self):
  cs=[self.candidate(),self.candidate(5,7,16)]
  self.assertEqual(rank(cs,self.rows,1)[0]['start'],50)
 def test_temporal_dedup(self):
  self.assertEqual(len(rank([self.candidate(),self.candidate(1,3,13)],self.rows,3)),1)
 def test_repetition_dedup(self):
  for i in range(3):self.rows[i+5]['text']=self.rows[i]['text']
  self.assertEqual(len(rank([self.candidate(),self.candidate(5,7)],self.rows,3)),1)
 def test_window_progress_and_coverage(self):
  rows=[dict(id=i,start=i*10,end=i*10+10,text='x'*100) for i in range(1000)]
  ws=list(balanced_windows(rows,1000,1800))
  self.assertEqual({s['id'] for w in ws for s in w},set(range(1000)));self.assertLess(len(ws),400)
  self.assertTrue(all(sum(len(json.dumps(s,ensure_ascii=False)) for s in w)<=1000 for w in ws))
 def test_critic_rejects_incomplete_ending(self):
  ending=self.rows[2]['text']
  class Fake:
   n=0
   def ask(s,*_):
    s.n+=1
    if s.n==1:return dict(suggestions=[dict(first_id=0,last_id=2,middle_id=1,title='X',reason='Y')])
    return dict(context=4,development=3,closure=1,beginning_id=0,middle_id=1,end_id=2,ending_text=ending,reason='Sem resolução')
  self.assertEqual(run(self.rows,self.args,Fake())['suggestions'],[])
 def test_critic_rejects_invented_evidence(self):
  class Fake:
   n=0
   def ask(s,*_):
    s.n+=1
    if s.n==1:return dict(suggestions=[dict(first_id=0,last_id=2,middle_id=1,title='X',reason='Y')])
    return dict(context=4,development=4,closure=4,beginning_id=0,middle_id=1,end_id=999,reason='Inventado')
  self.assertEqual(run(self.rows,self.args,Fake())['suggestions'],[])
 def test_grounded_approval_preserves_contract(self):
  ending=self.rows[2]['text']
  class Fake:
   n=0
   def ask(s,*_):
    s.n+=1
    if s.n==1:return dict(suggestions=[dict(first_id=0,last_id=2,middle_id=1,title='X',reason='Y')])
    return dict(context=4,development=4,closure=4,beginning_id=0,middle_id=1,end_id=2,ending_text=ending,reason='Resultado')
  out=run(self.rows,self.args,Fake());self.assertEqual(len(out['suggestions']),1)
  self.assertEqual(set(out),{'schema_version','model','suggestions','warnings','status'})
  self.assertIsNone(out['suggestions'][0]['confidence'])
 def test_false_ending_quote_is_rejected(self):
  class Fake:
   n=0
   def ask(s,*_):
    s.n+=1
    if s.n==1:return dict(suggestions=[dict(first_id=0,last_id=2,middle_id=1,title='X',reason='Y')])
    return dict(context=4,development=4,closure=4,beginning_id=0,middle_id=1,end_id=2,ending_text='Fala inventada',reason='Resultado')
  self.assertEqual(run(self.rows,self.args,Fake())['suggestions'],[])
 def test_legal_spans_durations(self):
  allowed=legal_spans(self.rows,self.rows,self.args)
  self.assertIn(2,allowed['0']);self.assertNotIn(1,allowed['0']);self.assertNotIn(8,allowed['0'])
if __name__=='__main__':unittest.main()
