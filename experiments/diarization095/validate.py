"""Sequential real inference, on local synthetic fixtures only; no network."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.diarization095.evaluate import evaluate
from experiments.diarization095.storage import atomic


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cases',nargs='+',
        default=['single:cuda','two:cuda','two:cpu','three:cuda','overlap:cuda','long:cuda'])
    parser.add_argument('--name',default='matrix');parser.add_argument('--diarization-model',type=Path)
    args=parser.parse_args();base=ROOT/'data/diarization-095';reports=[]
    for item in args.cases:
        case,device=item.split(':');run=base/'runs'/(args.name+'-'+case+'-'+device)
        command=[sys.executable,str(Path(__file__).with_name('pipeline.py')),
                 '--input',str(base/'fixtures'/(case+'.wav')),'--run',str(run),
                 '--alignment-model',str(base/'models/alignment'),'--device',device]
        command+=(['--diarization-model',str(args.diarization_model)] if args.diarization_model else
                  ['--backend','experimental-embeddings','--embedding-model',str(base/'models/embedding')])
        started=time.perf_counter()
        result=subprocess.run(command,cwd=ROOT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        report=dict(case=case,device=device,exit_code=result.returncode,wall_seconds=time.perf_counter()-started)
        if result.returncode==0:
            report['evaluation']=evaluate(run,base/'fixtures'/(case+'.reference.json'))
            atomic(run/'evaluation.json',report['evaluation'])
        reports.append(report);atomic(base/(args.name+'-report.json'),reports)
        print(json.dumps(dict(case=case,device=device,exit_code=result.returncode,
                              wall_seconds=report['wall_seconds'],
                              speakers=report.get('evaluation',{}).get('estimated_speakers')),ensure_ascii=True),flush=True)
    return 0 if all(row['exit_code']==0 for row in reports) else 1


if __name__=='__main__':sys.exit(main())
