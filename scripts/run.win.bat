@echo off
setlocal EnableExtensions

rem Demarre le frontend du prototype. Le backend FastAPI doit tourner separement
rem pour l'authentification.
rem Variables optionnelles : SPR_HOST (defaut 127.0.0.1), SPR_PORT (defaut 5173)
rem et SPR_API_URL (defaut http://127.0.0.1:8000).

for %%I in ("%~dp0..") do set "ROOT_DIR=%%~fI"
set "FRONTEND_DIR=%ROOT_DIR%\frontend"
if not defined SPR_HOST set "SPR_HOST=127.0.0.1"
if not defined SPR_PORT set "SPR_PORT=5173"

where node >nul 2>nul
if errorlevel 1 (
  echo Erreur : Node.js est requis. Installez-le depuis https://nodejs.org.
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo Erreur : npm est requis. Il est normalement fourni avec Node.js.
  exit /b 1
)

if not exist "%FRONTEND_DIR%\package.json" (
  echo Erreur : frontend\package.json est introuvable.
  exit /b 1
)

if not exist "%FRONTEND_DIR%\node_modules" (
  echo Installation des dependances frontend...
  pushd "%FRONTEND_DIR%"
  call npm install
  if errorlevel 1 (
    popd
    echo Erreur : installation des dependances impossible.
    exit /b 1
  )
  popd
)

echo Demarrage du frontend sur http://%SPR_HOST%:%SPR_PORT%
echo Appuyez sur Ctrl+C pour arreter.

pushd "%FRONTEND_DIR%"
call npm run dev -- --host "%SPR_HOST%" --port "%SPR_PORT%"
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%
