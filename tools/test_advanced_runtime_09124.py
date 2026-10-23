import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from app import advanced_runtime as runtime

class RuntimeTests(unittest.TestCase):
 def fixture(self,root,standalone=True):
  marker={'runtime_root':'installed-ai'} if standalone else {'workspace':str(root/'legacy')}
  (root/'advanced-runtime.json').write_text(json.dumps(marker),encoding='utf-8')
  home=root/('installed-ai' if standalone else 'legacy')
  for file in ['advanced-python/python.exe','asr-python/python.exe','app/advanced_engine.py',
    'data/diarization-095/env/Scripts/python.exe','.venv/Scripts/python.exe',
    'models/whisper-turbo/model.bin','data/diarization-095/models/alignment/pytorch_model.bin',
    'data/diarization-095/models/alignment/config.json','data/diarization-095/models/community-1/config.yaml',
    'data/diarization-095/models/community-1/segmentation/pytorch_model.bin',
    'data/diarization-095/models/community-1/embedding/pytorch_model.bin',
    'data/diarization-095/models/community-1/plda/plda.npz']:
   p=home/file;p.parent.mkdir(parents=True,exist_ok=True);p.touch()
  return home
 def test_relative_installation_and_relocation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);home=self.fixture(root)
   with patch.object(runtime,'root',return_value=root),patch.object(runtime.sys,'frozen',True,create=True):
    settings=runtime.configuration();self.assertEqual(settings['workspace'],str(home.resolve()))
    self.assertEqual(settings['python'],str((home/'advanced-python/python.exe').resolve()))
   moved=root/'mudança instalação';moved.mkdir()
   (root/'advanced-runtime.json').rename(moved/'advanced-runtime.json');home.rename(moved/home.name)
   with patch.object(runtime,'root',return_value=moved),patch.object(runtime.sys,'frozen',True,create=True):
    self.assertEqual(runtime.configuration()['workspace'],str((moved/home.name).resolve()))
 def test_legacy_marker(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);home=self.fixture(root,False)
   with patch.object(runtime,'root',return_value=root),patch.object(runtime.sys,'frozen',True,create=True):
    self.assertEqual(runtime.configuration()['python'],str((home/'data/diarization-095/env/Scripts/python.exe').resolve()))
 def test_incomplete_package_fails_with_missing_path(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);home=self.fixture(root);(home/'models/whisper-turbo/model.bin').unlink()
   with patch.object(runtime,'root',return_value=root),patch.object(runtime.sys,'frozen',True,create=True):
    with self.assertRaisesRegex(ValueError,'model.bin'):runtime.configuration()

if __name__=='__main__':unittest.main()
