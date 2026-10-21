import unittest,uuid
from unittest.mock import patch,MagicMock
from test_companion_queue import CompanionQueue,request
from companion.protocol import validate
from app.playlists import playlist_summary
from app import worker

class ContextDownloads(unittest.TestCase):
    setUpClass=CompanionQueue.__dict__['setUpClass']
    setUp=CompanionQueue.setUp
    tearDown=CompanionQueue.tearDown
    def send(self,**values):
        return self.bridge.handle(validate(dict(request(identity=uuid.uuid4().hex),**values)))
    def test_four_formats_are_snapshotted_without_mutating_preferences(self):
        original=(self.w.kind.currentData(),self.w.container.currentData())
        for fmt in ('mp4','mkv','mp3','m4a'):
            r=self.send(format=fmt,download_type='video');self.assertTrue(r['ok'])
            job=self.w.download_queue.model.get(r['task_ids'][0])['job']
            self.assertEqual(job['container'],fmt);self.assertEqual(job['kind'],'audio' if fmt in ('mp3','m4a') else 'video')
        self.assertEqual(original,(self.w.kind.currentData(),self.w.container.currentData()))
        self.assertEqual(self.w.download_queue.model.items[0]['job']['container'],'mp4')
    def test_mix_limit_persisted_and_passed_to_existing_analysis_worker(self):
        q=self.w.download_queue
        for limit in (10,20,50,100):
            r=self.send(url='https://www.youtube.com/watch?v=abcdefghijk&list=RDabcdefghijk',format='m4a',download_type='mix',mix_limit=limit)
            job=q.model.get(r['task_ids'][0])['job'];self.assertEqual(job['mix_limit'],limit);self.assertEqual(job['scope'],'mix')
        q.model.update(q.model.items[0]['id'],companion_hold=False);q.auto_run=True;q.user_paused=False
        with patch.object(self.w,'start_job') as start:q.kick()
        self.assertEqual(start.call_args.args[0]['mix_limit'],10);self.assertEqual(start.call_args.args[0]['scope'],'mix')
    def test_invalid_new_fields_rejected_and_legacy_request_supported(self):
        for fields in ({'format':'exe'},{'download_type':'mix','mix_limit':1000},{'mix_limit':20},{'download_type':'mix','mix_limit':True}):
            with self.assertRaises(ValueError):validate(dict(request(),**fields))
        self.assertTrue(self.send()['ok'])
        for cmd in ('ping','transcribe'):
            with self.assertRaises(ValueError):validate(dict(v=1,id='a'*32,created=__import__('time').time().__int__(),command=cmd,format='mp3'))
    def test_request_identity_cannot_be_reused_for_different_format(self):
        r=dict(request(),format='mp4',download_type='video');self.bridge.handle(validate(r))
        with self.assertRaisesRegex(ValueError,'REQUEST_CONFLICT'):self.bridge.handle(validate(dict(r,format='mp3')))
    def test_ordinary_playlist_has_no_numeric_limit(self):
        r=self.send(url='https://www.youtube.com/playlist?list=PL123',format='mkv',download_type='playlist')
        job=self.w.download_queue.model.get(r['task_ids'][0])['job'];self.assertEqual(job['scope'],'playlist');self.assertNotIn('mix_limit',job)

class BoundedMix(unittest.TestCase):
    def entries(self,n):
        return ({'id':str(i),'url':'https://example.invalid/'+str(i),'title':str(i)} for i in range(n))
    def test_limits_stop_lazy_enumeration(self):
        for limit in (10,20,50,100):
            seen=[]
            def endless():
                i=0
                while True:
                    seen.append(i);yield {'id':str(i),'url':'https://example.invalid/'+str(i)};i+=1
            p=playlist_summary({'entries':endless()},'https://example.invalid/list',limit=limit)
            self.assertEqual(len(p['items']),limit);self.assertEqual(len(seen),limit)
    def test_cycle_stops_without_duplicate_downloads(self):
        entries=list(self.entries(3));p=playlist_summary({'entries':iter(entries+entries*100)},'https://example.invalid/list',limit=20)
        self.assertEqual(len(p['items']),3)
    def test_unavailable_and_fewer_items_are_preserved(self):
        entries=list(self.entries(4));entries[1]['availability']='private'
        p=playlist_summary({'entries':entries},'https://example.invalid/list',limit=20)
        self.assertEqual(len(p['items']),4);self.assertFalse(p['items'][1]['available'])
    def test_extractor_options_and_enumeration_share_limit(self):
        for limit in (10,20,50,100):
            ydl=MagicMock();ydl.__enter__.return_value=ydl;ydl.extract_info.return_value={'_type':'playlist','entries':self.entries(150),'title':'Controlled Mix'}
            events=[]
            with patch('yt_dlp.YoutubeDL',return_value=ydl) as factory,patch('app.worker.emit',side_effect=lambda event,**v:events.append((event,v))):
                worker.execute({'action':'analyze','url':'https://www.youtube.com/watch?v=abcdefghijk&list=RDabcdefghijk','scope':'mix','mix_limit':limit})
            options=factory.call_args.args[0];self.assertEqual(options['playlistend'],limit);self.assertEqual(options['playlist_items'],f'1:{limit}')
            self.assertEqual(len(next(v['playlist']['items'] for e,v in events if e=='playlist')),limit)
    def test_failed_or_empty_enumeration_returns_no_fake_playlist(self):
        with self.assertRaises(ValueError):playlist_summary({'entries':[]},'https://example.invalid/list',limit=20)
        def broken():raise RuntimeError('controlled enumeration error');yield
        with self.assertRaises(RuntimeError):playlist_summary({'entries':broken()},'https://example.invalid/list',limit=20)
