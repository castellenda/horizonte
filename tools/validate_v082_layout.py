"""Offline layout/menu matrix. Optional frozen EXE runs without development PATH."""
import argparse
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--executable',type=Path);args=parser.parse_args()
    base=ROOT/'data/v082'/('layout-'+uuid.uuid4().hex);base.mkdir(parents=True)
    cases=[(language,size,scale) for language in ('pt_BR','en','es','de')
           for size in ((1920,1080),(1366,768)) for scale in ('1','1.25','1.5')]
    cases += [('pt_BR',(850,600),scale) for scale in ('1','1.25','1.5')]
    rows=[]
    for language,size,scale in cases:
        folder=base/f'{language}-{size[0]}-{scale}';folder.mkdir()
        config=folder/'config.json';config.write_text(json.dumps(dict(language=language,size=size,output=str(folder))),encoding='utf-8')
        env=dict(os.environ,DOWNLOADER_DATA=str(folder/'state'),QT_SCALE_FACTOR=scale,QT_QPA_FONTDIR='C:/Windows/Fonts',PYTHONIOENCODING='utf-8')
        if args.executable:
            command=[str(args.executable.resolve())];env['PATH']='C:/Windows/System32'
            for key in ('PYTHONHOME','PYTHONPATH'):env.pop(key,None)
        else:command=[sys.executable,str(ROOT/'main.py')]
        r=subprocess.run(command+['--layout-check',str(config)],cwd=ROOT,env=env,capture_output=True,timeout=60)
        if r.returncode:
            print(r.stderr.decode('utf-8','replace'));raise AssertionError(str(folder))
        row=json.loads((folder/'report.json').read_text(encoding='utf-8'));row['scale']=scale
        row['evidence']=str(folder);rows.append(row)
        print(language,size,scale,'passed',flush=True)
    report=dict(passed=True,frozen=bool(args.executable),cases=len(rows),menus_checked=sum(len(row['menus']) for row in rows),
                network_calls=0,synthetic_metadata=True,qt_dpi_emulation=True,native_windows_dpi_tested=False,results=rows)
    path=ROOT/('validation-v082-layout-frozen.json' if args.executable else 'validation-v082-layout-source.json')
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Report: '+str(path))


if __name__=='__main__':main()
