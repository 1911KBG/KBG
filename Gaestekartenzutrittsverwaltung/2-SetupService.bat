@echo off
SETLOCAL ENABLEDELAYEDEXPANSION

echo ===== Gaestekartenzutrittsverwaltung Service Setup =====
echo.

REM Set working directory to script location and save it
set SCRIPT_DIR=%~dp0
pushd "%SCRIPT_DIR%"
echo Arbeitsverzeichnis: %CD%

REM Korrekter Python-Pfad für die neue Installation
set PYTHON_PATH=C:\Program Files\Python311\python.exe

echo Verwende Python: %PYTHON_PATH%

REM Verify Python works
"%PYTHON_PATH%" --version
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Python ist nicht am angegebenen Pfad gefunden oder funktioniert nicht
    echo Bitte pruefen Sie den Pfad: %PYTHON_PATH%
    pause
    exit /b 1
)

REM Lösche vorhandene virtuelle Umgebung falls beschädigt
if exist "%CD%\venv" (
    echo Entferne vorhandene virtuelle Umgebung...
    rmdir /s /q "%CD%\venv"
)

REM Installiere venv-Modul wenn nötig
echo Stelle sicher, dass venv-Modul verfügbar ist...
"%PYTHON_PATH%" -m pip install --upgrade pip
"%PYTHON_PATH%" -m pip install --upgrade virtualenv

REM Create virtual environment
echo Erstelle virtuelle Umgebung in: %CD%\venv
"%PYTHON_PATH%" -m virtualenv "%CD%\venv"
if !ERRORLEVEL! NEQ 0 (
    echo FEHLER: Virtuelle Umgebung konnte nicht erstellt werden
    pause
    exit /b 1
)

REM Überprüfe, ob die virtuelle Umgebung korrekt erstellt wurde
if not exist "%CD%\venv\Scripts\activate.bat" (
    echo FEHLER: Virtuelle Umgebung wurde nicht korrekt erstellt
    echo Datei venv\Scripts\activate.bat fehlt
    pause
    exit /b 1
)

REM Erstelle requirements.txt falls nicht vorhanden
if not exist "%CD%\requirements.txt" (
    echo Erstelle eine leere requirements.txt Datei...
    echo # Python-Pakete für Gaestekartenzutrittsverwaltung > "%CD%\requirements.txt"
    echo flask >> "%CD%\requirements.txt"
    echo pywin32 >> "%CD%\requirements.txt"
    echo pandas >> "%CD%\requirements.txt"
)

REM Install dependencies with explicit paths
echo Installiere Abhaengigkeiten...
echo Aktiviere virtuelle Umgebung...
call "%CD%\venv\Scripts\activate.bat"
if !ERRORLEVEL! NEQ 0 (
    echo FEHLER: Virtuelle Umgebung konnte nicht aktiviert werden
    pause
    exit /b 1
)

echo Installiere Pakete...
"%CD%\venv\Scripts\python.exe" -m pip install -r "%CD%\requirements.txt"
if !ERRORLEVEL! NEQ 0 (
    echo FEHLER: Die Abhaengigkeiten konnten nicht installiert werden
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
echo Naechste Schritte:
echo 1. Legen Sie Ihre Bilddateien im Ordner %CD%\static\images ab
echo 2. Installieren Sie den Dienst mit: Gaestekartenzutrittsverwaltung.exe install
echo 3. Starten Sie den Dienst mit: Gaestekartenzutrittsverwaltung.exe start
echo.

pause