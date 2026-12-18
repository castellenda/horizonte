"""Installer identity, own-registration removal and local activation guidance."""
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch,MagicMock
import sys
WINDOWS=sys.platform=='win32'  # r6: the installer registers through winreg (Windows only)
if WINDOWS:
    import winreg
    from companion.install import register,PREFIXES
from companion.identity import EXTENSION_ID
from companion.protocol import HOST_NAME

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(WINDOWS,'Windows installer only (winreg)')
class Installer093(unittest.TestCase):
    def test_extension_key_preserves_identity(self):
        manifest=json.loads((ROOT/'companion/extension/manifest.json').read_text(encoding='utf-8'))
        digest=hashlib.sha256(base64.b64decode(manifest['key'])).hexdigest()[:32]
        self.assertEqual(''.join(chr(97+int(n,16)) for n in digest),EXTENSION_ID)
        self.assertRegex(manifest['version'],r'^\d+\.\d+\.\d+(?:\.\d+)?$')
        self.assertIn(f"setWindowTitle('Horizonte Downloader {manifest['version']} — candidata de teste')",(ROOT/'app/ui.py').read_text(encoding='utf-8'))

    def test_registers_exact_installed_host_and_origin_in_both_views(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary);(base/'HorizonteCompanionHost.exe').touch()
            with patch('companion.install.winreg.CreateKeyEx') as create,patch('companion.install.winreg.SetValueEx') as write:
                register(base)
            self.assertEqual(create.call_count,6);self.assertEqual(write.call_count,6)
            self.assertEqual({call.args[3] for call in create.call_args_list},{winreg.KEY_WRITE|winreg.KEY_WOW64_32KEY,winreg.KEY_WRITE|winreg.KEY_WOW64_64KEY})
            manifest=json.loads((base/(HOST_NAME+'.json')).read_text(encoding='utf-8'))
            self.assertEqual(manifest['path'],str(base/'HorizonteCompanionHost.exe'))
            self.assertEqual(manifest['allowed_origins'],['chrome-extension://'+EXTENSION_ID+'/'])
            self.assertEqual(len(PREFIXES),3)

    def test_uninstall_preserves_another_installations_registration(self):
        with tempfile.TemporaryDirectory() as temporary,patch('companion.install.winreg.OpenKey'),patch('companion.install.winreg.QueryValueEx',return_value=(str(Path(temporary)/'other.json'),winreg.REG_SZ)),patch('companion.install.winreg.DeleteKeyEx') as delete:
            register(temporary,remove=True)
            delete.assert_not_called()

    def test_uninstall_removes_only_matching_manifest(self):
        with tempfile.TemporaryDirectory() as temporary,patch('companion.install.winreg.OpenKey'),patch('companion.install.winreg.QueryValueEx',return_value=(str(Path(temporary)/(HOST_NAME+'.json')),winreg.REG_SZ)),patch('companion.install.winreg.DeleteKeyEx') as delete:
            register(temporary,remove=True)
            self.assertEqual(delete.call_count,6)

    def test_assistant_localizes_guidance_and_reports_missing_host(self):
        from PySide6.QtWidgets import QApplication,QWidget
        from app.companion_assistant import CompanionAssistant,STRINGS
        app=QApplication.instance() or QApplication([])
        for language in ('pt_BR','en','es','de'):
            self.assertEqual(len(STRINGS[language]),11)
            with tempfile.TemporaryDirectory() as temporary,patch('app.companion_assistant.root',return_value=Path(temporary)),patch('app.companion_assistant.locale',return_value=language):
                parent=QWidget();dialog=CompanionAssistant(parent)
                self.assertEqual(dialog.status.text(),STRINGS[language][9])
                dialog.close();parent.close()

    def test_setup_never_kills_processes_or_deletes_user_data(self):
        source=(ROOT/'installer/HorizonteDownloader-0.9.3.iss').read_text(encoding='utf-8')
        self.assertIn('PrivilegesRequired=lowest',source)
        self.assertIn('CloseApplications=no',source)
        self.assertIn('UsePreviousAppDir=yes',source)
        self.assertIn('HorizonteDownloader.Private',source)
        self.assertNotIn('taskkill',source.lower())
        self.assertNotIn('filesandordirs',source.lower())
        self.assertNotIn('regserver',source.lower())

if __name__=='__main__':unittest.main()
