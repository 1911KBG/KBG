@echo off
SETLOCAL ENABLEDELAYEDEXPANSION

echo ===== AVS Meldeschein Service Setup =====
echo.

REM Set working directory to script location and save it
set SCRIPT_DIR=%~dp0
pushd "%SCRIPT_DIR%"
echo Arbeitsverzeichnis: %CD%

REM Check Python installation
set PYTHON_PATH=C:\Users\bjoernmerk\AppData\Local\Programs\Python\Python313\python.exe
"%PYTHON_PATH%" --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Python ist nicht am angegebenen Pfad gefunden
    echo Bitte prüfen Sie den Pfad in diesem Skript
    pause
    exit /b 1
)

REM Create virtual environment if not exists - use absolute path
if not exist "%CD%\venv" (
    echo Erstelle virtuelle Umgebung in: %CD%\venv
    "%PYTHON_PATH%" -m venv "%CD%\venv"
    if !ERRORLEVEL! NEQ 0 (
        echo FEHLER: Virtuelle Umgebung konnte nicht erstellt werden
        pause
        exit /b 1
    )
)

REM Install dependencies with explicit paths
echo Installiere Abhängigkeiten...
call "%CD%\venv\Scripts\activate.bat"
"%CD%\venv\Scripts\python.exe" -m pip install -r "%CD%\requirements.txt"
if %ERRORLEVEL% NEQ 0 (
    echo FEHLER: Die Abhängigkeiten konnten nicht installiert werden
    pause
    exit /b 1
)

REM Create necessary directories with absolute paths
if not exist "%CD%\logs" mkdir "%CD%\logs"
if not exist "%CD%\static\images" mkdir "%CD%\static\images"
if not exist "%CD%\templates" mkdir "%CD%\templates"

REM Move template to correct directory if it exists in current dir
if exist "%CD%\index.html" (
    echo Verschiebe Template-Datei...
    move /Y "%CD%\index.html" "%CD%\templates\index.html"
)

echo.
echo Setup erfolgreich abgeschlossen!
echo.
echo Nächste Schritte:
echo 1. Legen Sie Ihre Bilddateien im Ordner %CD%\static\images ab
echo 2. Installieren Sie den Dienst mit: AVSMeldescheinservice.exe install
echo 3. Starten Sie den Dienst mit: AVSMeldescheinservice.exe start
echo.

pause