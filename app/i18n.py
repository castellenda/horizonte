"""Qt Linguist catalogs and live presentation-only language changes."""
import re,sys
from pathlib import Path
from PySide6.QtCore import QCoreApplication,QLibraryInfo,QTranslator
from PySide6.QtWidgets import QAbstractButton,QComboBox,QLabel,QLineEdit,QPlainTextEdit,QTableWidget,QWidget
LANGUAGES=(('pt_BR','Português (Brasil)'),('en','English'),('es','Español'),('de','Deutsch'))
_locale='pt_BR';_translators=[]
_base=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))/'translations'
CATALOG={}
for line in '\n'.join(path.read_text(encoding='utf-8') for path in (_base/'catalog.tsv',_base/'advanced.tsv',_base/'review.tsv') if path.is_file()).splitlines():
    if not line:continue
    source,en,es,de=(part.replace('\\n','\n') for part in line.split('¦'))
    CATALOG[source]={'en':en,'es':es,'de':de}

def locale():return _locale

def set_locale(value):
    global _locale,_translators
    if value not in dict(LANGUAGES):value='pt_BR'
    app=QCoreApplication.instance()
    if app:
        for translator in _translators:app.removeTranslator(translator)
    _translators=[];_locale=value
    if not app:return
    native=QTranslator(app)
    for directory in (_base,Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))):
        if native.load('qtbase_'+value,str(directory)):
            app.installTranslator(native);_translators.append(native);break
    if value!='pt_BR':
        translator=QTranslator(app)
        if not translator.load('horizonte_'+value,str(_base)):
            raise RuntimeError('Missing interface translation catalog: '+value)
        app.installTranslator(translator);_translators.append(translator)

def tr(source):
    return QCoreApplication.translate('Horizonte',source) if QCoreApplication.instance() else CATALOG.get(source,{}).get(_locale,source)

def _replace_fragments(text,mapping):
    if text in mapping:return mapping[text]
    if text.startswith('Traceback (most recent call last)'):return text
    path=re.search(r'(?:[A-Za-z]:[\\/]|https?://|\\\\)',text,re.IGNORECASE)
    if path:return _replace_fragments(text[:path.start()],mapping)+text[path.start():]
    # External titles, paths and user text never pass through this function.
    # Fragments only cover application-owned progress and error sentences.
    keys=[key for key in mapping if len(key)>=10 and (' ' in key or '\n' in key) and mapping[key]!=key]
    if not keys:return text
    expression=re.compile('|'.join(re.escape(key) for key in sorted(keys,key=len,reverse=True)))
    return expression.sub(lambda match:mapping[match.group()],text)

def message(text):
    text=str(text)
    if _locale=='pt_BR':return text
    return _replace_fragments(text,{source:values[_locale] for source,values in CATALOG.items()})

def canonical(text,language):
    if language=='pt_BR':return text
    return _replace_fragments(text,{values[language]:source for source,values in CATALOG.items()})

def retranslate_tree(root,old_locale):
    """Update existing widgets without replacing pages or changing item data."""
    for widget in [root]+root.findChildren(QWidget):
        state=getattr(widget,'_language_sources',{});widget._language_sources=state
        properties=[] if widget.property('i18n_verbatim') else ['toolTip','accessibleName']
        if isinstance(widget,(QLabel,QAbstractButton)) and not widget.property('i18n_verbatim'):properties.append('text')
        if isinstance(widget,(QLineEdit,QPlainTextEdit)):properties.append('placeholderText')
        for prop in properties:
            current=str(widget.property(prop) or '')
            if not current or re.match(r'^(?:[A-Za-z]:[\\/]|https?://)',current):continue
            previous=state.get(prop)
            source=previous[0] if previous and previous[1]==current else canonical(current,old_locale)
            rendered=message(source);state[prop]=(source,rendered);widget.setProperty(prop,rendered)
        if isinstance(widget,QComboBox):
            if widget.property('i18n_native_names'):continue
            blocked=widget.blockSignals(True)
            for index in range(widget.count()):
                key=('item',index);current=widget.itemText(index);previous=state.get(key)
                source=previous[0] if previous and previous[1]==current else canonical(current,old_locale)
                rendered=message(source);state[key]=(source,rendered);widget.setItemText(index,rendered)
            widget.blockSignals(blocked)
        if isinstance(widget,QTableWidget):
            blocked=widget.blockSignals(True)
            for index in range(widget.columnCount()):
                item=widget.horizontalHeaderItem(index)
                if item:item.setText(message(canonical(item.text(),old_locale)))
            for row in range(widget.rowCount()):
                for column in range(widget.columnCount()):
                    item=widget.item(row,column)
                    if column in (widget.property('i18n_external_columns') or []):continue
                    if item and item.text() in (CATALOG if old_locale=='pt_BR' else {v[old_locale] for v in CATALOG.values()}):
                        # Playlist/video titles are application-independent data.
                        if widget.columnCount()==4 and column==2:continue
                        item.setText(message(canonical(item.text(),old_locale)))
            widget.blockSignals(blocked)
