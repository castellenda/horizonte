"""Reopen already generated projects, without running any inference."""
import argparse,hashlib,json,os,subprocess,sys,time,traceback,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from companion.windows import exchange
from app import transcription_project as projects

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--state',required=True);parser.add_argument('--output',required=True);parser.add_argument('--app');args=parser.parse_args()
    state=Path(args.state).resolve();base=Path(args.output).resolve();base.mkdir(parents=True,exist_ok=True);os.environ['DOWNLOADER_DATA']=str(state)
    tasks=json.loads((state/'companion-transcriptions.json').read_text(encoding='utf-8'))['tasks'];completed=[t for t in tasks.values() if t['state']=='completed']
    command=[args.app] if args.app else [sys.executable,str(ROOT/'main.py')];command+=['--background','--qa-observe']
    process=None;report=dict(passed=False,checks=[],projects=[])
    def send(command='ping',**values):return exchange(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**values),5000)
    def wait(fn,label):
        for _ in range(180):
            try:
                value=fn()
                if value:return value
            except (OSError,ValueError,KeyError):pass
            time.sleep(.12)
        raise RuntimeError('Timeout '+label)
    def observed():return json.loads((state/'qa-observed.json').read_text(encoding='utf-8'))
    def control(**values):
        temp=state/'control.tmp';temp.write_text(json.dumps(dict(nonce=uuid.uuid4().hex,**values)),encoding='utf-8');os.replace(temp,state/'qa-control.json');time.sleep(.3)
    try:
        process=subprocess.Popen(command,cwd=ROOT,env=dict(os.environ),stdout=subprocess.DEVNULL,stderr=open(base/'app-error.log','ab'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));wait(lambda:send().get('connected'),'startup')
        # Advanced then simple is an intentional cross-project speaker regression.
        for task in sorted(completed,key=lambda t:not t['speakers']):
            status=send('transcript_status',task_id=task['id']);assert status['task']['state']=='completed',status
            cursor=0;token=None;parts=[]
            while True:
                result=send('transcript_text',task_id=task['id'],cursor=cursor,**({'copy_token':token} if token else {}));assert result['ok'],result
                parts.append(result['text']);token=result['copy_token'];cursor=result['next_cursor']
                if cursor is None:break
            text=''.join(parts);project=projects.load(state/'transcription/projects'/task['id']/'project.json');assert text==projects.render(project,task['speakers'],task['timecodes'])[0]
            assert hashlib.sha256(text.encode()).hexdigest()==result['sha256'];assert len(text)>30
            opened=send('transcript_open',task_id=task['id']);assert opened['ok'],opened
            wait(lambda:observed()['visible'] and observed()['project_id']==task['id'],'correct project');assert observed()['transcription_active'] is None
            report['projects'].append(dict(id=task['id'],characters=len(text),sha256=result['sha256'],speakers=task['speakers'],timecodes=task['timecodes']))
        for width,height in ((1672,1000),(1100,800),(850,650)):control(resize=[width,height],capture=f'transcription-{width}.png')
        folder=send('transcript_reveal',task_id=completed[0]['id']);assert folder['ok'],folder
        report['checks']+=['all full copies match saved real projects','advanced to simple opens correct project without inference','export folder real Shell action','three real main window captures']
        control(exit=True);process.wait(20)
        process=subprocess.Popen(command,cwd=ROOT,env=dict(os.environ),stdout=subprocess.DEVNULL,stderr=open(base/'app-error.log','ab'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));wait(lambda:send().get('connected'),'restart');assert send('transcript_status',task_id=completed[0]['id'])['task']['state']=='completed';wait(lambda:not observed()['visible'],'hidden restart')
        report['checks'].append('durable completed tasks after process restart');control(exit=True);process.wait(20);report['passed']=True
    except Exception:report['error']=traceback.format_exc()
    finally:
        if process and process.poll() is None:
            try:control(exit=True);process.wait(12)
            except Exception:subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        (base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
