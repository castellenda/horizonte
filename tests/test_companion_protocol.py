import io
import json
import struct
import time
import unittest
from companion.protocol import validate,encode,read_frame,fingerprint,MAX_BYTES

def request(command='ping',url=None):
    result=dict(v=1,id='a'*32,created=int(time.time()),command=command)
    if url is not None:result['url']=url
    return result

class Protocol(unittest.TestCase):
    def test_multiple_frames_and_utf8_roundtrip(self):
        value=request('open','https://example.invalid/ação');data=io.BytesIO(encode(value)*2)
        self.assertEqual(read_frame(data),value);self.assertEqual(read_frame(data),value);self.assertIsNone(read_frame(data))
    def test_partial_header_payload_and_oversize_rejected(self):
        for value in (b'\x01',struct.pack('<I',5)+b'{}',struct.pack('<I',MAX_BYTES+1)):
            with self.assertRaises(ValueError):read_frame(io.BytesIO(value))
    def test_invalid_command_versions_extra_fields_and_expiry(self):
        for changes in (dict(command='exec'),dict(v=2),dict(shell='cmd'),dict(created=0),dict(id='../x')):
            value=request();value.update(changes)
            with self.assertRaises(ValueError):validate(value)
    def test_url_validation_and_access_parameters(self):
        for url in ('file:///C:/test','javascript:alert(1)','https://u:p@example.org/x','https://example.org/\n'):
            with self.assertRaises(ValueError):validate(request('enqueue',url))
        url='https://player.vimeo.com/video/123?h=abc%2Fdef&token=a+b'
        self.assertEqual(validate(request('enqueue',url))['url'],url)
    def test_fingerprint_covers_url_and_operation(self):
        value=request('enqueue','https://example.invalid/one')
        other=dict(value,url='https://example.invalid/two')
        self.assertNotEqual(fingerprint(value),fingerprint(other))
    def test_task_commands_are_identifier_only(self):
        for command in ('status','cancel','retry','reveal','play','task_open'):
            value=dict(request(command),task_id='b'*32)
            self.assertEqual(validate(value),value)
            for extra in (dict(task_id='../media.mp4'),dict(path='C:/Windows/notepad.exe'),dict(url='https://example.org')):
                with self.assertRaises(ValueError):validate({**value,**extra})
