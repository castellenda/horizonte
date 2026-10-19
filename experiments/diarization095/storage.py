"""Stage checkpoints bound to input, configuration and implementation hashes."""
import hashlib
import json
import os
import uuid
from pathlib import Path


def sha(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def atomic(path, value):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temporary.open('x',encoding='utf-8',newline='\n') as stream:
            json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False)
            stream.write('\n');stream.flush();os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


class StageStore:
    def __init__(self, directory, identity):
        self.directory=Path(directory).resolve()
        self.directory.mkdir(parents=True,exist_ok=True)
        self.marker=self.directory/'identity.json'
        if self.marker.exists() and read(self.marker)!=identity:
            raise ValueError('Input, configuration or implementation changed; use a new run directory.')
        if not self.marker.exists():
            if any(self.directory.iterdir()):
                raise ValueError('Run directory is not empty and has no experiment identity.')
            atomic(self.marker,identity)

    def cached(self, stage):
        path=self.directory/(stage+'.json')
        marker=self.directory/(stage+'.sha256')
        if not path.exists() or not marker.exists():return None
        if sha(path)!=marker.read_text(encoding='ascii').strip():
            raise ValueError('Stage checkpoint checksum mismatch: '+stage)
        return read(path)

    def save(self, stage, value):
        path=self.directory/(stage+'.json')
        atomic(path,value)
        path.with_suffix('.sha256').write_text(sha(path)+'\n',encoding='ascii')
