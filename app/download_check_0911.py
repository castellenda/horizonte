"""Opt-in isolated Qt checks: no external URLs are fetched by these tests."""
import os,json,copy,traceback
from pathlib import Path

def run(config_path):
    config=json.loads(Path(config_path).read_text(encoding='utf-8'));base=Path(config['output']).resolve();base.mkdir(parents=True,exist_ok=True)
    os.environ.update(DOWNLOADER_DATA=str(base/'state'),QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts')
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from .ui import Window,STYLE
    from .download_workspace import parse_links
    from .download_queue import DownloadQueue
    from .playlists import select_playlist_format
    app=QApplication.instance() or QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    w=Window();q=w.download_queue;p=w.download_workspace;q.user_paused=True;q.auto_run=False
    report={'passed':False,'checks':[],'screens':[],'fixture_metadata':True}
    def check(value,name):
        if not value:raise AssertionError(name)
        report['checks'].append(name)
    def index(control,value):control.setCurrentIndex(control.findData(value))
    def catalog(heights):
        return {'title':'Mídia local de validação','author':'Horizonte QA','duration':42,'formats':[dict(format_id=str(h),height=h,has_video=True,has_audio=True,vcodec='avc1',acodec='mp4a',ext='mp4',selection_rank=i) for i,h in enumerate(heights)]}
    try:
        index(p.defaults.container,'mkv');index(p.defaults.height,1080)
        urls=['http://127.0.0.1:9/one.mp4','http://127.0.0.1:9/two.mp4','http://127.0.0.1:9/three.mp4']
        w.url.setText('\n'.join(urls+[urls[0],'inválido']));q.add_links()
        check(len(q.model.items)==3 and all(i['job']['container']=='mkv' and i['job']['height']==1080 for i in q.model.items),'Three links use the MKV/1080 defaults snapshot; duplicate suppressed')
        check(w.url.text()=='inválido','Invalid URL retained; valid submissions cleared')
        original=copy.deepcopy(q.model.items)
        index(p.defaults.kind,'audio');index(p.defaults.container,'mp3');p.save_defaults();q.confirm=lambda job:True
        w.url.setText('http://127.0.0.1:9/four.mp4');QTest.keyClick(w.url,Qt.Key.Key_Return)
        check(len(q.model.items)==4 and q.model.items[-1]['job']['container']=='mp3' and q.model.items[:3]==original,'Enter adds one MP3; prior MKV tasks remain byte-equivalent')
        w.url.setText('http://127.0.0.1:9/five.mp4\nhttp://127.0.0.1:9/six.mp4');QTest.keyClick(w.url,Qt.Key.Key_Return)
        check(len(q.model.items)==4,'Plain Enter does not submit a multiline batch')
        QTest.keyClick(w.url,Qt.Key.Key_Return,Qt.KeyboardModifier.ControlModifier)
        check(len(q.model.items)==6,'Ctrl+Enter confirms the multiline batch')
        check(json.loads(w.store.get('download_defaults'))['container']=='mp3','Defaults persisted in the existing Store')
        reopened=Window();check(reopened.download_workspace.defaults.container.currentData()=='mp3' and len(reopened.download_queue.model.items)==6,'Restart restores defaults and queued snapshots');reopened.store.db.close();reopened.deleteLater()
        for cap,heights,expected in [(None,[720],720),(None,[1080],1080),(None,[720,1080,2160],2160),(1080,[720],720),(1080,[720,1080,2160],1080),(1080,[720,2160],720)]:
            selected,_=select_playlist_format(catalog(heights),'video','mp4',cap);check(selected['height']==expected,f'Resolution cap {cap}, source {heights}: actual {expected}; no upscale')
        incompatible=catalog([2160]);incompatible['formats'][0].update(vcodec='vp9',acodec='opus',ext='webm')
        try:select_playlist_format(incompatible,'video','mp4');raise AssertionError('Incompatible format accepted')
        except ValueError:report['checks'].append('Incompatible MP4 representation rejected without recoding or format change')
        index(p.defaults.kind,'video');index(p.defaults.container,'mkv');index(p.defaults.height,1080)
        w.url.setText('http://127.0.0.1:9/analyzed.mp4');count=len(q.model.items);p.prepare_analysis()
        w.catalog=catalog([720,1080,2160]);w.catalog_url=w.url.text();w.rebuild_qualities();w.update_preview();index(w.quality,2160)
        check(len(q.model.items)==count and p.defaults.height.currentData()==1080,'Analysis is optional, adds nothing and leaves global cap intact')
        q.add_analyzed();check(q.model.items[-1]['job']['selected_height']==2160 and q.model.items[-1]['job']['height']==2160 and p.defaults.height.currentData()==1080,'Analyzed 2160p item uses its own settings, global remains 1080')
        first=q.model.items[0]['id'];p.show_item(first);index(p.task_options.height,720);p.apply_item()
        check(q.model.get(first)['job']['height']==720 and q.model.items[1]['job']['height']==1080,'Editing a pending item changes only that ID')
        item=q.model.begin();check(item['id']==first,'FIFO unaffected by recent-first presentation');q.model.update(first,started=True);q.active_id=first;q.phase='downloading';q.refresh();p.show_item(first)
        check(not p.task_options.isEnabled(),'Running item settings are read-only')
        second=q.model.items[1]['id'];q.model.update(first,status='completed',path=str(base/'kept.mp4'));(base/'kept.mp4').write_bytes(b'preserved')
        q.active_id=None;q.model.update(second,status='failed',error='Controlled failure');p.show_item(second);p.action('retry');check(q.model.get(second)['status']=='pending','Failed item can retry without changing another task')
        q.model.remove_records([first]);check((base/'kept.mp4').read_bytes()==b'preserved','Removing a queue record preserves the physical file')
        check(DownloadQueue(q.model.path).items==q.model.items,'Queue state persists after changes')
        # No engine is run here: supplied metadata makes states explicit visual fixtures.
        for n,item in enumerate(q.model.items):q.model.update(item['id'],title=f'Vídeo de teste {n+1} — título para validar a fila e os detalhes',author='Canal de validação',duration=42,resolution=1080)
        q.model.update(q.model.items[0]['id'],status='running',percent=42);q.active_id=q.model.items[0]['id'];q.phase='downloading'
        q.refresh();q.table.selectRow(0);p.show_item(q.active_id)
        w.show()
        for width,height in [(1672,1000),(1100,800),(850,650)]:
            p.hide_details();w.resize(width,height);app.processEvents();w.apply_layout_size();p.details_closed=False;p.adapt();app.processEvents()
            check(q.width()>=300 and p.left_scroll.width()>=230,f'Usable queue and preparation at {width}x{height}')
            screen=base/f'{width}-download.png';w.grab().save(str(screen));report['screens'].append(str(screen))
            if width==850:
                p.show_details();app.processEvents();check(p.right_scroll.isVisible() and not q.isVisible(),'Compact details are reachable without squeezed columns');w.grab().save(str(base/'850-details.png'));p.hide_details();app.processEvents();check(q.isVisible(),'Closing compact details restores queue')
        report['passed']=True
    except Exception:report['error']=traceback.format_exc()
    finally:
        q.active_id=None;q.auto_run=False;w.store.db.close();w.hide();w.deleteLater()
        (base/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True))
    return 0 if report['passed'] else 1
