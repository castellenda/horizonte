#define AppName "Horizonte Downloader"
#define AppVersion "0.9.9.1"
#define ExeName "HorizonteDownloader-0.9.9.1.exe"
#ifndef DistributionRoot
#define DistributionRoot "..\dist\HorizonteDownloader-0.9.9.1"
#endif

[Setup]
AppId={code:InstallId}
UsePreviousLanguage=no
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Horizonte Downloader
DefaultDirName={code:InstallDirectory}
UsePreviousAppDir=yes
DefaultGroupName={code:InstallGroup}
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19045
OutputDir=..\distribuicao-0.9.9.1
OutputBaseFilename=HorizonteDownloader-Setup-0.9.9.1
SetupIconFile=..\assets\horizonte.ico
UninstallDisplayIcon={app}\{#ExeName}
UninstallDisplayName={#AppName} {#AppVersion}
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
DiskSpanning=no
SetupLogging=yes
CloseApplications=no
RestartApplications=no
VersionInfoVersion=0.9.9.1
VersionInfoProductName={#AppName}
VersionInfoDescription=Instalador do Horizonte Downloader
InfoBeforeFile=installer-info-0.9.9.1.txt

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na área de trabalho"; GroupDescription: "Atalhos:"; Flags: unchecked

[Files]
Source: "{#DistributionRoot}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\THIRD-PARTY.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Horizonte Downloader"; Filename: "{app}\{#ExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{code:InstallGroup}"; Filename: "{app}\{#ExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#ExeName}"; Description: "Abrir o Horizonte Downloader"; Flags: nowait postinstall skipifsilent

; Explicit installed files only: user data, queues and downloaded media are kept.
[UninstallDelete]
Type: files; Name: "{app}\companion\com.horizonte.downloader.json"
Type: files; Name: "{app}\companion\com.horizonte.downloader.qa.json"

[Code]
function IsQA: Boolean;
begin
  Result := ExpandConstant('{param:HORIZONTEQA|0}') = '1';
end;

function InstallId(Param: String): String;
begin
  Result := 'HorizonteDownloader.Private';
  if IsQA then Result := Result + '.QA0991';
end;

function InstallGroup(Param: String): String;
begin
  Result := 'Horizonte Downloader';
  if IsQA then Result := Result + ' QA 0.9.9.1';
end;

function InstallDirectory(Param: String): String;
begin
  Result := ExpandConstant('{localappdata}\Programs\') + InstallGroup('');
end;

function RunningComponents: Boolean;
var
  Locator, Service, Items, Item: Variant;
  I: Integer;
  Name, Path: String;
begin
  Result := False;
  try
    Locator := CreateOleObject('WbemScripting.SWbemLocator');
    Service := Locator.ConnectServer('', 'root\CIMV2');
    Items := Service.ExecQuery('SELECT Name, ExecutablePath FROM Win32_Process WHERE Name LIKE ''HorizonteDownloader-0.9%.exe'' OR Name = ''HorizonteCompanionHost.exe''');
    for I := 0 to Items.Count - 1 do
    begin
      Item := Items.ItemIndex(I);
      if not IsQA then Result := True
      else if not VarIsNull(Item.ExecutablePath) then
      begin
        Path := Item.ExecutablePath;
        Path := Lowercase(Path);
        if Pos(Lowercase(AddBackslash(ExpandConstant('{app}'))), Path) = 1 then Result := True;
      end;
      if Result then Exit;
    end;
  except
    // Fail closed rather than replacing a possibly active application.
    Result := True;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if RunningComponents then
    Result := 'Feche o Horizonte Downloader e o popup do Companion no navegador, aguarde terminar os downloads e tente novamente. Nenhum processo será encerrado automaticamente.';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    if IsQA then
      if not SaveStringToFile(ExpandConstant('{app}\companion\extension\native-target.js'), 'export const host="com.horizonte.downloader.qa";', False) then
        RaiseException('Failed to prepare isolated QA extension target.');
      if not SaveStringToFile(ExpandConstant('{app}\companion\host_config.json'), '{"application":"../HorizonteDownloader-0.9.9.1.exe","qa":true}', False) then
        RaiseException('Não foi possível configurar a instalação isolada de teste.');
    if not Exec(ExpandConstant('{app}\companion\HorizonteCompanionHost.exe'), '--register', ExpandConstant('{app}\companion'), SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
      RaiseException('Não foi possível registrar o Companion. Abra Configurações > Instalar Companion para reparar.');
  end;
end;

function InitializeUninstall: Boolean;
begin
  Result := not RunningComponents;
  if not Result then
    MsgBox('Feche o Horizonte e o popup do Companion antes de desinstalar. Seus downloads e dados serão preservados.', mbInformation, MB_OK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Code: Integer;
begin
  if CurUninstallStep = usUninstall then
    if not Exec(ExpandConstant('{app}\companion\HorizonteCompanionHost.exe'), '--unregister', ExpandConstant('{app}\companion'), SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
      RaiseException('Não foi possível remover o registro do Companion com segurança. Tente novamente.');
end;
