"""User-only QLocalSocket transport using the existing framed RC6 protocol."""
import json, struct, time
from .protocol import encode, MAX_BYTES

_application = None

def exchange(message, timeout=5000):
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtNetwork import QLocalSocket
    from .windows import pipe_name
    global _application
    if QCoreApplication.instance() is None:
        _application = QCoreApplication([])
    peer = QLocalSocket()
    deadline = time.monotonic() + timeout / 1000
    def remaining():
        return max(1, int((deadline-time.monotonic())*1000))
    try:
        peer.connectToServer(pipe_name())
        if not peer.waitForConnected(remaining()): raise OSError('APP_UNAVAILABLE')
        packet = encode(message)
        if peer.write(packet) != len(packet): raise OSError('IPC_WRITE')
        while peer.bytesToWrite():
            if time.monotonic() >= deadline or not peer.waitForBytesWritten(remaining()):
                raise TimeoutError('IPC_TIMEOUT')
        data = bytearray()
        size = None
        while True:
            data.extend(bytes(peer.readAll()))
            if len(data) > MAX_BYTES+4: raise ValueError('MESSAGE_TOO_LARGE')
            if size is None and len(data) >= 4:
                size = struct.unpack('<I', data[:4])[0]
                if not 0 < size <= MAX_BYTES: raise ValueError('MESSAGE_TOO_LARGE')
            if size is not None and len(data) >= size+4:
                if len(data) != size+4: raise ValueError('INVALID_MESSAGE')
                return json.loads(data[4:].decode('utf-8'))
            if time.monotonic() >= deadline: raise TimeoutError('IPC_TIMEOUT')
            if not peer.waitForReadyRead(remaining()): raise OSError('IPC_CLOSED')
    finally:
        peer.abort()
