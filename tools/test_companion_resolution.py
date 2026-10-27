import copy,json,time,uuid,unittest
from types import SimpleNamespace as NS
from companion.protocol import validate
from app.companion_bridge import CompanionServer
from app.playlists import select_playlist_format
class ResolutionTests(unittest.TestCase):
 def request(self,**fields):return dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command='enqueue',url='https://www.youtube.com/watch?v=abcdefghijk',format='mp4',download_type='video',**fields)
 def test_protocol_choices_and_legacy_omission(self):
  for height in (None,2160,1440,1080,720,480,360):self.assertEqual(validate(self.request(height=height))['height'],height)
  self.assertNotIn('height',validate(self.request()))
 def test_invalid_caps_rejected(self):
  for height in (True,False,0,-1,144,240,4320,1080.0,'1080',{},[]):
   with self.subTest(height=height),self.assertRaises(ValueError):validate(self.request(height=height))
 def test_transcription_has_no_resolution_field(self):
  request=self.request(height=1080);request.update(command='transcribe',speakers=False,timecodes=False)
  for key in ('format','download_type'):request.pop(key)
  with self.assertRaises(ValueError):validate(request)
 def dispatch(self,request):
  jobs=[]
  model=NS(items=[],external_receipts={})
  def add(urls,job,**kwargs):jobs.append(copy.deepcopy(job));return ['a'*32]
  queue=NS(model=model,user_paused=False,policy=lambda:dict(action='queued_download',kind='video',container='mp4',height=720,destination='test-only'),add=add)
  window=NS(download_queue=queue,isVisible=lambda:True,store=NS(get=lambda key,default=None:'0' if key=='companion_auto_start' else default))
  result=CompanionServer.handle(NS(window=window),validate(request));self.assertTrue(result['ok'],result);return jobs[0]
 def test_each_scope_persists_all_caps_using_existing_policy(self):
  for scope,url in [('video','https://www.youtube.com/watch?v=abcdefghijk'),('playlist','https://www.youtube.com/playlist?list=PL123'),('mix','https://www.youtube.com/watch?v=abcdefghijk&list=RDabcdefghijk')]:
   for height in (None,2160,1440,1080,720,480,360):
    request=self.request(height=height);request.update(url=url,download_type=scope)
    if scope=='mix':request['mix_limit']=10
    with self.subTest(scope=scope,height=height):self.assertEqual(self.dispatch(request)['height'],height)
 def test_audio_ignores_video_cap_and_legacy_retains_main_default(self):
  for format in ('mp3','m4a'):
   request=self.request(height=1080);request['format']=format;job=self.dispatch(request);self.assertEqual(job['kind'],'audio');self.assertIsNone(job['height'])
  self.assertEqual(self.dispatch(self.request())['height'],720)
if __name__=='__main__':unittest.main()
