"""Explicit single comparison round: two URLs, one transfer, no credentials.

Only the supplied public video is used. Never dump raw extraction results,
signed media URLs, headers or tokens. Do not rerun as a routine health check.
"""
import datetime
import json
import sys
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import worker
from app.catalog import summarize
from app.vimeo import extract_metadata, normalize_url

SIMPLE='https://vimeo.com/826026805'
SHARED=SIMPLE+'?fi=pl&fe=sh'
FIELDS=('format_id','ext','width','height','fps','vcodec','acodec','language')

def canonical(info):
    catalog=summarize(info)
    return dict(id=catalog['id'],title=catalog['title'],duration=catalog.get('duration'),
                author=catalog.get('author'),formats=sorted(
                    [{k:f.get(k) for k in FIELDS} for f in catalog['formats']],
                    key=lambda f: str(f['format_id'])))

def main():
    if sys.argv[1:]!=['--run-public-once']:
        raise SystemExit('Pass --run-public-once to authorize this comparison round.')
    output=ROOT/'data/vimeo-url-normalization'
    output.mkdir(parents=True,exist_ok=True)
    report_path=output/'public.json'
    if report_path.exists():
        raise SystemExit('A recorded public round already exists; refusing a routine repeat.')
    report=dict(time=datetime.datetime.now().astimezone().isoformat(),credentials_used=False,
                simple=SIMPLE,original=SHARED,normalized=normalize_url(SHARED),operations=[],routes=[])
    catalogs={}
    complete=[]
    def extract(ydl,url,*args,**kwargs):
        info=extract_metadata(ydl,url,*args,**kwargs)
        catalogs[url]=canonical(info)
        report['routes'].append(dict(original=url,extraction_url=info['horizonte_extraction_url']))
        return info
    def emit(event,**values):
        if event=='complete':complete.append(values['verification'])
    try:
        with patch.object(worker,'extract_metadata',extract),patch.object(worker,'emit',emit):
            report['operations'].append('simple_metadata')
            worker.execute(dict(action='analyze',url=SIMPLE,scope='video'))
            report['operations'].append('shared_metadata_and_download')
            worker.execute(dict(action='queued_download',url=SHARED,kind='video',container='mp4',height=360,
                                destination=str(output/'download')))
        report['catalogs']=catalogs
        report['metadata_and_formats_equal']=catalogs[SIMPLE]==catalogs[SHARED]
        report['metadata_extractions']=len(report['routes'])
        report['download_passed']=bool(complete and complete[-1].get('decoded_without_errors')
                                       and complete[-1].get('video') and complete[-1].get('audio'))
        report['verification']=complete[-1] if complete else None
    except Exception as exc:
        # No raw exception text: it can contain CDN credentials.
        report['error_type']=type(exc).__name__
        text=str(exc).lower()
        report['error_category']='login' if 'logged-in' in text else 'network' if any(
            t in text for t in ('resolve','connection','timed out')) else 'extraction_or_transfer'
        report['download_passed']=False
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='catalogs'},ensure_ascii=True),flush=True)
    return 0 if report.get('metadata_and_formats_equal') and report.get('download_passed') else 1

if __name__=='__main__':
    raise SystemExit(main())
