import unittest
from unittest.mock import patch
from app.catalog import summarize,automatic_selection,available_resolutions,validate_url
from app.playlists import playlist_summary
from app.runtime import select_entry,extraction_options,diagnostics
from app.worker import Logger,execute


def media(id='mux',height=720,video='unknown',audio='unknown',ext='mp4'):
 return {'format_id':id,'url':'https://example.org/media','height':height,'vcodec':video,'acodec':audio,'ext':ext}

def catalog(formats):return summarize({'id':'owned','title':'Owned source','formats':formats})

class Compatibility03(unittest.TestCase):
 def test_muxed_unknown_codecs_keep_resolutions_and_audio(self):
  c=catalog([media('240p',240),media('1080p',1080)])
  selected,plan=automatic_selection(c,'video','mp4',240)
  self.assertEqual(selected['height'],240);self.assertTrue(plan['expect_audio']);self.assertEqual(plan['format'],'240p')
  self.assertEqual(len(available_resolutions(c,'mp4')),2)
 def test_x_separate_mp4_audio_with_unknown_codec_is_merged(self):
  c=catalog([media('hls-audio',None,'none','unknown'),media('hls-720',720,'avc1.640020','none')])
  _,plan=automatic_selection(c,'video','mp4');self.assertEqual(plan['format'],'hls-720+hls-audio');self.assertTrue(plan['expect_audio'])
 def test_known_incompatible_codecs_stay_rejected(self):
  for codec in ('vp9','vp8'):
   with self.assertRaises(ValueError):automatic_selection(catalog([media(video=codec)]),'video','mp4')
  with self.assertRaises(ValueError):automatic_selection(catalog([media(audio='opus')]),'video','mp4')
 def test_unknown_non_mp4_stays_rejected(self):
  with self.assertRaises(ValueError):automatic_selection(catalog([media(ext='webm')]),'video','mp4')
 def test_url_routing_native_extractor(self):
  from yt_dlp.extractor import gen_extractor_classes
  classes={cls.IE_NAME:cls for cls in gen_extractor_classes()}
  self.assertTrue(classes['twitter'].suitable('https://x.com/test/status/1234567890'))
  self.assertTrue(classes['twitter'].suitable('https://twitter.com/test/status/1234567890'))
  self.assertTrue(classes['PornHub'].suitable('https://www.pornhub.com/view_video.php?viewkey=ph123456789'))
 def test_multiple_twitter_entries_preserve_source_and_locator(self):
  url='https://x.com/test/status/1234567890'
  result=playlist_summary({'_type':'playlist','extractor':'twitter','entries':[{'id':'a','title':'One','url':'https://cdn.example/one.mp4'},{'id':'b','title':'Two','url':'https://cdn.example/two.mp4'}]},url)
  self.assertEqual([i['entry_index'] for i in result['items']],[1,2]);self.assertEqual([i['url'] for i in result['items']],[url,url])
 def test_entry_resolution_validates_expected_identity(self):
  item={'id':'b','playlist_index':2,'formats':[media()]}
  self.assertEqual(select_entry({'entries':[item]},2,'b'),item)
  with self.assertRaises(ValueError):select_entry({'entries':[item]},1,'a')
 def test_recoverable_410_warning_does_not_fail_analysis(self):
  events=[]
  class Fake:
   def __init__(self,options):self.options=options
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def extract_info(self,*args,**kwargs):
    self.options['logger'].warning('m3u8: HTTP Error 410: Gone')
    return {'id':'test','formats':[media()]}
  with patch('yt_dlp.YoutubeDL',Fake),patch('app.worker.emit',side_effect=lambda e,**v:events.append(e)):
   execute({'action':'analyze','url':'https://example.org/owned'})
  self.assertIn('log',events);self.assertIn('catalog',events);self.assertNotIn('error',events)
 def test_bundled_ffmpeg_used_in_every_extraction(self):
  options=extraction_options();self.assertTrue(options['ffmpeg_location']);self.assertFalse(options['usenetrc'])
  self.assertNotIn('cookiefile',options);self.assertNotIn('cookiesfrombrowser',options);self.assertNotIn('impersonate',options)
 @unittest.skipUnless(__import__('importlib.util').util.find_spec('yt_dlp_ejs'),'r6: needs the packaged yt-dlp-ejs runtime')
 def test_native_impersonation_and_engine_targets(self):
  report=diagnostics();self.assertTrue(report['native_impersonation_configured']);self.assertGreater(len(report['impersonation_targets']),0)

if __name__=='__main__':unittest.main()
