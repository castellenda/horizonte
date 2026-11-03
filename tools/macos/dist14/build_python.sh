# step: python
# python.org 3.12.10 framework (macOS 10.13+) + the three runtimes from wheels for macosx_14_0_arm64.
set -euo pipefail
B=$PWD/builds/dist14; W=$B/work; T=$PWD/candidates/macos-v1-0-1-r6/source/tools/macos/dist14
SRC=$PWD/source/RC6-macos; HB=/opt/homebrew/opt/python@3.12/bin/python3.12
echo "== python.org framework"; rm -rf $W/pypkg $B/python; pkgutil --expand-full $B/downloads/python-3.12.10-macos11.pkg $W/pypkg
ls $W/pypkg; F=$(find $W/pypkg -maxdepth 3 -path '*Python_Framework.pkg/Payload' -type d | head -1); echo "payload $F"; ls $F | head
mkdir -p $B/python; cp -R "$F" $B/python/Python.framework
V=$B/python/Python.framework/Versions/3.12; ls $V; lipo -archs $V/Python; otool -l $V/Python | awk '/minos/{print "minos",$2}' | sort -u
otool -L $V/lib/python3.12/lib-dynload/_ssl.cpython-312-darwin.so | tail -n +2
echo "== local patches in the current runtimes (files that differ from their wheel RECORD)"
$HB - <<'PY'
import base64,csv,hashlib,pathlib
src=pathlib.Path('source/RC6-macos')
for role,env in [('main','.venv'),('mlx','data/mlx-whisper/env'),('advanced','data/diarization-095/env')]:
    site=src/env/'lib/python3.12/site-packages';changed=[];owned=set()
    for rec in site.glob('*.dist-info/RECORD'):
        for row in csv.reader(rec.read_text().splitlines()):
            if not row:continue
            p=site/row[0];owned.add(row[0].split('/')[0])
            if len(row)>1 and row[1].startswith('sha256=') and p.is_file():
                d=base64.urlsafe_b64encode(hashlib.sha256(p.read_bytes()).digest()).rstrip(b'=').decode()
                if 'sha256='+d!=row[1]:changed.append(row[0])
    extra=sorted(x.name for x in site.iterdir() if x.name not in owned and not x.name.endswith(('.dist-info','__pycache__')) and x.name!='__pycache__')
    print(role,'patched files:',changed[:20],'| not from any wheel:',extra[:30])
PY
for role in main mlx advanced; do
  echo "== runtime $role"; S=$B/sites/$role/lib/python3.12/site-packages; rm -rf $B/sites/$role; mkdir -p $S
  $HB -m pip install --quiet --disable-pip-version-check --target $S --no-deps --only-binary=:all: --platform macosx_14_0_arm64 --python-version 3.12 --implementation cp --abi cp312 -r $T/requirements-$role.txt
  ls $S | wc -l
done
echo PYTHON_DONE
