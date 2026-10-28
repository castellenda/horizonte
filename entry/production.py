"""Installed application entry point; no developer QA dispatchers."""
import sys
from app.installation import configure_environment
configure_environment()
if __name__=='__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--native-host':
        sys.argv.pop(1)
        from companion.native_host import main as native_main
        raise SystemExit(native_main())
    if len(sys.argv)==3 and sys.argv[1] in ('--worker','--transcribe-worker'):
        from app.worker_stdio import restore_worker_streams
        restore_worker_streams()
        if sys.argv[1]=='--worker':
            from app.worker import main
        else:
            from app.transcription import main
        raise SystemExit(main(sys.argv[2]))
    from app.ui import launch
    raise SystemExit(launch())
