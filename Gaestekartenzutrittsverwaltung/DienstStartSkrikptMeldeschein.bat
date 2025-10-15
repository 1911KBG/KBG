@echo off
:: Lösung für UNC-Pfad Problem
pushd "%~dp0" || ( echo Fehler: Konnte Verzeichnis nicht wechseln & pause & exit /b 1 )

:: 1. Virtuelle Umgebung aktivieren
echo [1/3] Aktiviere virtuelle Umgebung...
if not exist "venv\Scripts\activate.bat" (
    echo FEHLER: Virtuelle Umgebung nicht gefunden in %CD%\venv
    echo Bitte führen Sie zuerst SetupService.bat aus
    pause
    exit /b 1
)
call "venv\Scripts\activate.bat" || (
    echo FEHLER: Aktivierung fehlgeschlagen
    pause
    exit /b 1
)

:: 2. Flask-Konfiguration
echo [2/3] Setze Flask-Umgebungsvariablen...
set FLASK_APP=app.py
set FLASK_ENV=production
set FLASK_RUN_HOST=0.0.0.0
set FLASK_RUN_PORT=5000

:: 3. Anwendung starten
echo [3/3] Starte Anwendung...
start "" "http://localhost:%FLASK_RUN_PORT%"
ping -n 3 127.0.0.1 >nul

python -m waitress --host=%FLASK_RUN_HOST% --port=%FLASK_RUN_PORT% app:app

:: Aufräumen
popd
pause 
:: 1. Virtuelle Umgebung aktivieren 
echo [1/3] Aktiviere virtuelle Umgebung... 
if not exist "venv\Scripts\activate.bat" ( 
    echo FEHLER: Virtuelle Umgebung nicht gefunden in %CD%\venv 
    echo Bitte führen Sie zuerst SetupService.bat aus 
    pause 
    exit /b 1 
) 
call "venv\Scripts\activate.bat" || ( 
    echo FEHLER: Aktivierung fehlgeschlagen 
    pause 
    exit /b 1 
) 
 
:: 2. Flask-Konfiguration 
echo [2/3] Setze Flask-Umgebungsvariablen... 
set FLASK_APP=app.py 
set FLASK_ENV=production 
set FLASK_RUN_HOST=0.0.0.0 
set FLASK_RUN_PORT=5000 
 
:: 3. Anwendung starten 
echo [3/3] Starte Anwendung... 
python -m waitress --host=%FLASK_RUN_HOST% --port=%FLASK_RUN_PORT% app:app 
 
:: Aufräumen 
popd 
 
:: 1. Virtuelle Umgebung aktivieren 
echo [1/3] Aktiviere virtuelle Umgebung... 
if not exist "venv\Scripts\activate.bat" ( 
    echo FEHLER: Virtuelle Umgebung nicht gefunden in %CD%\venv 
    echo Bitte führen Sie zuerst SetupService.bat aus 
    pause 
    exit /b 1 
) 
call "venv\Scripts\activate.bat" || ( 
    echo FEHLER: Aktivierung fehlgeschlagen 
    pause 
    exit /b 1 
) 
 
:: 2. Flask-Konfiguration 
echo [2/3] Setze Flask-Umgebungsvariablen... 
set FLASK_APP=app.py 
set FLASK_ENV=production 
set FLASK_RUN_HOST=0.0.0.0 
set FLASK_RUN_PORT=5000 
 
:: 3. Anwendung starten 
echo [3/3] Starte Anwendung... 
python -m waitress --host=%FLASK_RUN_HOST% --port=%FLASK_RUN_PORT% app:app 
 
:: Aufräumen 
popd 
 
:: 1. Virtuelle Umgebung aktivieren 
echo [1/3] Aktiviere virtuelle Umgebung... 
if not exist "venv\Scripts\activate.bat" ( 
    echo FEHLER: Virtuelle Umgebung nicht gefunden in %CD%\venv 
    echo Bitte führen Sie zuerst SetupService.bat aus 
    pause 
    exit /b 1 
) 
call "venv\Scripts\activate.bat" || ( 
    echo FEHLER: Aktivierung fehlgeschlagen 
    pause 
    exit /b 1 
) 
 
:: 2. Flask-Konfiguration 
echo [2/3] Setze Flask-Umgebungsvariablen... 
set FLASK_APP=app.py 
set FLASK_ENV=production 
set FLASK_RUN_HOST=0.0.0.0 
set FLASK_RUN_PORT=5000 
 
:: 3. Anwendung starten 
echo [3/3] Starte Anwendung... 
python -m waitress --host=%FLASK_RUN_HOST% --port=%FLASK_RUN_PORT% app:app 
 
:: Aufräumen 
popd 
 
:: 1. Virtuelle Umgebung aktivieren 
echo [1/3] Aktiviere virtuelle Umgebung... 
if not exist "venv\Scripts\activate.bat" ( 
    echo FEHLER: Virtuelle Umgebung nicht gefunden in %CD%\venv 
    echo Bitte führen Sie zuerst SetupService.bat aus 
    pause 
    exit /b 1 
) 
call "venv\Scripts\activate.bat" || ( 
    echo FEHLER: Aktivierung fehlgeschlagen 
    pause 
    exit /b 1 
) 
 
:: 2. Flask-Konfiguration 
echo [2/3] Setze Flask-Umgebungsvariablen... 
set FLASK_APP=app.py 
set FLASK_ENV=production 
set FLASK_RUN_HOST=0.0.0.0 
set FLASK_RUN_PORT=5000 
 
:: 3. Anwendung starten 
echo [3/3] Starte Anwendung... 
python -m waitress --host=%FLASK_RUN_HOST% --port=%FLASK_RUN_PORT% app:app 
 
:: Aufräumen 
popd 
