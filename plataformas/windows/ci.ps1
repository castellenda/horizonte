# Passos do build do Windows no GitHub Actions. Fica aqui (e não no workflow) para poder ser ajustado sem
# mexer em .github/workflows — que só o dono do repositório consegue editar.
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path "$PSScriptRoot\..\..")

Write-Host '== Dependências'
python -m pip install --upgrade pip
pip install -r plataformas/windows/requirements-windows.txt
if ($LASTEXITCODE) { throw 'pip falhou' }

$v = python -c "from app.version import WINDOWS_VERSION as v; print(v)"
"v=$v" | Out-File -Append -Encoding utf8 $env:GITHUB_OUTPUT
Write-Host "== Versão $v"

Write-Host '== Testes (relatório; não bloqueiam o build nesta fase)'
New-Item -ItemType Directory -Force relatorio | Out-Null
$ErrorActionPreference = 'Continue'
python -m unittest discover -s tests -t . *> relatorio/testes-windows.txt
"saída $LASTEXITCODE" | Out-File -Append -Encoding utf8 relatorio/testes-windows.txt
$ErrorActionPreference = 'Stop'
Select-String -Path relatorio/testes-windows.txt -Pattern '^(FAIL|ERROR):' | Select-Object -First 60 | ForEach-Object { $_.Line }
Get-Content relatorio/testes-windows.txt -Tail 5

Write-Host '== FFmpeg e Node'
New-Item -ItemType Directory -Force bin | Out-Null
Invoke-WebRequest https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip -OutFile ffmpeg.zip
Expand-Archive ffmpeg.zip -DestinationPath ffmpeg-x -Force
Copy-Item (Get-ChildItem ffmpeg-x -Recurse -Filter ffmpeg.exe | Select-Object -First 1).FullName bin\
Copy-Item (Get-ChildItem ffmpeg-x -Recurse -Filter ffprobe.exe | Select-Object -First 1).FullName bin\
Copy-Item (Get-Command node).Source bin\node.exe     # o Node que já vem na máquina do GitHub (yt-dlp/YouTube)
& bin\ffmpeg.exe -version | Select-Object -First 1
& bin\node.exe --version

if ($env:MODELO -ne 'false') {
  Write-Host '== Modelo de transcrição (Whisper Turbo, mesma revisão do RC6)'
  python -c "from huggingface_hub import snapshot_download as d; d('mobiuslabsgmbh/faster-whisper-large-v3-turbo', revision='0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf', local_dir='models/whisper-turbo')"
  if ($LASTEXITCODE) { throw 'download do modelo falhou' }
  Remove-Item -Recurse -Force models\whisper-turbo\.cache -ErrorAction SilentlyContinue
}

Write-Host '== Gerar o app'
python plataformas/windows/build_windows.py
if ($LASTEXITCODE) { throw 'build falhou' }

Write-Host '== O app abre?'
$exe = "dist\Horizonte-Downloader-$v\Horizonte Downloader.exe"
$env:DOWNLOADER_DATA = "$PWD\smoke-data"
$p = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 30
if ($p.HasExited) {
  Get-ChildItem smoke-data -Recurse -Filter *.log -ErrorAction SilentlyContinue | ForEach-Object { Get-Content $_.FullName -Tail 40 }
  throw "O app fechou sozinho (código $($p.ExitCode))"
}
Stop-Process -Id $p.Id -Force
Remove-Item Env:DOWNLOADER_DATA
Write-Host 'O app ficou aberto 30 s sem erro.'

Write-Host '== Instalador (Inno Setup)'
choco install innosetup -y --no-progress | Out-Null
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" /Q "/DAppVersion=$v" plataformas\windows\horizonte-windows.iss
if ($LASTEXITCODE) { throw 'Inno Setup falhou' }
Get-ChildItem instalador | Format-Table Name, Length
