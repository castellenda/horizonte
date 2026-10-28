"""Local activation guidance, explicit browser choice, no policy installation."""
from pathlib import Path
import os
import json
import subprocess
import sys
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication,QDialog,QVBoxLayout,QLabel,QComboBox,QPushButton,QHBoxLayout
from .paths import root,known_folder,data_dir
from .i18n import locale

STRINGS={
'pt_BR':['Preparar extensão para navegador','1. Abra a página de extensões.\n2. Ative o Modo do desenvolvedor.\n3. Clique em Carregar sem compactação e selecione a pasta abaixo.\n4. No menu de extensões do navegador, fixe o ícone Horizonte.','Abrir página de extensões','Abrir pasta','Copiar caminho','Verificar conexão','Aguardando comunicação da extensão. Abra o popup no navegador.','Comunicação recebida da extensão nesta sessão.','Pasta copiada.','Não foi possível preparar o host.','Host preparado. A extensão ainda precisa ser ativada no navegador.'],
'en':['Prepare browser extension','1. Open the extensions page.\n2. Enable Developer mode.\n3. Choose Load unpacked and select the folder below.\n4. Pin Horizonte from the browser extensions menu.','Open extensions page','Open folder','Copy path','Check connection','Waiting for the extension. Open its popup in your browser.','Communication received from the extension in this session.','Folder copied.','Host setup failed.','Host prepared. The extension must still be activated in your browser.'],
'es':['Preparar extensión del navegador','1. Abre la página de extensiones.\n2. Activa el Modo de desarrollador.\n3. Elige Cargar descomprimida y selecciona la carpeta.\n4. Fija Horizonte desde el menú de extensiones.','Abrir página de extensiones','Abrir carpeta','Copiar ruta','Comprobar conexión','Esperando la extensión. Abre su popup en el navegador.','Comunicación recibida de la extensión en esta sesión.','Carpeta copiada.','No se pudo preparar el host.','Host preparado. Aún debes activar la extensión en el navegador.'],
'de':['Browser-Erweiterung vorbereiten','1. Öffne die Erweiterungsseite.\n2. Aktiviere den Entwicklermodus.\n3. Wähle Entpackte Erweiterung laden und den Ordner unten.\n4. Hefte Horizonte im Erweiterungsmenü an.','Erweiterungsseite öffnen','Ordner öffnen','Pfad kopieren','Verbindung prüfen','Warte auf die Erweiterung. Öffne ihr Popup im Browser.','Kommunikation von der Erweiterung in dieser Sitzung empfangen.','Ordner kopiert.','Host-Einrichtung fehlgeschlagen.','Host vorbereitet. Die Erweiterung muss noch im Browser aktiviert werden.']}

def extension_directory():return data_dir()/'companion/extension' if sys.platform=='darwin' and getattr(sys,'frozen',False) else root()/'companion/extension'

def browsers():
    if sys.platform == 'darwin':
        names = {'Brave': 'Brave Browser', 'Chrome': 'Google Chrome', 'Edge': 'Microsoft Edge'}
        return {name: next((base/(app+'.app')/'Contents/MacOS'/app for base in (Path('/Applications'), Path.home()/'Applications') if (base/(app+'.app')/'Contents/MacOS'/app).is_file()), None) for name, app in names.items()}
    local=known_folder('localappdata')
    relative={'Brave':'BraveSoftware/Brave-Browser/Application/brave.exe','Chrome':'Google/Chrome/Application/chrome.exe','Edge':'Microsoft/Edge/Application/msedge.exe'}
    bases=(Path(os.environ.get('ProgramFiles','C:/Program Files')),Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)')),local)
    return {name:next((base/part for base in bases if (base/part).is_file()),None) for name,part in relative.items()}

class CompanionAssistant(QDialog):
    def __init__(self,window):
        super().__init__(window);self.words=STRINGS[locale()];self.window=window
        self.setWindowTitle(self.words[0]);self.resize(560,430)
        box=QVBoxLayout(self);heading=QLabel(self.words[0]);heading.setObjectName('operationTitle');box.addWidget(heading)
        instructions=QLabel(self.words[1]);instructions.setWordWrap(True);box.addWidget(instructions)
        self.browser=QComboBox();self.installed=browsers()
        for name,path in self.installed.items():
            if path:self.browser.addItem(name)
        box.addWidget(self.browser)
        path=QLabel(str(extension_directory()));path.setWordWrap(True);path.setTextInteractionFlags(__import__('PySide6.QtCore',fromlist=['Qt']).Qt.TextInteractionFlag.TextSelectableByMouse);box.addWidget(path)
        for index,action in ((2,self.open_browser),(3,lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(extension_directory())))),(4,self.copy),(5,self.check)):
            button=QPushButton(self.words[index]);button.clicked.connect(action);box.addWidget(button)
        self.status=QLabel(self.words[6]);self.status.setWordWrap(True);box.addWidget(self.status)
        self.prepare_host()
    def prepare_host(self):
        if sys.platform == 'darwin':
            try:
                from companion.macos import install
                result = install()
                self.status.setText(self.words[10 if result['ok'] else 9])
            except (OSError, ValueError):
                self.status.setText(self.words[9])
            return
        executable=root()/'companion/HorizonteCompanionHost.exe'
        if executable.is_file():
            try:
                from companion.packaging import validate_target
                config=json.loads((executable.parent/'host_config.json').read_text(encoding='utf-8'))
                validate_target(extension_directory(),qa=config.get('qa') is True,host_name=config.get('qa_host'))
                result=subprocess.run([str(executable),'--register'],capture_output=True,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                self.status.setText(self.words[10 if result.returncode==0 else 9])
            except (OSError,ValueError,subprocess.TimeoutExpired):self.status.setText(self.words[9])
        else:self.status.setText(self.words[9])
    def open_browser(self):
        name=self.browser.currentText();path=self.installed.get(name)
        if path:subprocess.Popen([str(path),('brave' if name=='Brave' else 'edge' if name=='Edge' else 'chrome')+'://extensions/'])
    def copy(self):QApplication.clipboard().setText(str(extension_directory()));self.status.setText(self.words[8])
    def check(self):
        bridge=getattr(self.window,'companion_server',None)
        self.status.setText(self.words[7 if bridge and bridge.connections else 6])
    def confirm_connection(self):self.status.setText(self.words[7])
