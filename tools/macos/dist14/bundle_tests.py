"""Run the R6 unit suite INSIDE the packaged app (its Python, Qt 6.9 and FFmpeg), one module per process.
Usage: "<app>/Contents/MacOS/Horizon Downloader" bundle_tests.py <source> <log dir>. The app package wins
over the source tree for `app`/`companion`; only `tests` comes from the source."""
import os, subprocess, sys, tempfile, time
from pathlib import Path
source, logs = Path(sys.argv[1]), Path(sys.argv[2]); logs.mkdir(parents=True, exist_ok=True)
if len(sys.argv) > 3 and sys.argv[3] == '--module':
    import unittest
    os.chdir(source); sys.path.append(str(source)); sys.path.append(str(source / 'tests'))
    import app; assert '/Contents/Resources/app/' in app.__file__, app.__file__
    suite = unittest.defaultTestLoader.loadTestsFromName('tests.' + sys.argv[4])
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
total = failed = 0; bad = []
for test in sorted((source / 'tests').glob('test_*.py')):
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', DOWNLOADER_DATA=tempfile.mkdtemp(prefix='hz-bt-'), HORIZON_REDUCE_MOTION='0')
    started = time.monotonic()
    r = subprocess.run([sys.executable, __file__, str(source), str(logs), '--module', test.stem], env=env,
                       capture_output=True, text=True, timeout=1200)
    (logs / (test.stem + '.log')).write_text(r.stdout + r.stderr)
    ran = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith('Ran ')]
    n = int(ran[-1].split()[1]) if ran else 0; total += n
    ok = r.returncode == 0 and ran
    if not ok: bad.append(test.stem)
    print(f'{test.stem:40s} {n:4d} {"OK" if ok else "FAIL(" + str(r.returncode) + ")"} {time.monotonic() - started:5.1f}s', flush=True)
print('TOTAL', total, 'tests; failing modules:', bad or 'none', flush=True)
