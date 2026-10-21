import os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from companion.native_host import dispatch
from test_host_startup_099 import Startup099

class HostTranscription(unittest.TestCase):
    setup_install=Startup099.setup_install
    def test_cold_transcription_and_results_use_correct_visibility(self):
        for command in ('transcribe','transcript_text','transcript_reveal','transcript_open','transcript_status'):
            with self.subTest(command=command),tempfile.TemporaryDirectory() as folder:
                host=self.setup_install(Path(folder));side=[OSError('closed')] if command=='transcript_status' else [OSError('closed'),dict(ok=True)]
                with patch('companion.native_host.sys.frozen',True,create=True),patch('companion.native_host.sys.executable',str(host/'HorizonteCompanionHost.exe')),patch.dict(os.environ),patch('companion.native_host.verified_exchange',side_effect=side),patch('companion.native_host.subprocess.Popen') as spawn:
                    result=dispatch(dict(v=1,id='a'*32,created=int(time.time()),command=command))
                if command=='transcript_status':self.assertEqual(result['code'],'APP_CLOSED');spawn.assert_not_called()
                else:self.assertEqual('--background' in spawn.call_args.args[0],command!='transcript_open')
