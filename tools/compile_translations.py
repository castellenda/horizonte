"""Compile standard Qt Linguist catalogs from the reviewed four-language table."""
from pathlib import Path
import shutil,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
directory=ROOT/'translations';catalog={}
for line in '\n'.join(path.read_text(encoding='utf-8') for path in (directory/'catalog.tsv',directory/'advanced.tsv',directory/'review.tsv') if path.is_file()).splitlines():
    if not line:continue
    fields=[field.replace('\\n','\n') for field in line.split('¦')]
    assert len(fields)==4 and all(fields),line
    source,*translations=fields
    assert source not in catalog,source
    catalog[source]=translations
import PySide6
qt=Path(PySide6.__file__).parent
for index,language in enumerate(('en','es','de')):
    tree=ET.Element('TS',version='2.1',language=language,sourcelanguage='pt_BR')
    context=ET.SubElement(tree,'context');ET.SubElement(context,'name').text='Horizonte'
    for source,values in catalog.items():
        entry=ET.SubElement(context,'message');ET.SubElement(entry,'source').text=source;ET.SubElement(entry,'translation').text=values[index]
    ts=directory/('horizonte_'+language+'.ts');ET.ElementTree(tree).write(ts,encoding='utf-8',xml_declaration=True)
    tool=qt/'lrelease.exe' if (qt/'lrelease.exe').exists() else qt/'lrelease' if (qt/'lrelease').exists() else Path(shutil.which('pyside6-lrelease') or shutil.which('lrelease'))  # r5: also macOS/Linux
    subprocess.run([str(tool),str(ts),'-qm',str(ts.with_suffix('.qm'))],check=True)
for language in ('pt_BR','es','de'):
    path=qt/'translations'/('qtbase_'+language+'.qm')
    if path.exists():shutil.copy2(path,directory/path.name)
print('Compiled',len(catalog),'entries for each of three target languages.')
