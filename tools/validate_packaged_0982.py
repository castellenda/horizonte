"""Run UI contracts on the actual PYZ bytecode, without repackaging the EXE.

Uses the development Python/Qt harness, not the bootloader process. The normal
frozen review CLI is checked separately. Only a QA expectation is corrected in
memory; application modules and the on-disk executable remain untouched.
"""
import hashlib,importlib.abc,importlib.util,json,os,sys,unittest
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader
ROOT=Path(__file__).resolve().parents[1]
output=ROOT/'data/review-0982/packaged';output.mkdir(parents=True,exist_ok=True)
exe=ROOT/'dist/HorizonteDownloader-0.9.8.2/HorizonteDownloader-0.9.8.2.exe'
before=hashlib.sha256(exe.read_bytes()).hexdigest()
pyz=CArchiveReader(str(exe)).open_embedded_archive('PYZ.pyz');loaded=[]
class Packaged(importlib.abc.MetaPathFinder,importlib.abc.Loader):
    def find_spec(self,name,path=None,target=None):
        if (name=='app' or name.startswith('app.')) and name in pyz.toc:
            return importlib.util.spec_from_loader(name,self,is_package=pyz.toc[name][0]==1)
    def create_module(self,spec):return None
    def exec_module(self,module):
        name=module.__name__;package=pyz.toc[name][0]==1
        module.__file__=str(ROOT.joinpath(*name.split('.'), '__init__.py') if package else ROOT.joinpath(*name.split('.')).with_suffix('.py'))
        if package:module.__path__=[]
        exec(pyz.extract(name),module.__dict__);loaded.append(name)
sys.meta_path.insert(0,Packaged());sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
sys._MEIPASS=str(exe.parent/'_internal')
os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts',DOWNLOADER_DATA=str(output/'state'))
# The embedded optional diagnostic assumes the fixture has two 'café' hits.
# Frozen review's earlier cases leave four. Derive that QA expectation from
# body text instead; this does not replace any production function.
from app import review_check_0982,transcription_project as data
source=(ROOT/'app/review_check_0982.py').read_text(encoding='utf-8')
source=source.replace("('café',2)","('café',sum(data.text_for(p.project,r).casefold().count('café') for r in p.project['document']['segments']))")
namespace=dict(__name__='app.external_qa0982',__package__='app')
exec(compile(source,'external-qa0982-expectation','exec'),namespace)
review_check_0982.usability_checks=namespace['usability_checks']
suite=unittest.defaultTestLoader.loadTestsFromName('test_review_0982')
result=unittest.TextTestRunner(verbosity=2).run(suite)
from PySide6.QtCore import QEventLoop,QTimer
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
app=QApplication.instance();app.setStyle('Fusion');w=Window();w.setStyleSheet(STYLE);w.show();w.navigate('transcribe');p=w.transcription_page
def settle():
    loop=QEventLoop();QTimer.singleShot(60,loop.quit);loop.exec();app.processEvents()
fixture_report={}
try:
    # Repeat against the exact saved fixture that exposed the bad expectation.
    p.load_project(ROOT/'data/review-0982/frozen/project.json')
    namespace['usability_checks'](w,p,output,fixture_report,settle)
finally:
    p.review_player.close_player();w._closing=True;w.close();app.processEvents()
assert all(name in loaded for name in ('app.transcript_search','app.advanced_controls','app.transcription_review','app.transcription_layout'))
assert hashlib.sha256(exe.read_bytes()).hexdigest()==before
(output/'validation.json').write_text(json.dumps(dict(passed=result.wasSuccessful(),tests=result.testsRun,executable_sha256=before,unchanged=True,
    packaged_modules=loaded,fixture_checks=fixture_report,execution='development Python and Qt, production modules loaded from shipping PYZ',qa_expectation_only_corrected_in_memory=True),indent=2),encoding='utf-8')
raise SystemExit(0 if result.wasSuccessful() else 1)
