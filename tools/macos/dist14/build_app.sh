# step: app
# Assemble Horizon Downloader v1.0.1 for macOS 14+ from builds/dist14 and audit every native file.
set -euo pipefail
R=$PWD; C=${HORIZONTE_SOURCE:-$R/candidates/macos-v1-0-6/source}; NAME=${HORIZONTE_BUILD_CANDIDATE:-Horizon-v1.0.1-candidate-001}
export HORIZONTE_PROJECT_ROOT=$R HORIZONTE_DIST=$R/builds/dist14 HORIZONTE_RELEASE=${HORIZONTE_RELEASE:-1.0.1} HORIZONTE_BUILD_CANDIDATE=$NAME
APP="$R/builds/$NAME/Horizon Downloader.app"; HB=/opt/homebrew/opt/python@3.12/bin/python3.12
[ -e "$APP" ] && { echo "exists: $APP (choose a new candidate name)"; exit 3; }
# v1.0 evidence files the builder rewrites are kept aside, never lost.
for f in MACOS_V1_NATIVE_DEPENDENCIES.json; do [ -f logs/$f ] && [ ! -f logs/v1.0-$f ] && cp -p logs/$f logs/v1.0-$f; done
ls -la $C/models $C/data/diarization-095/models $C/data/diarization-095/cache/nltk 2>&1 | head -8
cd $C && $HB -B tools/macos/build_bundle.py; cd $R
echo "== audit"; HORIZONTE_APP_BUNDLE="$APP" $HB -B $C/tools/macos/audit_bundle.py > logs/dist14/audit-summary.json; cp logs/ENVIRONMENT_NATIVE_AUDIT.json logs/dist14/audit.json; $HB - <<'PY'
import json;r=json.load(open('logs/dist14/audit.json'))
print({k:r[k] for k in ('ok','max_min_os','min_info','native_count','signature','symlinks')},'errors:',r['errors'][:10])
key=lambda v:tuple(map(int,v.split('.')))
bad=[(n.get('rel') or n.get('path'),max(n['min_os'],key=key)) for n in r['native'] if n['min_os'] and key(max(n['min_os'],key=key))>(14,0)]
print('above 14.0:',len(bad),bad[:20])
PY
du -sh "$APP"; /usr/libexec/PlistBuddy -c 'Print :LSMinimumSystemVersion' -c 'Print :CFBundleShortVersionString' "$APP/Contents/Info.plist"
echo APP_DONE
