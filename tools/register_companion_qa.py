"""Explicit QA-only registration. There is no production write code path."""
import argparse
import json
from pathlib import Path
import sys
import winreg
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from companion.identity import EXTENSION_ID
from companion.packaging import validate_target,host_for_config

PREFIXES=('Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge')
QA_NAME='com.horizonte.downloader.qa'


def read(key,view):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_READ|view) as handle:
            return winreg.QueryValueEx(handle,'')[0]
    except FileNotFoundError:return None


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args();root=args.directory.resolve();base=root/'companion'
    config=json.loads((base/'host_config.json').read_text(encoding='utf-8'))
    if config.get('qa') is not True:raise ValueError('QA-only application required')
    application=(base/config['application']).resolve()
    if application.parent!=root or not application.is_file():raise ValueError('Application outside QA directory')
    qa_name=host_for_config(config)
    validate_target(base/'extension',qa=True,host_name=config.get('qa_host'))
    host=base/'HorizonteCompanionHost.exe'
    if not host.is_file():raise ValueError('QA host missing')
    manifest=base/(qa_name+'.json')
    entries=[(prefix+'\\NativeMessagingHosts\\'+qa_name,view) for prefix in PREFIXES for view in (512,256)]
    stable=[(prefix+'\\NativeMessagingHosts\\'+name,view) for prefix in PREFIXES for view in (512,256) for name in ('com.horizonte.downloader','com.horizonte.downloader.qa','com.horizonte.downloader.qa0992','com.horizonte.downloader.qa0910','com.horizonte.downloader.qa091001','com.horizonte.downloader.qa091002') if name!=qa_name]
    before={(key,view):read(key,view) for key,view in stable}
    report={'applied':args.apply,'application':str(application),'qa_manifest':str(manifest),
            'writes':[{'key':key,'view':view,'before':read(key,view),'after':str(manifest)} for key,view in entries]}
    if args.apply:
        manifest.write_text(json.dumps(dict(name=qa_name,description='Horizonte Downloader Companion',path=str(host),type='stdio',allowed_origins=['chrome-extension://'+EXTENSION_ID+'/']),indent=2),encoding='utf-8')
        for key,view in entries:
            assert key.endswith('\\'+qa_name)
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key,0,winreg.KEY_WRITE|view) as handle:
                winreg.SetValueEx(handle,'',0,winreg.REG_SZ,str(manifest))
    report['stable_unchanged']=all(read(key,view)==value for (key,view),value in before.items())
    report['stable_values']=[{'key':key,'view':view,'value':value} for (key,view),value in before.items()]
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(report,indent=2),encoding='utf-8')
    if not report['stable_unchanged']:raise RuntimeError('Stable registration changed externally')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
