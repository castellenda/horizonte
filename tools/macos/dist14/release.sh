# step: release
# Build, validate, package and install a macOS release from builds/dist14 (version from $V).
set -u; R=$PWD; V=${V:-1.0.2}; C=$R/candidates/macos-v1-0-1-r6/source; T=$C/tools/macos; HB=/opt/homebrew/opt/python@3.12/bin/python3.12
NAME=Horizon-v$V-candidate-001; APP="$R/builds/$NAME/Horizon Downloader.app"; REL=$R/releases/Horizon-Downloader-macOS-v$V; L=$R/logs/dist14/v$V; mkdir -p $L
fail(){ echo "STOP: $1"; exit 1; }
echo "$(date '+%H:%M:%S') == ffmpeg (rebuilds the compile trees the license step needs)"; zsh $T/dist14/build_ffmpeg.sh > $L/ffmpeg.log 2>&1 || fail ffmpeg
echo "$(date '+%H:%M:%S') == app"; HORIZONTE_RELEASE=$V HORIZONTE_BUILD_CANDIDATE=$NAME zsh $T/dist14/build_app.sh > $L/app.log 2>&1 || fail app; grep "above 14.0\|'ok'" $L/app.log
echo "$(date '+%H:%M:%S') == validation (isolated)"
( cd $T && HORIZONTE_PROJECT_ROOT=$R $HB -B validate_environment.py --app "$APP" --output $L/validation.json --private-host ) > $L/validation.out 2>&1
$HB -c "import json;r=json.load(open('$L/validation.json'));print('ok',r['ok'],r['checks'],r.get('error'))"
( cd /private/tmp && /usr/bin/sandbox-exec -f $R/logs/dist14/isolation.sb "$APP/Contents/MacOS/Horizon Downloader" $T/dist14/advanced_check.py ) > $L/advanced.out 2>&1; echo "advanced exit $?"
for m in test_r6_revisao test_r4_clip; do D=$(mktemp -d); QT_QPA_PLATFORM=offscreen DOWNLOADER_DATA=$D "$APP/Contents/MacOS/Horizon Downloader" $T/dist14/bundle_tests.py $C $L/bundle-tests --module $m > $L/$m.log 2>&1; echo "$m in bundle: exit $? $(grep '^Ran\|^OK\|^FAILED' $L/$m.log | tr '\n' ' ')"; done
echo "$(date '+%H:%M:%S') == real Short: installed app vs new build"
( cd /private/tmp && "/Applications/Horizon Downloader.app/Contents/MacOS/Horizon Downloader" $T/dist14/shorts_check.py $L/shorts-old installed ) > $L/shorts-old.json 2>&1; cat $L/shorts-old.json | head -12
( cd /private/tmp && DOWNLOADER_DATA=$L/shorts-state "$APP/Contents/MacOS/Horizon Downloader" $T/dist14/shorts_check.py $L/shorts-new new full ) > $L/shorts-new.json 2>&1; cat $L/shorts-new.json
echo "$(date '+%H:%M:%S') == licenses, audit, DMG"
export HORIZONTE_PROJECT_ROOT=$R HORIZONTE_APP_BUNDLE="$APP"
$HB -B $T/release_resources.py > $L/licenses.log 2>&1 && $HB -B $T/dist14/finalize_resources.py >> $L/licenses.log 2>&1 || fail licenses
$HB -B $T/audit_bundle.py | $HB -c "import json,sys;r=json.load(sys.stdin);print({k:r[k] for k in ('ok','max_min_os','min_info','native_count','signature')},r['errors'][:5])"
[ -e "$REL" ] && fail "release folder exists"
( cd $T && HORIZONTE_NO_ZIP=1 $HB -B package_release.py --app "$APP" --destination $REL ) > $L/package.log 2>&1 || fail package
cat $REL/SHA256SUMS.txt; ls -la $REL
echo "$(date '+%H:%M:%S') == install: waiting for the running Horizon to quit (Sair completamente)"
OLD="/Applications/Horizon Downloader.app"
for i in $(seq 1 8640); do pgrep -f "$OLD/Contents/MacOS/" >/dev/null || break; sleep 5; done
pgrep -f "$OLD/Contents/MacOS/" >/dev/null && fail "Horizon still running; nothing installed"
B="$R/backup/Horizon-app-before-v$V"; rm -rf "$B"; mkdir -p "$B"; mv "$OLD" "$B/" || fail "could not move the installed app"
ditto "$APP" "$OLD" && codesign --verify --deep --strict "$OLD" || { rm -rf "$OLD"; mv "$B/Horizon Downloader.app" "$OLD"; fail "install failed; previous version restored"; }
echo "installed $(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$OLD/Contents/Info.plist")"
open -a "$OLD"; sleep 25
( cd $T && HORIZONTE_PROJECT_ROOT=$R $HB -B validate_environment.py --app "$OLD" --output $L/installed.json ) > $L/installed.out 2>&1
$HB -c "import json;r=json.load(open('$L/installed.json'));print('installed ok',r['ok'],r['checks'],r.get('error'),r['evidence'].get('host',{}).get('app_version'))"
echo RELEASE_DONE
