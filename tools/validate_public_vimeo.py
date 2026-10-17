"""Full downloads with the packaged application; failures remain failures."""
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.catalog import automatic_selection, download_plan

EXE = ROOT/'dist/HorizonteDownloader-0.5/HorizonteDownloader-0.5.exe'
base = ROOT/'data/public-vimeo-downloads'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
base.mkdir(parents=True)
url = 'https://vimeo.com/826026805'
records = []


def run(name, job):
    job_path = base/(name+'-job.json')
    job_path.write_text(json.dumps(job), encoding='utf-8')
    try:
        r = subprocess.run([str(EXE),'--worker',str(job_path)], capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=600,
                           env=dict(os.environ,DOWNLOADER_DATA=str(base/'state')))
        events = [json.loads(line) for line in r.stdout.splitlines() if line.startswith('{')]
        (base/(name+'-events.json')).write_text(json.dumps(events,indent=2), encoding='utf-8')
        return r.returncode, events
    except subprocess.TimeoutExpired:
        return -1, [{'event':'error','message':'Limite de teste de 600 segundos atingido.'}]


code, events = run('analysis', dict(action='analyze',url=url,scope='video'))
catalog = next((e['catalog'] for e in events if e['event']=='catalog'), None)
if not catalog:
    records.append(dict(scenario='analysis',passed=False,errors=[e.get('message') for e in events if e['event']=='error']))
else:
    for name, kind, container, height, manual in (
            ('1080-auto-mp4','video','mp4',1080,False),
            ('720-manual-h264-mp4','video','mp4',720,True),
            ('audio-mp3','audio','mp3',None,False)):
        try:
            if manual:
                selected = max((f for f in catalog['formats'] if f.get('height')==height
                                and (f.get('vcodec') or '').startswith('avc')),
                               key=lambda f:f['selection_rank'])
                plan = download_plan(catalog,selected,kind,container)
            else:
                selected, plan = automatic_selection(catalog,kind,container,height)
            assert plan['expect_audio'], 'No audio track was selected; refusing a silent test download'
            code, events = run(name,dict(action='download',url=url,kind=kind,container=container,
                                        plan=plan,destination=str(base/name)))
            complete = next((e for e in events if e['event']=='complete'), None)
            passed = bool(code==0 and complete and complete['verification']['decoded_without_errors']
                          and complete['verification']['audio'])
            record = dict(scenario=name,passed=passed,exit_code=code,plan=plan,
                          errors=[e.get('message') for e in events if e['event']=='error'])
            if complete: record.update(path=complete['path'],verification=complete['verification'])
            records.append(record)
        except Exception as exc:
            records.append(dict(scenario=name,passed=False,error=str(exc)))
        print(json.dumps(records[-1]),flush=True)
        (base/'report.json').write_text(json.dumps(records,indent=2),encoding='utf-8')

(ROOT/'data/public-vimeo-download-report.json').write_text(json.dumps({
    'compiled_application':str(EXE),'url':url,'metadata_fixture':False,
    'perceptual_playback_tested':False,'scenarios':records},indent=2),encoding='utf-8')
print(base)
