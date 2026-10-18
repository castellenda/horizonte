"""User-authorized cold-start test; selective state protection + finally restore."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import time
import uuid

ROOT=Path(__file__).resolve().parents[1]
LOGICAL_STATE=Path('C:/Users/phcbr/AppData/Local/Horizonte Downloader 0.9').resolve()
# MSIX Codex may virtualize LocalAppData for its child processes. Resolve the
# actual two existing files and require a single, explicitly checked parent.
STATE=(LOGICAL_STATE/'multi-downloads.json').resolve().parent
ALLOWED={LOGICAL_STATE,Path('C:/Users/phcbr/AppData/Local/Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Local/Horizonte Downloader 0.9').resolve()}
assert STATE in ALLOWED and (LOGICAL_STATE/'downloads.sqlite3').resolve().parent==STATE
BASE=ROOT/'data/companion-0.9.3'/('normal-preserved-'+uuid.uuid4().hex)
EXE=(Path(os.environ.get('HORIZONTE_TEST_INSTALL_ROOT',ROOT/'dist/HorizonteDownloader-0.9.3'))/'HorizonteDownloader-0.9.3.exe').resolve()
WINDOWS=Path(os.environ.get('SystemRoot','C:/Windows'))
FILES=('multi-downloads.json','downloads.sqlite3')

def processes():
    result=subprocess.run([str(WINDOWS/'System32/WindowsPowerShell/v1.0/powershell.exe'),'-NoProfile','-Command',
        "@(Get-CimInstance Win32_Process | Where-Object {$_.Name -like 'HorizonteDownloader*'} | Select-Object ProcessId,ExecutablePath) | ConvertTo-Json -Compress"],capture_output=True,text=True,check=True)
    value=json.loads(result.stdout or '[]')
    return value if isinstance(value,list) else [value]

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def rows(path,table):
    db=sqlite3.connect(path)
    try:
        cursor=db.execute('SELECT * FROM '+table)
        names=[x[0] for x in cursor.description]
        return [dict(zip(names,row)) for row in cursor]
    finally:db.close()

def main():
    if processes():raise RuntimeError('Close Horizonte before the cold-start test; no data changed.')
    BASE.mkdir(parents=True)
    original={}
    for name in FILES:
        source=(STATE/name).resolve()
        assert source.parent==STATE and source.is_file()
        shutil.copy2(source,BASE/name);original[name]=digest(source)
    (BASE/'original-hashes.json').write_text(json.dumps(original),encoding='utf-8')
    result=None;failure=None;restored=False
    try:
        temporary=STATE/'companion-local-test.tmp'
        temporary.write_text(json.dumps(dict(schema=1,items=[],external_receipts={})),encoding='utf-8')
        os.replace(temporary,STATE/'multi-downloads.json')
        db=sqlite3.connect(STATE/'downloads.sqlite3')
        try:
            for key,value in dict(destination=str(BASE/'exports'),companion_auto_start='1',queue_user_paused='0').items():
                db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(key,value))
            db.commit()
        finally:db.close()
        subprocess.run([shutil.which('node'),str(ROOT/'tools/validate_companion_browser_093.mjs'),
            'C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe','--normal-closed','--no-popup'],cwd=ROOT,check=True,timeout=150)
        result=json.loads((ROOT/'data/companion-0.9.3/normal-closed-latest.json').read_text())
    except BaseException as exc:
        failure=exc
    finally:
        # Only this newly launched, exact candidate may be terminated. No other
        # running application is closed; the test refuses to start if one exists.
        for process in processes():
            if Path(process.get('ExecutablePath') or '').resolve()!=EXE:
                raise RuntimeError('Unexpected Horizonte process; protected originals are in '+str(BASE))
            subprocess.run([str(WINDOWS/'System32/taskkill.exe'),'/PID',str(process['ProcessId']),'/T','/F'],capture_output=True,check=True)
        deadline=time.monotonic()+8
        while processes() and time.monotonic()<deadline:time.sleep(.1)
        if processes():raise RuntimeError('Candidate still running; originals preserved in '+str(BASE))
        current=json.loads((STATE/'multi-downloads.json').read_text())
        unknown=[item for item in current['items'] if not item['url'].startswith('http://127.0.0.1:') or '/watch/closed-normal' not in item['url']]
        # Never overwrite concurrent user additions. Preserve both states if
        # someone used the app while the explicit test was running.
        if unknown:
            shutil.copy2(STATE/'multi-downloads.json',BASE/'concurrent-queue.json')
            shutil.copy2(STATE/'downloads.sqlite3',BASE/'concurrent-store.sqlite3')
            raise RuntimeError('Concurrent user records detected; both copies preserved in '+str(BASE))
        for table in ('history','downloads'):
            previous=rows(BASE/'downloads.sqlite3',table)
            remaining=[row for row in rows(STATE/'downloads.sqlite3',table) if not str(row.get('path','')).startswith(str(BASE/'exports'))]
            if previous!=remaining:raise RuntimeError('Concurrent history changes; protected originals in '+str(BASE))
        for name in FILES:
            destination=(STATE/name).resolve();assert destination.parent==STATE
            temporary=STATE/(name+'.restore-'+uuid.uuid4().hex)
            shutil.copy2(BASE/name,temporary);os.replace(temporary,destination)
            assert digest(destination)==original[name],'State restoration hash mismatch'
        restored=True
        (ROOT/'data/companion-0.9.3/normal-restoration.json').write_text(json.dumps(dict(restored=restored,files=original,protection_directory=str(BASE),cold_start_passed=bool(result and result.get('passed'))),indent=2),encoding='utf-8')
    if failure:raise failure
    print(json.dumps(dict(cold_start_passed=result['passed'],restored=restored,pid=result['pid'])))

if __name__=='__main__':main()
