"""Package installed offline inference without a dependency on development sources.

Immutable files are hard-linked on NTFS. No linked file may be modified in place.
The resulting directory has ordinary files (no junctions) and can be copied by an
installer. Python homes and module search paths are relative to each interpreter.
"""
import hashlib,json,os,shutil,subprocess
from pathlib import Path


def package(source,distribution):
    source=Path(source).resolve();distribution=Path(distribution).resolve()
    target=distribution/'advanced-runtime'
    if target.exists():raise FileExistsError(target)
    target.mkdir()
    counts=dict(files=0,logical_bytes=0)
    def link(src,dst):
        os.link(src,dst);counts['files']+=1;counts['logical_bytes']+=Path(src).stat().st_size
        return dst
    def ignored(directory,names):
        return [n for n in names if n in ('__pycache__','.git')]
    def tree(src,dst):shutil.copytree(src,dst,copy_function=link,ignore=ignored)
    base=Path(subprocess.check_output([str(source/'.venv/Scripts/python.exe'),'-B','-c',
        'import sys;print(sys.base_prefix)'],text=True,encoding='utf-8').strip())
    for name,env in [('asr-python',source/'.venv'),('advanced-python',source/'data/diarization-095/env')]:
        home=target/name;home.mkdir()
        for p in base.iterdir():
            if p.is_file():link(p,home/p.name)
        tree(base/'DLLs',home/'DLLs')
        shutil.copytree(base/'Lib',home/'Lib',copy_function=link,
            ignore=lambda d,n:[x for x in n if x in ('site-packages','__pycache__')])
        tree(env/'Lib/site-packages',home/'Lib/site-packages')
        # Verify real relocated Python, including its site-packages, before packaging.
        clean=dict(os.environ,PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        clean.pop('PYTHONPATH',None);clean.pop('PYTHONHOME',None)
        data=json.loads(subprocess.check_output([str(home/'python.exe'),'-B','-c',
            'import sys,json;print(json.dumps(dict(prefix=sys.prefix,paths=sys.path)))'],
            cwd=distribution,env=clean,text=True,encoding='utf-8'))
        assert Path(data['prefix']).resolve()==home.resolve(),data
        assert not any(str(source).lower() in p.lower() for p in data['paths']),data
    for folder in ('app','experiments/diarization095'):
        dest=target/folder;dest.mkdir(parents=True,exist_ok=True)
        for p in (source/folder).glob('*.py'):shutil.copy2(p,dest/p.name)
    (target/'experiments/__init__.py').write_text('',encoding='utf-8')
    for folder in ('models','gpu-runtime','bin','data/diarization-095/models'):
        tree(source/folder,target/folder)
    for folder in ('cache','tmp'):(target/'data/diarization-095'/folder).mkdir()
    tree(source/'data/diarization-095/cache/nltk',target/'data/diarization-095/cache/nltk')
    marker=dict(schema=2,runtime_root='advanced-runtime',python='advanced-python/python.exe',
        asr_python='asr-python/python.exe',alignment_model='data/diarization-095/models/alignment',
        diarization_model='data/diarization-095/models/community-1')
    (distribution/'advanced-runtime.json').write_text(json.dumps(marker,indent=2),encoding='utf-8')
    critical=['app/advanced_engine.py','app/transcription.py','models/whisper-turbo/model.bin',
        'data/diarization-095/models/alignment/pytorch_model.bin',
        'data/diarization-095/models/community-1/segmentation/pytorch_model.bin',
        'data/diarization-095/models/community-1/embedding/pytorch_model.bin',
        'asr-python/python.exe','advanced-python/python.exe']
    def sha(p):
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
        return h.hexdigest()
    (distribution/'advanced-runtime-manifest.json').write_text(json.dumps(dict(
        **counts,layout='standalone-python-no-venv-no-junctions',
        critical_sha256={p:sha(target/p) for p in critical}),indent=2),encoding='utf-8')
    return marker
