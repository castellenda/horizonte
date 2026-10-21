import json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from companion.native_host import dispatch


class Startup099(unittest.TestCase):
    def setup_install(self,base):
        host=base/'companion';host.mkdir();(base/'HorizonteDownloader-0.9.9.exe').touch()
        (host/'host_config.json').write_text(json.dumps(dict(application='../HorizonteDownloader-0.9.9.exe',qa=True)),encoding='utf-8')
        return host

    def test_status_never_starts_application(self):
        for command in ('ping','status'):
            with tempfile.TemporaryDirectory() as folder:
                host=self.setup_install(Path(folder))
                with patch('companion.native_host.sys.frozen',True,create=True),patch('companion.native_host.sys.executable',str(host/'HorizonteCompanionHost.exe')),patch.dict(os.environ),patch('companion.native_host.verified_exchange',side_effect=OSError('closed')),patch('companion.native_host.subprocess.Popen') as spawn:
                    result=dispatch(dict(v=1,id='a'*32,created=int(time.time()),command=command))
                self.assertEqual(result['code'],'APP_CLOSED');spawn.assert_not_called()

    def test_enqueue_cold_launch_is_background_in_own_qa_namespace(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);host=self.setup_install(base)
            with patch('companion.native_host.sys.frozen',True,create=True),patch('companion.native_host.sys.executable',str(host/'HorizonteCompanionHost.exe')),patch.dict(os.environ),patch('companion.native_host.verified_exchange',side_effect=[OSError('closed'),dict(ok=True,code='ACCEPTED')]),patch('companion.native_host.subprocess.Popen') as spawn:
                result=dispatch(dict(v=1,id='a'*32,created=int(time.time()),command='enqueue',url='https://example.invalid/'))
                self.assertEqual(os.environ['DOWNLOADER_DATA'],str(base/'qa-state'))
            self.assertTrue(result['ok']);self.assertEqual(spawn.call_args.args[0][1:],['--background','--qa-observe'])

    def test_open_cold_launch_is_visible(self):
        with tempfile.TemporaryDirectory() as folder:
            host=self.setup_install(Path(folder))
            with patch('companion.native_host.sys.frozen',True,create=True),patch('companion.native_host.sys.executable',str(host/'HorizonteCompanionHost.exe')),patch.dict(os.environ),patch('companion.native_host.verified_exchange',side_effect=[OSError('closed'),dict(ok=True,code='OPENED')]),patch('companion.native_host.subprocess.Popen') as spawn:
                dispatch(dict(v=1,id='a'*32,created=int(time.time()),command='open',url='https://example.invalid/'))
            self.assertNotIn('--background',spawn.call_args.args[0])
