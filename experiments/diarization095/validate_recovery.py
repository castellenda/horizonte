"""Cancel only our model worker, retain ASR, resume with verified stage cache."""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.diarization095.storage import atomic,read,sha


def main():
    base=ROOT/'data/diarization-095';run=base/'runs/cancel-recovery'
    if run.exists():raise FileExistsError('Use a fresh controlled recovery run directory')
    command=[sys.executable,str(Path(__file__).with_name('pipeline.py')),
             '--input',str(base/'fixtures/two.wav'),'--run',str(run),
             '--alignment-model',str(base/'models/alignment'),'--device','cuda',
             '--backend','experimental-embeddings','--embedding-model',str(base/'models/embedding')]
    with (base/'recovery-cancel.log').open('w',encoding='utf-8') as stream:
        process=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=stream,
                                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        deadline=time.monotonic()+120
        while not (run/'asr.sha256').exists():
            if process.poll() is not None:raise RuntimeError('Worker exited before cancellation point')
            if time.monotonic()>deadline:
                process.kill();process.wait();raise TimeoutError('ASR cancellation boundary not reached')
            time.sleep(.05)
        before=sha(run/'asr.json');mtime=(run/'asr.json').stat().st_mtime_ns
        (run/'cancel').touch()
        code=process.wait(timeout=20)
    assert code==2,code
    assert sha(run/'asr.json')==before
    assert not (run/'transcript.json').exists()
    (run/'cancel').unlink() # Only the marker explicitly created by this test.
    with (base/'recovery-resume.log').open('w',encoding='utf-8') as stream:
        resumed=subprocess.run(command,cwd=ROOT,stdout=stream,stderr=stream,timeout=120,
                               creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    assert resumed.returncode==0
    assert sha(run/'asr.json')==before
    assert (run/'asr.json').stat().st_mtime_ns==mtime,'ASR reran instead of reusing the checkpoint'
    assert '"event": "cached", "stage": "asr"' in (base/'recovery-resume.log').read_text(encoding='utf-8')
    document=read(run/'transcript.json')
    assert document['segments']
    atomic(base/'recovery-report.json',dict(passed=True,cancel_exit=code,resume_exit=resumed.returncode,
           cancelled_after='ASR committed, during alignment startup',asr_sha256=before,
           asr_hash_and_mtime_preserved=True,structured_outputs_after_resume=True,
           caveat='Does not prove mid-kernel cancellation or Community-1 hooks; gated model unavailable.'))
    print('Cancellation and resume passed; ASR hash and modification time unchanged.')


if __name__=='__main__':main()
