"""Install the newly source-compiled EXE into this candidate's verified resources."""
import json,shutil,time
from pathlib import Path
from packaging_runtime import deduplicate_gpu,sha
ROOT=Path(__file__).resolve().parent.parent
source=ROOT/'build-code/transcription-code-only/HorizonteDownloader-0.6.exe'
assert source.is_file()
log=(ROOT/'build-inno-v06.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'Compressing:' in log,'Initial packaging did not start.'
# The first packaging process was stopped through its owned execution session.
# Preserve its partial output instead of deleting it.
old=ROOT/'installer-output-test';preserved=ROOT/('installer-output-preserved-'+str(time.time_ns()))
assert old.resolve().parent==ROOT.resolve() and preserved.resolve().parent==ROOT.resolve() and not preserved.exists()
shutil.move(str(old),str(preserved))
manifest=json.loads((ROOT/'installer/payload-manifest.json').read_text(encoding='utf-8'))
removed=[]
for relative in ('dist/HorizonteDownloader-0.6','build-installer/HorizonteDownloader-0.6','installer/payload'):
    directory=ROOT/relative;assert directory.resolve().is_relative_to(ROOT.resolve())
    shutil.copy2(source,directory/source.name)
    removed=deduplicate_gpu(directory)
    print(relative,'deduplicated:',removed)
manifest=[entry for entry in manifest if entry['file'] not in {'_internal/'+name for name in removed}]
for entry in manifest:
    if entry['file']==source.name:entry.update(bytes=source.stat().st_size,sha256=sha(source))
(ROOT/'installer/payload-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Code update finalized; previous candidate preserved. Rebuild installer using --reuse-payload.')
