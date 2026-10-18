"""Offline GUI inspection for source and packaged-artifact validation."""
import json
import os
from pathlib import Path


def run(config_path):
    os.environ['QT_QPA_PLATFORM']='offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR','C:/Windows/Fonts')
    from PySide6.QtCore import Qt, QEvent
    from PySide6.QtGui import QPixmap, QColor, QPainter, QKeyEvent
    from PySide6.QtWidgets import QApplication
    from .ui import Window, STYLE
    cfg=json.loads(Path(config_path).read_text(encoding='utf-8'))
    output=Path(cfg['output']);output.mkdir(parents=True,exist_ok=True)
    app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
    window=Window();q=window.download_queue;q.user_paused=True
    # No network request is permitted by this inspection entry point.
    window.thumbnails.load=lambda url,callback:callback(window.thumbnails.cached(url))
    window.interface_language.setCurrentIndex(window.interface_language.findData(cfg['language']))
    window.resize(*cfg['size']);window.show();app.processEvents()
    thumbnail='http://127.0.0.1:9/offline-fixture.png'
    path=window.thumbnails.cache_path(thumbnail);path.parent.mkdir(exist_ok=True)
    image=QPixmap(640,360);image.fill(QColor('#203f4a'));p=QPainter(image)
    p.setPen(QColor('#62e9ad'));font=p.font();font.setPixelSize(36);p.setFont(font)
    p.drawText(image.rect(),Qt.AlignmentFlag.AlignCenter,'Horizonte\nPrévia local de teste');p.end();image.save(str(path))
    formats=[dict(format_id=str(h),url='http://127.0.0.1:9/fixture.mp4',ext='mp4',height=h,
                  vcodec='avc1',acodec='mp4a',has_video=True,has_audio=True,filesize=512000000,selection_rank=h)
             for h in (144,240,360,480,720,1080,1440,2160,4320)]
    catalog=dict(id='owned',title='Vídeo de teste — prévia completa e título longo preservado',author='Canal de teste local',
                 thumbnail=thumbnail,duration=522,extractor='Generic',formats=formats)
    vimeo_checks=[]
    if cfg.get('vimeo_regressions'):
        from .vimeo import normalize_url, extract_metadata
        simple='https://vimeo.com/826026805';shared=simple+'?fi=pl&fe=sh'
        assert normalize_url(shared)==simple
        vimeo_checks.append('shared_url_normalized')
        for original,expected in (
                (shared+'&h=abc%2Fdef&token=A+B%2bC',simple+'?h=abc%2Fdef&token=A+B%2bC'),
                (simple+'?fi=unknown&fe=unknown',simple+'?fi=unknown&fe=unknown'),
                ('https://player.vimeo.com/video/826026805?fi=pl&h=abc','https://player.vimeo.com/video/826026805?fi=pl&h=abc'),
                (simple+'/abc1234567?fi=pl',simple+'/abc1234567?fi=pl'),
                ('https://x.com/a/status/1?fi=pl&fe=sh','https://x.com/a/status/1?fi=pl&fe=sh')):
            assert normalize_url(original)==expected
        vimeo_checks.append('access_fields_player_unlisted_other_platforms_preserved')
        class OfflineExtractor:
            def __init__(self):self.calls=[]
            def extract_info(self,address,download=False):
                self.calls.append(address)
                if len(self.calls)==1:raise RuntimeError('The web client only works when logged-in')
                return dict(id='826026805')
        extractor=OfflineExtractor();result=extract_metadata(extractor,shared)
        assert extractor.calls==[simple,'https://player.vimeo.com/video/826026805']
        assert result['horizonte_original_url']==shared
        vimeo_checks.append('normalized_fallback_and_original_identity')
        callbacks=[];loader=window.thumbnails.load
        window.thumbnails.load=lambda address,callback:callbacks.append(callback)
        window.url.setText(shared);window.pending_url=shared
        window.analysis_revision=window.url_revision;window.active_job=dict(action='analyze')
        window.handle_event(dict(event='catalog',catalog=catalog))
        assert callbacks
        window.url.setText(simple);window.url.setText(shared)
        callbacks[-1](image)
        window.handle_event(dict(event='catalog',catalog=catalog))
        assert window.catalog is None and window.thumbnail.image.isNull() and window.preview_state=='pending'
        vimeo_checks.append('old_metadata_late_image_and_late_analysis_discarded')
        window.thumbnails.load=loader
        window.pending_url=shared;window.analysis_revision=window.url_revision
        window.reset_preview('loading');window.handle_event(dict(event='error',message='Offline test failure'))
        assert window.preview_state=='error' and window.catalog is None and window.thumbnail.image.isNull()
        assert window.platform.isHidden() and not window.download_button.isEnabled()
        app.processEvents();window.grab().save(str(output/'preview-error.png'))
        vimeo_checks.append('failed_analysis_has_no_stale_preview')
        identity=q.model.add([shared],q.policy())[0];q.model.begin();q.active_id=identity;q.phase='analyzing';q.refresh()
        assert q.status_text(q.model.get(identity))=='Analisando…' if cfg['language']=='pt_BR' else q.phase=='analyzing'
        q.observe(dict(event='error',message='Offline analysis failure'));q.worker_finished(1,False)
        failed=q.model.get(identity)
        assert failed['status']=='failed' and failed['error_phase']=='analyzing' and not failed.get('path')
        q.selected_ids={identity};q.error('Old failure');q.remove_selected()
        assert window.operation_state=='idle' and q.notice.isHidden()
        window.set_busy(False)
        assert window.resume_button.isHidden() and not window.resume_button.isEnabled()
        window.active_job={}
        vimeo_checks.append('queue_analysis_failure_without_download')
        vimeo_checks.append('cleared_error_and_no_invalid_resume_action')
    url='http://127.0.0.1:9/fixture.mp4';window.pending_url=url;window.url.setText(url)
    window.handle_event(dict(event='catalog',catalog=catalog))
    ids=q.model.add([url+'?item='+str(i) for i in range(3)],q.policy())
    for i,identity in enumerate(ids):q.model.update(identity,title=catalog['title']+f' · {i+1}',thumbnail=thumbnail,resolution=1080,size_bytes=512000000)
    q.model.update(ids[0],status='running',percent=68);q.active_id=ids[0];q.phase='downloading'
    q.model.update(ids[2],status='completed');q.refresh();q.transfer=dict(downloaded=350000000,total=512000000,speed=1800000,eta=72);q.update_progress()
    app.processEvents();app.processEvents();window.grab().save(str(output/'download.png'))
    report=dict(language=cfg['language'],requested=cfg['size'],actual=[window.width(),window.height()],
                frozen=bool(getattr(__import__('sys'),'frozen',False)),network_allowed=False,menus=[])
    report['vimeo_regressions']=vimeo_checks
    assert report['requested']==report['actual'],'Window minimum grew beyond requested size'
    for name,combo,page in [('content',window.kind,'download'),('resolution',window.quality,'download'),('format',window.container,'download'),
            ('language',window.transcription_page.language,'transcribe'),('device',window.transcription_page.device,'transcribe'),
            ('export',window.transcription_page.output,'transcribe'),('interface_language',window.interface_language,'settings')]:
        window.navigate(page);app.processEvents()
        scroll=window.transcription_page if page=='transcribe' else window.settings_scroll if page=='settings' else window.download_scroll
        scroll.ensureWidgetVisible(combo);app.processEvents()
        previous=combo.currentIndex();combo.showPopup();app.processEvents()
        view=combo.view();viewport=view.viewport().rect()
        visible=sum(view.visualRect(combo.model().index(i,0)).intersects(viewport) for i in range(combo.count()))
        popup=view.window();rect=popup.frameGeometry();screen=popup.screen().availableGeometry()
        inside=screen.adjusted(-2,-2,2,2).contains(rect)
        row=dict(name=name,options=combo.count(),visible=visible,popup=[rect.x(),rect.y(),rect.width(),rect.height()],inside_available_screen=inside)
        assert visible>=min(2,combo.count()),row
        assert inside,row
        popup.grab().save(str(output/(name+'-popup.png')))
        for key in (Qt.Key.Key_End,Qt.Key.Key_Return):
            for kind in (QEvent.Type.KeyPress,QEvent.Type.KeyRelease):
                app.sendEvent(view,QKeyEvent(kind,key,Qt.KeyboardModifier.NoModifier))
        app.processEvents()
        row['keyboard_last_option']=combo.currentIndex()==combo.count()-1
        assert row['keyboard_last_option'],row
        combo.setCurrentIndex(previous);app.processEvents();report['menus'].append(row)
    window.navigate('transcribe');app.processEvents();window.transcription_page.verticalScrollBar().setValue(0);window.grab().save(str(output/'transcribe.png'))
    report['available_screen']=[app.primaryScreen().availableGeometry().width(),app.primaryScreen().availableGeometry().height()]
    q.active_id=None;q.auto_run=False;window._closing=True;window.close()
    (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0
