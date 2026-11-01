import argparse
import json
import unittest
from ai_cuts.__main__ import Invalid, transcript, validate, windows, run

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.rows=transcript(json.dumps([dict(start=i*10,end=(i+1)*10,text='fala '+str(i)) for i in range(12)]))
    def cut(self,a=0,b=2):return dict(first_id=a,last_id=b,middle_id=a+1,title='História',reason='Contexto e conclusão')
    def test_json_and_srt(self):
        self.assertEqual(transcript('1\n00:00:01,500 --> 00:00:03,000\nOlá\n',True)[0]['start'],1.5)
        for start in [True,-1,float('nan')]:
            with self.assertRaises(Invalid):transcript(json.dumps([dict(start=start,end=10,text='x')]))
    def test_boundaries_and_structure(self):
        c=validate(self.cut(),self.rows,20,40)
        self.assertEqual(c['end'],30);self.assertEqual(c['structure']['middle']['text'],'fala 1')
        with self.assertRaises(Invalid):validate(self.cut(),self.rows,31,40)
        bad=self.cut();bad['middle_id']=2
        with self.assertRaises(Invalid):validate(bad,self.rows,20,40)
    def test_overlapping_speech(self):
        self.rows[3]['start']=29
        with self.assertRaises(Invalid):validate(self.cut(),self.rows,20,40)
    def test_long_windows_cover_all(self):
        rows=[dict(id=i,start=i*10,end=i*10+10,text='x'*100) for i in range(1000)]
        ws=list(windows(rows,1000,30))
        self.assertEqual(set(s['id'] for w in ws for s in w),set(range(1000)))
        self.assertTrue(all(len(json.dumps(s))<=1000 for w in ws for s in w))
        self.assertLess(len(ws),1000)
    def test_retry_and_dedup(self):
        cut=self.cut()
        class Fake:
            calls=0
            def ask(self,*_):
                self.calls+=1
                if self.calls==1:raise ValueError('bad JSON')
                return dict(suggestions=[cut,cut])
        args=argparse.Namespace(timeout=10,window_chars=10000,max_duration=40,min_duration=20,count=2,model='light')
        fake=Fake();out=run(self.rows,args,fake)
        self.assertEqual(fake.calls,2);self.assertEqual(len(out['suggestions']),1);self.assertEqual(out['status'],'partial')
    def test_bad_model_output(self):
        class Fake:
            def ask(self,*_):return dict(suggestions=[dict(first_id=999)])
        args=argparse.Namespace(timeout=10,window_chars=10000,max_duration=40,min_duration=20,count=2,model='light')
        self.assertEqual(run(self.rows,args,Fake())['suggestions'],[])
if __name__=='__main__':unittest.main()
