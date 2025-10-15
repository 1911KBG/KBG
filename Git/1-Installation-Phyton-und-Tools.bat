@echo off
setlocal enabledelayedexpansion
chcp 1252 >nul

:: Titel und Info anzeigen
echo =======================================================
echo    Python und Tools fuer Gaestekartenzutrittsverwaltung
echo    Automatische Installation
echo =======================================================
echo.

:: Admin-Rechte prüfen
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo FEHLER: Diese Datei muss mit Administratorrechten ausgefuehrt werden.
    echo Bitte klicken Sie mit der rechten Maustaste und waehlen Sie "Als Administrator ausfuehren".
    echo.
    pause
    exit /b 1
)

:: Aktuelles Verzeichnis sichern
set "SCRIPT_DIR=%~dp0"
pushd "%SCRIPT_DIR%" || ( 
    echo Fehler: Konnte Verzeichnis nicht wechseln 
    pause 
    exit /b 1 
)

echo Arbeitsverzeichnis: %CD%

:: Temporäres Verzeichnis für Downloads
set "TEMP_DIR=%TEMP%\gk_setup_%RANDOM%"
mkdir "%TEMP_DIR%" 2>nul

:: Variablen für die Installation
set "PYTHON_VERSION=3.11.8"
set "PYTHON_MSI_URL=https://www.python.org/ftp/python/%PYTHON_VERSION%/python-%PYTHON_VERSION%-amd64.exe"
set "PYTHON_INSTALLER=%TEMP_DIR%\python-%PYTHON_VERSION%-amd64.exe"
set "PYTHON_INSTALL_DIR=C:\Python311"
set "PYTHON_EXE=%PYTHON_INSTALL_DIR%\python.exe"

echo [1/5] Pruefe, ob Python bereits installiert ist...

:: Prüfen ob Python bereits installiert ist
IF EXIST "%PYTHON_INSTALL_DIR%\python.exe" (
    echo INFO: Python ist bereits in %PYTHON_INSTALL_DIR% installiert.
    goto python_installed
)

:: Python installieren
echo [2/5] Lade Python %PYTHON_VERSION% herunter...

:: Prüfen, ob PowerShell verfügbar ist, sonst BITS verwenden
powershell -Command "Get-Command" >nul 2>&1
if %errorlevel% equ 0 (
    echo INFO: Verwende PowerShell zum Herunterladen...
    powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%PYTHON_MSI_URL%' -OutFile '%PYTHON_INSTALLER%'}"
) else (
    echo INFO: Verwende BITS zum Herunterladen...
    bitsadmin /transfer PythonDownload /download /priority high "%PYTHON_MSI_URL%" "%PYTHON_INSTALLER%"
)

if not exist "%PYTHON_INSTALLER%" (
    echo FEHLER: Python-Installer konnte nicht heruntergeladen werden.
    echo Bitte laden Sie Python manuell von https://www.python.org/downloads/ herunter.
    echo Installieren Sie die Version %PYTHON_VERSION% (64-bit) nach %PYTHON_INSTALL_DIR%.
    pause
    exit /b 1
)

echo [3/5] Installiere Python %PYTHON_VERSION%...
echo.
echo WICHTIG: Bitte achten Sie auf die folgenden Optionen waehrend der Installation:
echo - Aktivieren Sie "Add Python to PATH"
echo - Waehlen Sie "Customize installation"
echo - Setzen Sie den Installationspfad auf: %PYTHON_INSTALL_DIR%
echo.
echo Druecken Sie eine beliebige Taste, um die Installation zu starten...
pause >nul

"%PYTHON_INSTALLER%" /passive InstallAllUsers=1 PrependPath=1 Include_test=0 TargetDir="%PYTHON_INSTALL_DIR%"

if not exist "%PYTHON_EXE%" (
    echo WARNUNG: Python wurde nicht automatisch installiert.
    echo Der Installer wird jetzt im interaktiven Modus gestartet.
    echo Bitte folgen Sie den Anweisungen auf dem Bildschirm.
    start "" "%PYTHON_INSTALLER%"
    echo Warte auf Installation...
    pause
)

:python_installed
:: Hier ist Python bereits installiert oder wurde gerade installiert
:: Aktualisiere SetupService.bat mit dem korrekten Python-Pfad
echo [4/5] Aktualisiere SetupService.bat mit dem korrekten Python-Pfad...

if exist "%SCRIPT_DIR%\SetupService.bat" (
    echo INFO: Passe SetupService.bat an...
    
    :: Sichern der ursprünglichen Datei
    copy "%SCRIPT_DIR%\SetupService.bat" "%SCRIPT_DIR%\SetupService.bat.bak" >nul
    
    :: Aktualisiere Python-Pfad
    powershell -Command "(Get-Content '%SCRIPT_DIR%\SetupService.bat') -replace 'set PYTHON_PATH=.*', 'set PYTHON_PATH=%PYTHON_INSTALL_DIR:\=\\%\\python.exe' | Set-Content '%SCRIPT_DIR%\SetupService.bat'"
    
    echo INFO: SetupService.bat wurde aktualisiert.
) else (
    echo WARNUNG: SetupService.bat wurde nicht gefunden. Python-Pfad muss manuell angepasst werden.
)

echo [5/5] Installation von pip und benoetigten Paketen...

:: pip aktualisieren
"%PYTHON_EXE%" -m pip install --upgrade pip

:: Bereinigung
if exist "%TEMP_DIR%" (
    echo INFO: Bereinige temporäre Dateien...
    rd /s /q "%TEMP_DIR%" 2>nul
)

echo.
echo =======================================================
echo    Installation abgeschlossen!
echo =======================================================
echo.
echo Python %PYTHON_VERSION% wurde erfolgreich in %PYTHON_INSTALL_DIR% installiert.
echo.
echo Naechste Schritte:
echo 1. Fuehren Sie 'SetupService.bat' aus, um die virtuelle Umgebung einzurichten
echo 2. Installieren Sie den Windows-Dienst
echo 3. Starten Sie den Dienst mit 'StartoderNeustart.bat'
echo.
echo HINWEIS: Bei Problemen koennen Sie den Dienst auch manuell mit 'StartoderNeustart.bat' 
echo im Testmodus starten, ohne ihn als Windows-Dienst zu installieren.
echo.

popd
pause