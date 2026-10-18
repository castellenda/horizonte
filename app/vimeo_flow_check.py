"""Explicit, bounded GUI/QProcess verification of the user-supplied Vimeo URL."""
import json
import os
import sys
import time
from pathlib import Path


def run(config_path):
    cfg=json.loads(Path(config_path).read_text(encoding='utf-8'))
    if cfg.get('public_validation') is not True:
        raise ValueError('Explicit public_validation=true required.')
    output=Path(cfg['output']);output.mkdir(parents=True,exist_ok=True)
    if (output/'report.json').exists():raise ValueError('A validation round already exists; no repeat.')
    modes=cfg.get('modes',['analyze','queue'])
    if not modes or any(mode not in ('analyze','queue') for mode in modes):raise ValueError('Invalid modes')
    os.environ['QT_QPA_PLATFORM']='offscreen'
    from PySide6.QtWidgets import QApplication
    from .ui import Window, STYLE
    from .vimeo import normalize_url
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    window=Window();window.resize(1366,768);window.show();q=window.download_queue
    # Preview images are optional and are not part of this provider validation.
    window.thumbnails.load=lambda address,callback:callback(window.thumbnails.cached(address))
    shared='https://vimeo.com/826026805?fi=pl&fe=sh';simple='https://vimeo.com/826026805'
    assert normalize_url(shared)==simple
    report=dict(frozen=bool(getattr(sys,'frozen',False)),url=shared,normalized=simple,passed=False,cases=[])
    observed=[];native_targets=[];prepared=[]
    handle=window.handle_event
    def observe(item):
        if item['event']=='catalog':observed.append(item['catalog'])
        if item['event']=='log' and item['message'].startswith('Destino efetivo yt-dlp Vimeo: '):
            native_targets.append(item['message'])
        handle(item)
    window.handle_event=observe
    def pause_transfer(identity,job):
        q.auto_run=False;q.user_paused=True
        prepared.append(dict(identity=identity,action=job['action'],url=job['url']))
    q.start_prepared=pause_transfer
    def wait(done):
        deadline=time.monotonic()+90
        while not done():
            if time.monotonic()>deadline:raise TimeoutError('GUI verification timed out')
            app.processEvents();time.sleep(.01)
        app.processEvents()
    try:
        for mode in modes:
            before=len(observed);target_start=len(native_targets)
            window.url.setText(shared)
            if mode=='analyze':
                q.user_paused=True;window.analyze_button.click()
                wait(lambda:not window.busy())
                assert window.catalog and window.catalog_url==shared,'Analysis did not produce matching metadata'
                assert not window.resume_button.isEnabled() and window.resume_button.isHidden()
            else:
                # Raw "Adicionar à fila", with no previously analyzed catalog.
                window.url.clear();window.url.setText(shared)
                q.user_paused=False;window.add_url_button.click()
                wait(lambda:bool(prepared) or (q.model.items and q.model.items[-1]['status']=='failed'))
                assert prepared and prepared[-1]['action']=='download','Queue analysis did not prepare a download'
                assert prepared[-1]['url']==shared,'Original queue identity changed'
                item=q.model.get(prepared[-1]['identity'])
                assert item['title']!='https://vimeo.com/826026805?fi=pl&fe=sh'
            assert len(observed)==before+1,'Missing or duplicate metadata extraction'
            targets=native_targets[target_start:]
            assert targets and targets[0]=='Destino efetivo yt-dlp Vimeo: '+simple,targets
            assert all('?fi=' not in line and '&fe=' not in line for line in targets)
            catalog=observed[-1]
            report['cases'].append(dict(mode=mode,passed=True,id=catalog['id'],title=catalog['title'],
                formats=len(catalog['formats']),heights=sorted({f['height'] for f in catalog['formats'] if f.get('height')}),
                native_targets=targets,transfer_started=False))
            window.grab().save(str(output/(mode+'.png')))
            if q.active_id:
                q.model.update(q.active_id,status='pending');q.active_id=None
            q.auto_run=False;q.phase=None
        report['passed']=True
    except Exception as exc:
        report['error_type']=type(exc).__name__
        # Only known safe route lines are retained; native errors may contain URLs.
        report['native_targets']=native_targets
        report['metadata_events']=len(observed)
    finally:
        q.auto_run=False
        if window.busy():
            window.cancel()
            try:wait(lambda:not window.busy())
            except TimeoutError:pass
        q.active_id=None;window._closing=True;window.close();app.processEvents()
        (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return 0 if report['passed'] else 1
