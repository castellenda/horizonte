"""Real Qt/QProcess/yt-dlp/HLS/FFmpeg queue tests, using only owned loopback media."""
import argparse
import functools
import http.server
import json
import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['QT_QPA_FONTDIR'] = 'C:/Windows/Fonts'
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from app.ui import Window, STYLE
from app.paths import media_tools


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--frozen',type=Path); parser.add_argument('--playlist-only',action='store_true')
    parser.add_argument('--report',type=Path); parser.add_argument('--capture-dir',type=Path); args=parser.parse_args()
    base=ROOT/'data/v082-queue'/uuid.uuid4().hex; base.mkdir(parents=True)
    media=ROOT/'data/v082-queue-media'; media.mkdir(exist_ok=True)
    os.environ['DOWNLOADER_DATA']=str(base/'state')
    ffmpeg,ffprobe=media_tools()
    def command(values):
        result=subprocess.run([str(v) for v in values],capture_output=True,timeout=120)
        assert result.returncode==0,result.stderr[-2000:]
        return result.stdout
    for height,width in ((720,1280),(1080,1920)):
        target=media/f'{height}.m3u8'
        if not target.exists():
            command([ffmpeg,'-nostdin','-v','error','-f','lavfi','-i',f'testsrc2=s={width}x{height}:r=25',
                     '-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','3','-c:v','libx264',
                     '-preset','ultrafast','-pix_fmt','yuv420p','-g','25','-c:a','aac','-f','hls',
                     '-hls_time','1','-hls_list_size','0','-hls_segment_filename',media/f'{height}-%02d.ts',target])
    master='#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1500000,RESOLUTION=1280x720,CODECS="avc1.42e01f,mp4a.40.2"\n720.m3u8\n#EXT-X-STREAM-INF:BANDWIDTH=3000000,RESOLUTION=1920x1080,CODECS="avc1.42e028,mp4a.40.2"\n1080.m3u8\n'
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*values): pass
        def copyfile(self,source,target):
            try:
                while block:=source.read(16384):
                    target.write(block); target.flush()
                    if self.path.endswith('.ts'):time.sleep(.015)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(media)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    def url(name):
        path=media/(name+'.m3u8'); path.write_text(master,encoding='utf-8')
        return f'http://127.0.0.1:{server.server_port}/{path.name}'
    app=QApplication([]); app.setStyle('Fusion'); app.setStyleSheet(STYLE)
    window=Window(); window.resize(1448,1048); window.show()
    queue=window.download_queue; window.destination.setText(str(base/'exports'))
    exceptions=[]; sys.excepthook=lambda kind,value,tb:(exceptions.append(str(value)),sys.__excepthook__(kind,value,tb))
    starts=[]; events=[]; ticks=[]; hook=[None]; filters_checked=[]
    original_start=window.start_job; original_event=window.handle_event
    def start(job):
        assert not window.busy(),'Overlapping workers'
        starts.append(dict(action=job['action'],url=job.get('url'),time=time.monotonic()))
        if args.frozen:
            with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(args.frozen)):
                original_start(job)
        else:original_start(job)
    def event(value):
        events.append(value); original_event(value)
        if value['event']=='progress' and args.playlist_only and not filters_checked:
            filters_checked.append(True);process=window.process
            queue.set_filter('completed');queue.update_progress()
            assert queue.active_bar is None and window.process is process
            queue.set_filter('active');assert queue.active_bar is not None
            queue.set_filter('all');assert window.process is process

        if hook[0]:hook[0](value)
    window.start_job=start; window.handle_event=event
    timer=QTimer(); timer.setInterval(20); timer.timeout.connect(lambda:ticks.append(time.monotonic())); timer.start()
    def wait(predicate,timeout=120):
        deadline=time.monotonic()+timeout
        while not predicate() and time.monotonic()<deadline and not exceptions:
            app.processEvents();time.sleep(.01)
        assert not exceptions,exceptions
        assert predicate(),'Timed out'
    def batch(urls):
        before=len(queue.model.items)
        queue.input.setPlainText('\n'.join(urls)); queue.add_links()
        assert len(queue.model.items)==before+len(urls),queue.notice.text()
        return [item['id'] for item in queue.model.items[before:]]
    def finish(ids):
        wait(lambda:all(queue.model.get(identity)['status'] not in ('pending','running') for identity in ids) and not window.busy())
    rows=[]
    try:
        if not args.playlist_only:
            initial=url('individual')
            window.url.setText(initial);window.auto_timer.stop();window.analyze();wait(lambda:not window.busy())
            assert window.catalog and window.enqueue_button.isEnabled(),window.log.toPlainText()
            window.quality.setCurrentIndex(window.quality.findData(720))
            window.download();wait(lambda:not window.busy())
            assert window.last_path and Path(window.last_path).is_file(),window.log.toPlainText()
            rows.append(dict(case='individual',passed=True))
            for count in (2,3,4):
                expected_urls=[url(f'batch-{count}-{i}') for i in range(count)]
                before=len(starts);ids=batch(expected_urls)
                finish(ids)
                assert [job['url'] for job in starts[before:] if job['action']=='download']==expected_urls
                items=[queue.model.get(identity) for identity in ids]
                assert all(item['status']=='completed' for item in items),items
                for item in items:
                    probe=json.loads(command([ffprobe,'-v','error','-show_streams','-of','json',item['path']]))
                    assert {stream['codec_type'] for stream in probe['streams']}=={'audio','video'}
                    assert next(s['height'] for s in probe['streams'] if s['codec_type']=='video')==720
                rows.append(dict(case=f'queue-{count}',passed=True,snapshotted_height=720,verified_files=count,fifo_verified=True))
            # Cancellation, append during transfer, waiting-item removal and automatic continuation.
            change={}
            def during(value):
                if value['event']=='progress' and not change:
                    change['added']=batch([url('added-during-transfer'),url('removed-before-start')])
                    queue.row_checks[change['added'][1]].setChecked(True)
                    assert queue.visible_items()[0]['id']==queue.active_id
                    assert queue.table.viewport().rect().intersects(queue.table.visualItemRect(queue.table.item(0,0)))
                    assert queue.remove_button.isEnabled()
                    queue.remove_button.click()
                    assert queue.model.get(change['added'][1]) is None
                    process=window.process
                    for page in ('history','settings','transcribe','download'):
                        window.navigate(page);assert window.process is process
                    window.interface_language.setCurrentIndex(window.interface_language.findData('es'))
                    QTimer.singleShot(0,window.cancel_button.click)
            hook[0]=during
            cancelled=batch([url('cancel-current')])[0]
            wait(lambda:bool(change));hook[0]=None
            finish([cancelled,change['added'][0]])
            assert queue.model.get(cancelled)['status']=='cancelled'
            assert queue.model.get(change['added'][0])['status']=='completed'
            assert queue.model.get(change['added'][1]) is None
            rows.append(dict(case='append-remove-cancel-continue',passed=True,navigation_and_live_language=True))
            failed=batch([f'http://127.0.0.1:{server.server_port}/missing.m3u8',url('after-error')])
            finish(failed)
            assert [queue.model.get(i)['status'] for i in failed]==['failed','completed']
            rows.append(dict(case='HTTP-error-continues',passed=True))
            paused=[]
            def pause(value):
                if value['event']=='progress' and not paused:
                    paused.append(True);queue.toggle()
            hook[0]=pause; ids=batch([url('pause-first'),url('pause-second')])
            wait(lambda:queue.model.get(ids[0])['status']=='completed' and not window.busy());hook[0]=None
            assert queue.model.get(ids[1])['status']=='pending' and not queue.auto_run
            queue.toggle();finish(ids)
            assert all(queue.model.get(i)['status']=='completed' for i in ids)
            rows.append(dict(case='pause-and-continue',passed=True))
            # Actual enqueue-after-analysis path retains the exact selected format plan.
            window.url.setText(url('analyzed-entry'));window.auto_timer.stop();window.analyze();wait(lambda:not window.busy())
            window.container.setCurrentIndex(window.container.findData('mkv'))
            assert window.enqueue_button.isEnabled()
            window.enqueue_button.click(); identity=queue.model.items[-1]['id'];finish([identity])
            assert queue.model.get(identity)['status']=='completed' and Path(queue.model.get(identity)['path']).suffix=='.mkv'
            rows.append(dict(case='analyzed-enqueue-MKV',passed=True))
            window.kind.setCurrentIndex(window.kind.findData('audio'));window.container.setCurrentIndex(window.container.findData('mp3'))
            with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):
                ids=batch([url('audio-1'),url('audio-2')])
            finish(ids)
            assert all(queue.model.get(i)['status']=='completed' and Path(queue.model.get(i)['path']).suffix=='.mp3' for i in ids)
            rows.append(dict(case='audio-queue-MP3',passed=True))
        # Primary entry works without a separate manual analysis step.
        window.kind.setCurrentIndex(window.kind.findData('video'))
        window.container.setCurrentIndex(window.container.findData('mp4'))
        window.url.setText(url('primary-entry'));window.add_url_button.click()
        identity=queue.model.items[-1]['id'];finish([identity])
        assert queue.model.get(identity)['status']=='completed'
        rows.append(dict(case='primary-entry-without-manual-analysis',passed=True))
        # A native RSS playlist of owned HLS entries uses the unchanged
        # playlist engine, within the same central list.
        feed=media/'playlist.rss'
        host=f'http://127.0.0.1:{server.server_port}'
        feed.write_text('<?xml version="1.0"?><rss version="2.0"><channel><title>Owned playlist</title>'
                        '<description>Owned HLS fixtures</description><link>'+host+'</link>'
                        '<item><title>First owned video</title><guid>one</guid><enclosure url="'+host+'/720.m3u8" type="application/x-mpegURL" length="0" /></item>'
                        '<item><title>Second owned video</title><guid>two</guid><enclosure url="'+host+'/1080.m3u8" type="application/x-mpegURL" length="0" /></item>'
                        '</channel></rss>',encoding='utf-8')
        window.url.setText(host+'/playlist.rss')
        window.add_url_button.click();identity=queue.model.items[-1]['id'];finish([identity])
        group=queue.model.get(identity)
        assert group['status']=='completed', (group,window.log.toPlainText())
        assert Path(group['path']).is_dir()
        from app.playlist_queue import QueueFile
        playlist=QueueFile.load(Path(group['manifest']))
        assert len(playlist.state['items'])==2 and all(i['status']=='verified' for i in playlist.state['items'])
        rows.append(dict(case='native-playlist-in-central-queue',passed=True,verified_items=2))
        saved_history=window.store.db.execute('SELECT COUNT(*) FROM history').fetchone()[0]
        completed=sum(item['status']=='completed' for item in queue.model.items)
        assert saved_history==completed+1,(saved_history,completed)
        assert len(ticks)>30
        if args.playlist_only:
            assert filters_checked
            rows.append(dict(case='filters-during-active-download',passed=True))
        window.navigate('download');window.download_scroll.ensureWidgetVisible(queue);app.processEvents()
        captures=args.capture_dir or ROOT/'qa/0.8.2';captures.mkdir(parents=True,exist_ok=True)
        capture=captures/('queue-frozen.png' if args.frozen else 'queue-source.png');window.grab().save(str(capture))
        report=dict(passed=True,frozen_worker=bool(args.frozen),cases=rows,workers_started=len(starts),
                    no_overlapping_worker_starts=True,heartbeat_events=len(ticks),history_records=saved_history,
                    capture=str(capture),public_provider_tests=False,fixture='Owned HLS video+audio at 720p/1080p over loopback; native yt-dlp extraction.')
        target=args.report or ROOT/('validation-v082-queue-frozen.json' if args.frozen else 'validation-v082-queue-source.json')
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=True,indent=2))
    finally:
        queue.auto_run=False
        if window.busy():window.cancel();wait(lambda:not window.busy(),30)
        timer.stop();window.close();server.shutdown();server.server_close()


if __name__=='__main__':
    try:main()
    except Exception:
        import traceback
        traceback.print_exc()
        raise SystemExit(1)
