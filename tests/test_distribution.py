"""Distribution path regressions: no data or default downloads in installation."""
import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
from app import paths

class DistributionPaths(unittest.TestCase):
 def test_known_downloads_uses_windows_shell(self):
  if os.name!='nt': self.skipTest('Windows only')
  location=paths.known_folder('downloads')
  self.assertTrue(location.is_absolute())
  self.assertNotEqual(location,paths.root())
 def test_frozen_defaults_use_user_folders(self):
  with patch.object(sys,'frozen',True,create=True), patch.object(paths,'known_folder',side_effect=lambda n: Path('C:/Users/test')/n):
   self.assertEqual(paths.default_download_dir(),Path('C:/Users/test/downloads/Horizonte Downloader'))
 def test_data_override_still_isolates_tests(self):
  target=paths.root()/'data'/'distribution-test-state'
  with patch.dict(os.environ,{'DOWNLOADER_DATA':str(target)}),patch.object(sys,'frozen',True,create=True):
   self.assertEqual(paths.data_dir(),target)
 def test_frozen_data_never_uses_installation(self):
  target=paths.root()/'data'/'distribution-known-folder'
  with patch.dict(os.environ,{},clear=True),patch.object(sys,'frozen',True,create=True),patch.object(paths,'known_folder',return_value=target):
            from app.version import WINDOWS_DATA_NAMESPACE   # 18/12: Windows 1.0.6.1 keeps its own folder (RC6 used 'Horizonte Downloader 0.9')
            expected=target/WINDOWS_DATA_NAMESPACE if os.name=='nt' else target/'Horizonte Downloader 0.9'
            if sys.platform!='darwin': self.assertEqual(paths.data_dir(),expected)
 def test_icon_is_bundled(self):
  self.assertTrue(paths.app_icon().is_file())

if __name__=='__main__': unittest.main()
