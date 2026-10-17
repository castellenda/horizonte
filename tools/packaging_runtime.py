"""Retain one verified copy of each GPU DLL in the registered runtime directory."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()
def deduplicate_gpu(directory):
    directory=Path(directory).resolve();assert directory.is_relative_to(ROOT.resolve())
    internal=directory/'_internal';removed=[]
    for name,info in json.loads((ROOT/'gpu-runtime/provenance.json').read_text())['files'].items():
        duplicate=internal/name;kept=internal/'gpu-runtime'/name
        if duplicate.is_file() and kept.is_file():
            assert duplicate.resolve().parent==internal.resolve() and kept.resolve().parent==(internal/'gpu-runtime').resolve()
            if sha(duplicate)==info['sha256']==sha(kept):duplicate.unlink();removed.append(name)
    return removed
