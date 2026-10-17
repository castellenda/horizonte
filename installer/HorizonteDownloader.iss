#define AppName "Horizonte Downloader"
#define AppVersion "0.8.1"
#define ExeName "HorizonteDownloader-0.8.1.exe"
#ifndef DistributionRoot
#define DistributionRoot "..\dist\HorizonteDownloader-0.8.1-r2"
#endif

[Setup]
AppId={{A49ECA4C-2D51-464B-B384-553BE5020810}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Horizonte Downloader
DefaultDirName={localappdata}\Programs\Horizonte Downloader 0.8.1
UsePreviousAppDir=no
UsePreviousGroup=no
DefaultGroupName=Horizonte Downloader 0.8.1
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19045
OutputDir=..\installer-output
OutputBaseFilename=HorizonteDownloader_Setup_0.8.1
SetupIconFile=..\assets\horizonte.ico
UninstallDisplayIcon={app}\{#ExeName}
UninstallDisplayName={#AppName}
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
DiskSpanning=yes
DiskSliceSize=1800000000
SlicesPerDisk=1
SetupLogging=yes
CloseApplications=yes
RestartApplications=no
VersionInfoVersion=0.8.1.0
VersionInfoProductName={#AppName}
VersionInfoDescription=Instalador do Horizonte Downloader
InfoBeforeFile=installer-info.txt

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na área de trabalho"; GroupDescription: "Atalhos:"; Flags: unchecked

[Files]
Source: "{#DistributionRoot}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\THIRD-PARTY.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Horizonte Downloader"; Filename: "{app}\{#ExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#ExeName}"
Name: "{autodesktop}\Horizonte Downloader 0.8.1"; Filename: "{app}\{#ExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#ExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#ExeName}"; Description: "Abrir o Horizonte Downloader"; Flags: nowait postinstall skipifsilent

; No UninstallDelete: only installed files are removed. Downloads and AppData stay.

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Probe: String;
begin
  Result := '';
  if not ForceDirectories(ExpandConstant('{app}')) then
  begin
    Result := 'Esta pasta não permite instalação para seu usuário. Escolha uma pasta dentro de seus dados locais (LocalAppData).';
    Exit;
  end;
  Probe := AddBackslash(ExpandConstant('{app}')) + '.horizonte-install-probe.tmp';
  if FileExists(Probe) then
  begin
    Result := 'Não foi possível testar a pasta de instalação. Tente novamente.';
    Exit;
  end;
  if not SaveStringToFile(Probe, '', False) then
    Result := 'Acesso negado à pasta selecionada. Escolha uma pasta gravável dentro de LocalAppData.'
  else
    DeleteFile(Probe);
end;
