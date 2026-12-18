import sys
import sys as _sys, os as _os
if _sys.platform == 'darwin':   # v1.0.6.1: the system's video engine (AVFoundation) decodes AV1/HEVC in hardware; Qt's own FFmpeg build has no AV1 decoder
    _os.environ.setdefault('QT_MEDIA_BACKEND', 'darwin')

# Production uses the existing per-user 0.9 family store/IPC. Only an
# explicitly QA-installed payload selects its own local namespace.
if getattr(sys,'frozen',False):
    import os,json
    from pathlib import Path
    install=Path(sys.executable).parent
    config=install/'companion/host_config.json'
    if config.is_file() and json.loads(config.read_text(encoding='utf-8')).get('qa') is True:
        os.environ.setdefault('DOWNLOADER_DATA',str(install/'qa-state'))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--native-host':
        sys.argv.pop(1)
        from companion.native_host import main as native_main
        raise SystemExit(native_main())
    if len(sys.argv)==3 and sys.argv[1]=="--review-audio-check":
        from app.review_audio_check import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--review-check-098':
        from app.review_check_096 import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--review-check-097':
        from app.review_check_097 import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--review-check-096':
        from app.review_check_096 import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--review-check-095':
        from app.review_check_095 import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--integration-check-095':
        from app.integration_check_095 import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--visual-check-094':
        from app.visual_check_094 import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--visual-check-092':
        from app.visual_check_092 import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--companion-flow-check':
        from app.companion_flow_check import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv) == 3 and sys.argv[1] == '--vimeo-flow-check':
        from app.vimeo_flow_check import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv) == 3 and sys.argv[1] == '--layout-check':
        from app.layout_check import run
        raise SystemExit(run(sys.argv[2]))
    if len(sys.argv) == 3 and sys.argv[1] == '--runtime-check':
        import json
        from pathlib import Path
        from app.runtime import diagnostics
        report = diagnostics()
        Path(sys.argv[2]).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        raise SystemExit(0)
    if len(sys.argv) == 3 and sys.argv[1] == '--transcribe-worker':
        from app.worker_stdio import restore_worker_streams
        restore_worker_streams()
        from app.transcription import main
        raise SystemExit(main(sys.argv[2]))
    if len(sys.argv) == 3 and sys.argv[1] == '--cut-worker':
        from app.transcript_clip import main as cut_main
        raise SystemExit(cut_main(sys.argv[2]))
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        from app.worker_stdio import restore_worker_streams
        restore_worker_streams()
        from app.worker import main
        raise SystemExit(main(sys.argv[2]))
    if len(sys.argv) == 3 and sys.argv[1] in ('--self-check', '--history-check', '--transcription-check'):
        import os
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        if os.name == 'nt':
            os.environ.setdefault('QT_QPA_FONTDIR', os.path.join(os.environ.get('SystemRoot','C:/Windows'),'Fonts'))
        from PySide6.QtWidgets import QApplication
        from app.ui import Window, STYLE
        app = QApplication([])
        app.setStyle('Fusion'); app.setStyleSheet(STYLE)
        window = Window(); window.resize(1448,1048)
        if sys.argv[1] == '--history-check': window.navigate('history')
        if sys.argv[1] == '--transcription-check': window.navigate('transcribe')
        window.show(); app.processEvents()
        import json
        from pathlib import Path
        from app.paths import data_dir, default_download_dir, media_tools, app_icon
        Path(sys.argv[2]).with_suffix('.json').write_text(json.dumps({
            'data_directory': str(data_dir()), 'default_download_directory': str(default_download_dir()),
            'saved_destination': window.destination.text(), 'media_tools': media_tools(),
            'icon_exists': app_icon().is_file(), 'history_count': window.store.history_count(),
            'page': window.pages.currentIndex()}, ensure_ascii=False, indent=2), encoding='utf-8')
        assert not window.download_button.isEnabled()
        if not window.grab().save(sys.argv[2]):
            raise RuntimeError('Não foi possível capturar a janela de verificação.')
        window.close()
        raise SystemExit(0)
    from app.ui import launch
    raise SystemExit(launch())
