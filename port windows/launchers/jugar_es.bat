@echo off
setlocal
cd /d "%~dp0"
set "RENPY_LANGUAGE=spanish"
set "LF_GAME_EXE="
for %%F in ("%~dp0*.exe") do (
  if not defined LF_GAME_EXE set "LF_GAME_EXE=%%~fF"
)
if defined LF_GAME_EXE (
  start "" "%LF_GAME_EXE%" %*
  exit /b 0
)
if exist "%~dp0renpy.exe" (
  start "" "%~dp0renpy.exe" "%~dp0." %*
  exit /b 0
)
echo No se encontro el ejecutable del juego en %~dp0
exit /b 1
