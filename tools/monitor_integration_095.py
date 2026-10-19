"""Optional process-tree RSS sampling around a locally launched QA executable."""
import json,subprocess,sys,time
from pathlib import Path
import psutil

exe,config,output=map(Path,sys.argv[1:4])
process=subprocess.Popen([str(exe), '--integration-check-095',str(config)],creationflags=subprocess.CREATE_NO_WINDOW)
tree=psutil.Process(process.pid);peak=0;samples=0;started=time.monotonic()
while process.poll() is None:
    try:
        members=[tree]+tree.children(recursive=True)
        total=0
        for member in members:
            try:total+=member.memory_info().rss
            except psutil.Error:pass
        peak=max(peak,total);samples+=1
    except psutil.Error:pass
    time.sleep(.2)
output.write_text(json.dumps(dict(exit_code=process.returncode,seconds=round(time.monotonic()-started,3),
    sampled_peak_tree_rss_bytes=peak,samples=samples,
    scope='GUI, adapter and worker process tree; RSS sum, shared pages may count more than once'),indent=2),encoding='utf-8')
sys.exit(process.returncode)
