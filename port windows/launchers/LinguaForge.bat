@echo off
setlocal
set "HERE=%~dp0"
if exist "%HERE%LinguaForge.exe" (
  "%HERE%LinguaForge.exe" %*
  exit /b %errorlevel%
)
if exist "%HERE%..\LinguaForge.exe" (
  "%HERE%..\LinguaForge.exe" %*
  exit /b %errorlevel%
)
echo No se encontro LinguaForge.exe junto a este lanzador.
exit /b 1
