import copy,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from app.partial_download import *
from app.download_queue import DownloadQueue

class PartialTasks(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
  self.url='https://www.youtube.com/watch?v=owned'
  self.job=dict(action='download',url=self.url,destination=str(self.root/'out'),kind='video',container='mp4',height=1080,
    clip=create(self.url,'owned',100,'00:05','00:10'))
 def tearDown(self):self.temp.cleanup()
 def test_timestamp_and_limits(self):
  self.assertEqual(seconds('01:02:03'),3723);self.assertEqual(seconds('60:00'),3600)
  for s in ('1:2','00:60','01:60:00','-1:00','abc'):
   with self.assertRaises(ValueError):seconds(s)
  for start,end,d in ((5,5,100),(6,5,100),(-1,5,100),(1,101,100),(1,5,None),(1,5,float('inf'))):
   c=dict(self.job['clip'],start=start,end=end,source_duration=d)
   with self.assertRaises(ValueError):validate(c)
 def test_same_video_same_range_unique_queue(self):
  q=DownloadQueue(self.root/'queue.json');ids=q.add([self.url,self.url],self.job)
  self.assertNotEqual(ids[0],ids[1]);clips=[q.get(i)['job']['clip'] for i in ids]
  self.assertNotEqual(clips[0]['task_id'],clips[1]['task_id'])
  self.assertEqual(clips[0]['video_id'],clips[1]['video_id'])
 def test_resume_persists_identity_preferences(self):
  q=DownloadQueue(self.root/'queue.json');i=q.add([self.url],self.job)[0];old=copy.deepcopy(q.get(i)['job'])
  q.begin();q=DownloadQueue(q.path);self.assertEqual(q.get(i)['status'],'pending');self.assertEqual(q.get(i)['job'],old)
  q.update(i,status='cancelled');q.retry(i);self.assertEqual(q.get(i)['job'],old)
 def test_new_completed_repeat_identity(self):
  self.assertNotEqual(repeat(self.job)['clip']['task_id'],self.job['clip']['task_id'])
  self.assertEqual(repeat(self.job)['clip']['start'],5)
 def test_cleanup_individual_cancel(self):
  other=repeat(self.job)
  with Workspace(other,self.root) as b:
   (b.path/'keep').write_text('other')
   w=Workspace(self.job,self.root);w.__enter__();(w.path/'part').write_text('own');w.lock.unlink()
   cleanup_cancelled(self.job,self.root)
   self.assertFalse(w.path.exists());self.assertTrue((b.path/'keep').exists())
 def test_lock_and_foreign_preferences(self):
  with Workspace(self.job,self.root) as a:
   with self.assertRaises(ValueError):Workspace(self.job,self.root).__enter__()
  changed=copy.deepcopy(self.job);changed['container']='mkv'
  with self.assertRaises(ValueError):Workspace(changed,self.root).__enter__()
 def test_cleanup_on_failure_and_resume(self):
  with self.assertRaises(RuntimeError):
   with Workspace(self.job,self.root) as a:
    (a.path/'part').write_text('partial');raise RuntimeError('owned failure')
  self.assertFalse(a.path.exists())
  with Workspace(self.job,self.root) as b:self.assertEqual(a.path,b.path)
 def test_foreign_directory_preserved(self):
  a=Workspace(self.job,self.root);a.path.mkdir();(a.path/'personal').write_text('keep')
  with self.assertRaises(ValueError):a.__enter__()
  self.assertTrue((a.path/'personal').exists())
 def test_publish_collision_never_overwrites(self):
  with Workspace(self.job,self.root) as a:
   f=a.path/'owned.mp4';f.write_text('new');out=Path(a.publish(f));self.assertEqual(out.read_text(),'new')
   self.assertEqual(a.publish(f),str(out))  # A verified receipt makes crash recovery idempotent.
   out.write_text('personal modification')
   with self.assertRaises(ValueError):a.publish(f)
   self.assertEqual(out.read_text(),'personal modification')
 def test_symlink_preserves_external(self):
  external=self.root/'external';external.mkdir();(external/'keep').write_text('keep')
  a=Workspace(self.job,self.root);a.path.symlink_to(external,target_is_directory=True)
  with self.assertRaises(ValueError):a.__enter__()
  self.assertTrue((external/'keep').exists())
 def test_legacy_queue_unchanged(self):
  job=dict(self.job);job.pop('clip');q=DownloadQueue(self.root/'q.json');i=q.add([self.url],job)[0]
  self.assertNotIn('clip',q.get(i)['job'])
 def test_measured_interval_validation(self):
  result={'duration':'5.02','start_delta_seconds':.02};verify_interval(result,self.job['clip'])
  self.assertAlmostEqual(result['duration_error_seconds'],.02)
  with self.assertRaises(ValueError):verify_interval({'duration':100},self.job['clip'])

 def test_output_collision_without_receipt(self):
  with Workspace(self.job,self.root) as a:
   f=a.path/'owned.mp4';f.write_text('new');dest=self.root/'out';dest.mkdir();(dest/f.name).write_text('personal')
   with self.assertRaises(FileExistsError):a.publish(f)
   self.assertEqual((dest/f.name).read_text(),'personal')
 def test_duplicate_persistent_clip_rejected(self):
  q=DownloadQueue(self.root/'q.json');ids=q.add([self.url,self.url],self.job)
  state=json.loads(q.path.read_text());state['items'][1]['job']['clip']=state['items'][0]['job']['clip'];q.path.write_text(json.dumps(state))
  with self.assertRaises(ValueError):DownloadQueue(q.path)
 def test_legacy_history_additive_migration(self):
  import sqlite3
  from app.storage import Store
  with patch.dict(os.environ,{'DOWNLOADER_DATA':str(self.root)}):
   store=Store();store.set('keep','yes');self.assertIn('partial_json',{r[1] for r in store.db.execute('PRAGMA table_info(history)')})
   file=self.root/'verified.mp4';file.write_text('owned')
   metadata=dict(source_url=self.url,content_type='video',partial=snapshot(self.job))
   i=store.record_verified('own', 'Owned',str(file),{'decoded_without_errors':True,'video':['h264']},metadata)
   record=store.history_item(i);self.assertEqual(json.loads(record['partial_json'])['clip'],self.job['clip'])
   store.db.close();store=Store();self.assertEqual(store.get('keep'),'yes');store.db.close()
 def test_guard_blocks_whole_download_fallback_and_changed_video(self):
  from yt_dlp import YoutubeDL
  from app.partial_download import configure
  with YoutubeDL({'quiet':True}) as y:
   configure(y,self.job);guard=y._pps['before_dl'][0]
   for info in ({'id':'other','duration':100},{'id':'owned','duration':100,'section_start':0,'section_end':100}):
    with self.assertRaises(ValueError):guard.run(info)
   info=dict(id='owned',duration=100,section_start=5,section_end=10)
   with patch('yt_dlp.downloader.get_suitable_downloader',return_value=None):
    # The guard captures the imported function; unsupported protocols still must fail closed.
    with self.assertRaises((ValueError,KeyError)):guard.run(info)
 def test_cross_volume_publish_is_atomic(self):
  import errno
  real=os.link;calls=[]
  def link(a,b):
   calls.append((a,b))
   if len(calls)==1:raise OSError(errno.EXDEV,'test-owned cross volume')
   return real(a,b)
  with Workspace(self.job,self.root) as w:
   source=w.path/'owned.mp4';source.write_text('verified')
   with patch('os.link',side_effect=link):target=Path(w.publish(source))
   self.assertEqual(target.read_text(),'verified');self.assertEqual(len(calls),2)
   self.assertFalse((target.parent/('.horizon-'+w.identity+'.pending')).exists())
 def test_cross_volume_existing_target_preserved(self):
  import errno
  real=os.link;calls=[]
  def link(a,b):
   calls.append((a,b))
   if len(calls)==1:raise OSError(errno.EXDEV,'test-owned cross volume')
   return real(a,b)
  with Workspace(self.job,self.root) as w:
   source=w.path/'owned.mp4';source.write_text('verified');dest=self.root/'out';dest.mkdir();(dest/source.name).write_text('personal')
   with patch('os.link',side_effect=link):
    with self.assertRaises(FileExistsError):w.publish(source)
   self.assertEqual((dest/source.name).read_text(),'personal')
   self.assertFalse((dest/('.horizon-'+w.identity+'.pending')).exists())
