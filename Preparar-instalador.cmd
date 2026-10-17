@echo off
setlocal
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; try { $compilerRoot=Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6'; $compiler=Join-Path $compilerRoot 'ISCC.exe'; if (Test-Path -LiteralPath $compiler) { Write-Host 'Inno Setup ja esta instalado.'; exit 0 }; $download=Join-Path $env:TEMP ('Horizonte-Inno-'+[guid]::NewGuid().ToString('N')+'.exe'); Write-Host 'Baixando Inno Setup oficial...'; Invoke-WebRequest -Uri 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_3/innosetup-6.7.3.exe' -OutFile $download -TimeoutSec 120; $signature=Get-AuthenticodeSignature -LiteralPath $download; if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Pyrsys B\.V\.') { throw 'A assinatura oficial nao foi validada. Instalacao interrompida.' }; Write-Host 'Assinatura validada. Instalando para este usuario...'; $arguments=@('/CURRENTUSER','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/NOICONS',('/DIR='+[char]34+$compilerRoot+[char]34)); $process=Start-Process -FilePath $download -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru; if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $compiler)) { throw ('Falha na instalacao, codigo '+$process.ExitCode) }; Remove-Item -LiteralPath $download; Write-Host 'Inno Setup instalado com sucesso.'; Write-Host $compiler; Write-Host 'Volte a conversa para continuarmos o instalador do Horizonte.' } catch { Write-Host ('Erro: '+$_.Exception.Message); exit 1 }"
if errorlevel 1 (
 echo.
 echo A preparacao falhou. Envie a mensagem exibida para continuarmos.
 pause
 exit /b 1
)
echo.
pause
