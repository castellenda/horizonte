import time
import unittest
from pathlib import Path
from unittest.mock import patch
from companion.native_host import verified_exchange

class HostIdentity(unittest.TestCase):
    def setUp(self):
        self.path=Path('HorizonteDownloader-0.9.exe').resolve()
        self.request=dict(v=1,id='a'*32,created=int(time.time()),command='enqueue',url='https://example.invalid/test')
        self.identity=dict(ok=True,connected=True,main_application=True,visible=True,application=str(self.path),pid=123)

    def test_rejects_headless_test_fixture_before_enqueue(self):
        for changes in ({'main_application':False},{'visible':False},{'application':'other.exe'}):
            with self.subTest(changes=changes),patch('companion.native_host.exchange',return_value={**self.identity,**changes}) as exchange:
                with self.assertRaisesRegex(ValueError,'APP_MISMATCH'):verified_exchange(self.request,self.path)
                self.assertEqual(exchange.call_count,1)
                self.assertEqual(exchange.call_args.args[0]['command'],'ping')

    @__import__('unittest').skipUnless(__import__('sys').platform=='win32','r6: Windows-only (ctypes.windll)')
    def test_verified_application_acknowledgement_only(self):
        with patch('ctypes.windll.user32.AllowSetForegroundWindow'),patch('companion.native_host.exchange',side_effect=[self.identity,dict(ok=True,code='ACCEPTED',application=str(self.path))]) as exchange:
            result=verified_exchange(self.request,self.path)
        self.assertEqual(exchange.call_count,2);self.assertEqual(result['code'],'ACCEPTED');self.assertNotIn('application',result)

    def test_ping_preserves_request_id(self):
        request={**self.request,'command':'ping'}
        with patch('companion.native_host.exchange',return_value=self.identity):result=verified_exchange(request,self.path)
        self.assertEqual(result['id'],request['id']);self.assertEqual(result['pid'],123)
