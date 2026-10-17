@echo off
setlocal
cd /d "%~dp0"
python tools\setup_project.py
if errorlevel 1 (
  echo.
  echo A preparacao falhou. Copie o erro acima para continuarmos.
  pause
  exit /b 1
)
echo.
echo Preparacao concluida.
pause
