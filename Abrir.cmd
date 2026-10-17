@echo off
setlocal
cd /d "%~dp0"
if exist "dist\HorizonteDownloader-0.6\HorizonteDownloader-0.6.exe" (
 start "" "dist\HorizonteDownloader-0.6\HorizonteDownloader-0.6.exe"
 exit /b 0
)
echo A compilacao 0.6 ainda nao foi concluida. Consulte RELEASE-0.6.md.
pause
