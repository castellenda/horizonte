; Instalador do Horizonte para Windows (código compartilhado). Gerado pelo GitHub Actions:
;   ISCC /DAppVersion=1.0.6.1 /DSourceDir=..\..\dist\Horizonte-Downloader-1.0.6.1 /DOutputDir=..\..\instalador horizonte-windows.iss
; Instala por usuário (sem administrador), em pasta própria: não toca no RC6 instalado nem nos dados dele.
#ifndef AppVersion
  #define AppVersion "1.0.6.1"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\dist\Horizonte-Downloader-" + AppVersion
#endif
#ifndef OutputDir
  #define OutputDir "..\..\instalador"
#endif

[Setup]
AppId={{8C6F2B1E-5A3D-4E2B-9F61-1D0A6C4B7E10}
AppName=Horizonte Downloader
AppVersion={#AppVersion}
AppVerName=Horizonte Downloader {#AppVersion}
AppPublisher=Pedro Castellen
DefaultDirName={localappdata}\Programs\Horizonte Downloader
DefaultGroupName=Horizonte Downloader
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir={#OutputDir}
OutputBaseFilename=Horizonte-Downloader-{#AppVersion}-Setup
SetupIconFile=..\..\assets\horizonte.ico
UninstallDisplayIcon={app}\Horizonte Downloader.exe
Compression=lzma2/normal
SolidCompression=no
DiskSpanning=yes
DiskSliceSize=max
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\Horizonte Downloader"; Filename: "{app}\Horizonte Downloader.exe"
Name: "{userdesktop}\Horizonte Downloader"; Filename: "{app}\Horizonte Downloader.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Horizonte Downloader.exe"; Description: "Abrir o Horizonte agora"; Flags: nowait postinstall skipifsilent
