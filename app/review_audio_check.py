"""Opt-in native QA of review playback; no downloads, model loading or user edits."""
def run(config):
    import json,os,time,traceback,wave,sys
    from pathlib import Path
    cfg=json.loads(Path(config).read_text(encoding='utf8'));out=Path(cfg['output']);out.mkdir(parents=True,exist_ok=True)
    os.environ.update(QT_QPA_PLATFORM='offscreen',DOWNLOADER_DATA=str(out/'state'))
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QEventLoop,QTimer
    from .review_player import ReviewPlayer
    from .review_audio import WaveDevice
    app=QApplication([]);player=ReviewPlayer();report=dict(passed=False,frozen=bool(getattr(sys,'frozen',False)),native=[],speeds=[])
    def step():
        loop=QEventLoop();QTimer.singleShot(20,loop.quit);loop.exec()
    def wait(f):
        end=time.monotonic()+15
        while not f():
            if time.monotonic()>end:raise TimeoutError(player.caption.text())
            step()
    try:
        device=WaveDevice()
        for filename in cfg['paths']:
            device.open(filename);device.play(0,250);wait(lambda:device.mode()!='playing');assert device.position()==250;device.close();report['native'].append(filename)
        source=dict(sample_audio=cfg['audio'])
        for start,end in cfg['intervals']:
            for rate in (1.,1.5,2.):
                player.set_context(source,start,end);player.preview_delay.stop();player.prepare(False);wait(lambda:player.process is None);assert player.loaded_key==player.context['key'],player.caption.text()
                assert player.waveform.peaks;player.set_rate(rate);player.prepare_rate(False);wait(lambda:player.tempo.process is None);assert player.rate_ready==(player.clip,rate),player.caption.text()
                player.play_loaded();assert player.playing;wait(lambda:not player.playing);assert abs(player.timeline.maximum()-player.timeline.value())<=2
                report['speeds'].append(dict(start=start,end=end,rate=rate,final_ms=player.timeline.value()))
        player.grab().save(str(out/'component.png'));report['passed']=True
    except Exception:report['error']=traceback.format_exc()
    finally:
        player.close_player();player.close();app.processEvents();(out/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    return 0 if report['passed'] else 1
