#define AppName "Horizonte Downloader"
#define AppVersion "1.0.0 RC3"
#define ExeName "HorizonteDownloader-1.0.0.3.exe"
#ifndef OutputRoot
  #error OutputRoot is required
#endif
[Setup]
AppId=HorizonteDownloader.Private.RC3
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Horizonte Downloader
DefaultDirName={localappdata}\Programs\Horizonte Downloader 1.0 RC3
DefaultGroupName=Horizonte Downloader 1.0 RC3
UsePreviousAppDir=yes
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19045
OutputDir={#OutputRoot}
OutputBaseFilename=HorizonteDownloader-1.0.0-RC3-Setup
SetupIconFile=..\assets\horizonte.ico
UninstallDisplayIcon={app}\{#ExeName}
UninstallDisplayName={#AppName} {#AppVersion}
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
MergeDuplicateFiles=yes
LZMANumBlockThreads=4
DiskSpanning=yes
DiskSliceSize=1800000000
SlicesPerDisk=1
SetupLogging=yes
CloseApplications=no
RestartApplications=no
VersionInfoVersion=1.0.0.3
VersionInfoProductName={#AppName}
VersionInfoDescription=Horizonte Downloader 1.0.0 Release Candidate 1
InfoBeforeFile=installer-info-rc3.txt

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "companion"; Description: "Preparar Companion para Brave, Chrome e Edge"; GroupDescription: "Integração do navegador:"; Check: CanRegisterCompanion
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"; Flags: unchecked
Name: "startup"; Description: "Iniciar com o Windows (oculto na bandeja)"; GroupDescription: "Inicialização:"; Flags: unchecked

[Files]
#include "payload-rc3.iss"
Source: "prerequisites\VC_redist.x64.exe"; Flags: dontcopy

[Icons]
Name: "{group}\Horizonte Downloader 1.0 RC3"; Filename: "{app}\{#ExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#ExeName}"
Name: "{autodesktop}\Horizonte Downloader 1.0 RC3"; Filename: "{app}\{#ExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "HorizonteDownloaderRC3"; ValueData: """{app}\{#ExeName}"" --background"; Tasks: startup; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#ExeName}"; Description: "Abrir Horizonte Downloader 1.0 RC3"; Flags: nowait postinstall skipifsilent

; No wildcard removal: personal media and AppData are never removed.
[UninstallDelete]
Type: files; Name: "{app}\companion\com.horizonte.downloader.json"

[Code]
const HostKey = 'Software\BraveSoftware\Brave-Browser\NativeMessagingHosts\com.horizonte.downloader';
function Prefix(Index: Integer): String;
begin
  case Index of
    0: Result := 'Software\Google\Chrome';
    1: Result := 'Software\BraveSoftware\Brave-Browser';
    2: Result := 'Software\Microsoft\Edge';
  end;
end;

function CanRegisterCompanion: Boolean;
var I: Integer; Current, Expected: String;
begin
  Result := True;
  Expected := ExpandConstant('{app}\companion\com.horizonte.downloader.json');
  for I := 0 to 2 do begin
    if RegQueryStringValue(HKCU64, Prefix(I)+'\NativeMessagingHosts\com.horizonte.downloader','',Current) then
      if CompareText(Current,Expected) <> 0 then Result := False;
    if RegQueryStringValue(HKCU32, Prefix(I)+'\NativeMessagingHosts\com.horizonte.downloader','',Current) then
      if CompareText(Current,Expected) <> 0 then Result := False;
  end;
end;

function RunningInstalledComponents: Boolean;
var Locator, Service, Items, Item: Variant; I: Integer; P: String;
begin
  Result := False;
  try
    Locator := CreateOleObject('WbemScripting.SWbemLocator');
    Service := Locator.ConnectServer('', 'root\CIMV2');
    Items := Service.ExecQuery('SELECT ExecutablePath FROM Win32_Process');
    for I := 0 to Items.Count-1 do begin
      Item := Items.ItemIndex(I);
      if not VarIsNull(Item.ExecutablePath) then begin
        P := Item.ExecutablePath;
        if (Pos(Lowercase(AddBackslash(ExpandConstant('{app}'))),Lowercase(P))=1) and (Pos('unins',Lowercase(ExtractFileName(P)))<>1) then begin Result := True; Exit; end;
      end;
    end;
  except Result := True; end;
end;

function VCRuntimeReady: Boolean;
var MS, LS: Cardinal;
begin
  Result := FileExists(ExpandConstant('{sys}\msvcp140.dll')) and
    GetVersionNumbers(ExpandConstant('{sys}\vcruntime140.dll'),MS,LS);
  if Result then Result := MS >= 917544; {14.40}
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var ResultCode: Integer; Probe: String; Rec: TFindRec; Found, Marker: Boolean; Text: AnsiString;
begin
  Result := '';
  if Length(ExpandConstant('{app}'))>86 then begin Result := 'O caminho escolhido e muito longo para algumas bibliotecas. Escolha uma pasta de instalacao mais curta (ate 86 caracteres).'; Exit; end;
  if RunningInstalledComponents then begin
    Result := 'O Horizonte desta pasta ainda está aberto ou processando tarefas. Conclua as operações e use Sair completamente antes de instalar. Nenhum processo será encerrado pelo Setup.'; Exit;
  end;
  if DirExists(ExpandConstant('{app}')) then begin
    Marker := FileExists(ExpandConstant('{app}\installation.json'));
    if Marker then begin
      if not LoadStringFromFile(ExpandConstant('{app}\installation.json'),Text) or (Pos('1.0.0-rc3',String(Text))=0) then begin
        Result := 'Esta pasta pertence a outra instalação. Escolha uma pasta nova para preservar a versão existente.'; Exit;
      end;
    end else begin
      Found := False;
      if FindFirst(ExpandConstant('{app}\*'),Rec) then begin
        try
          repeat
            if (Rec.Name<>'.') and (Rec.Name<>'..') then Found := True;
          until not FindNext(Rec);
        finally FindClose(Rec); end;
      end;
      if Found then begin Result := 'A pasta escolhida já contém arquivos. Selecione uma pasta vazia para esta candidata.'; Exit; end;
    end;
  end;
  if WizardIsTaskSelected('companion') and not CanRegisterCompanion then begin
    Result := 'Já existe um host Companion de outra instalação. O registro foi preservado. Desmarque a preparação do Companion para instalar a RC separadamente.'; Exit;
  end;
  if not VCRuntimeReady then begin
    ExtractTemporaryFile('VC_redist.x64.exe');
    if not ShellExec('runas',ExpandConstant('{tmp}\VC_redist.x64.exe'),'/install /passive /norestart','',SW_SHOW,ewWaitUntilTerminated,ResultCode) then begin
      Result := 'O Microsoft Visual C++ x64 é necessário. Autorize sua instalação ou instale o pré-requisito Microsoft antes de continuar.'; Exit;
    end;
    if (ResultCode <> 0) and (ResultCode <> 3010) and (ResultCode <> 1638) then begin
      Result := 'A instalação do Microsoft Visual C++ não concluiu (código '+IntToStr(ResultCode)+').'; Exit;
    end;
    NeedsRestart := ResultCode=3010;
  end;
  if not ForceDirectories(ExpandConstant('{app}')) then begin Result := 'Escolha uma pasta gravável pelo seu usuário.'; Exit; end;
  Probe := ExpandConstant('{app}\.install-write-probe');
  if FileExists(Probe) then begin Result := 'Arquivo de verificação já existe; escolha outra pasta.'; Exit; end;
  if not SaveStringToFile(Probe,'',False) then Result := 'A pasta selecionada não permite gravação.'
  else DeleteFile(Probe);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var Code: Integer;
begin
  if (CurStep=ssPostInstall) and WizardIsTaskSelected('companion') then begin
    if not CanRegisterCompanion then RaiseException('Registro Companion existente foi preservado.');
    if not Exec(ExpandConstant('{app}\companion\HorizonteCompanionHost.exe'),'--register',ExpandConstant('{app}\companion'),SW_HIDE,ewWaitUntilTerminated,Code) or (Code<>0) then
      RaiseException('Não foi possível preparar o Companion. Consulte o guia de instalação.');
  end;
end;

function InitializeUninstall: Boolean;
begin
  Result := not RunningInstalledComponents;
  if not Result then MsgBox('Conclua as tarefas e saia completamente do Horizonte desta pasta antes de desinstalar. Seus arquivos serão preservados.',mbInformation,MB_OK);
end;

procedure CurUninstallStepChanged(CurStep: TUninstallStep);
var Code: Integer;
begin
  if CurStep=usUninstall then begin
    if not Exec(ExpandConstant('{app}\companion\HorizonteCompanionHost.exe'),'--unregister',ExpandConstant('{app}\companion'),SW_HIDE,ewWaitUntilTerminated,Code) or (Code<>0) then
      RaiseException('Falha ao conferir o registro Companion. Desinstalação interrompida para proteger a integração.');
  end;
end;
