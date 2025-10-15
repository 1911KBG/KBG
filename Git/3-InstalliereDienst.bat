@echo off
setlocal enabledelayedexpansion
chcp 1252 >nul

:: Titel und Info anzeigen
echo =======================================================
echo    Gaestekartenzutrittsverwaltung
echo    Windows-Dienst Installieren (mit Windows SC)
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

:: Variablen für den Dienst
set "DIENST_NAME=Gaestekartenzutrittsverwaltung"
set "DIENST_ANZEIGENAME=Gaestekartenzutrittsverwaltung"
set "DIENST_BESCHREIBUNG=Gaestekartenzutrittsverwaltung fuer die Vita Classica Therme"
set "PORT=5000"

:: Prüfen, ob der Dienst bereits existiert
echo [1/4] Pruefe, ob der Dienst bereits existiert...
sc query "%DIENST_NAME%" >nul 2>&1
if %errorlevel% equ 0 (
    echo INFO: Der Dienst "%DIENST_NAME%" existiert bereits.
    echo INFO: Moechten Sie den bestehenden Dienst entfernen und neu installieren?
    
    choice /C JN /M "Dienst neu installieren (J/N)?"
    if errorlevel 2 goto :Ende
    
    echo INFO: Entferne bestehenden Dienst...
    sc stop "%DIENST_NAME%" >nul 2>&1
    timeout /t 3 >nul
    sc delete "%DIENST_NAME%" >nul 2>&1
    
    :: Warten bis der Dienst vollständig entfernt ist
    timeout /t 3 >nul
)

:: Prüfen, ob die virtuelle Umgebung existiert
echo [2/4] Pruefe, ob die virtuelle Umgebung existiert...
if not exist "%SCRIPT_DIR%\venv\Scripts\python.exe" (
    echo WARNUNG: Virtuelle Umgebung nicht gefunden in %SCRIPT_DIR%\venv
    echo INFO: Soll SetupService.bat ausgeführt werden, um die virtuelle Umgebung einzurichten?
    
    choice /C JN /M "SetupService.bat jetzt ausführen (J/N)?"
    if errorlevel 2 (
        echo FEHLER: Die virtuelle Umgebung muss eingerichtet werden, bevor der Dienst installiert werden kann.
        echo Bitte fuehren Sie zuerst SetupService.bat aus.
        pause
        exit /b 1
    ) else (
        echo INFO: Fuehre SetupService.bat aus...
        call "%SCRIPT_DIR%\SetupService.bat"
        
        if not exist "%SCRIPT_DIR%\venv\Scripts\python.exe" (
            echo FEHLER: Virtuelle Umgebung konnte nicht eingerichtet werden.
            pause
            exit /b 1
        )
    )
)

:: Dienst installieren mit SC.EXE (Windows-eigenes Dienststeuerungstool)
echo [3/4] Installiere Windows-Dienst mit SC...

set "PYTHON_EXE=%SCRIPT_DIR%\venv\Scripts\python.exe"
set "SCRIPT_PATH=%SCRIPT_DIR%\DienstStartSkrikptMeldeschein.bat"

:: Vollständigen Pfad zum Batch-Skript verwenden
set "SCRIPT_PATH=%SCRIPT_PATH:"=%"

:: SC verwendet binpath um den Dienst zu erstellen
sc create "%DIENST_NAME%" binPath= "\"%SCRIPT_PATH%\"" DisplayName= "%DIENST_ANZEIGENAME%" start= auto
:: Dienst-Beschreibung setzen
sc description "%DIENST_NAME%" "%DIENST_BESCHREIBUNG%"

:: DienstStartSkrikptMeldeschein.bat-Datei aktualisieren (falls nötig)
echo [3b/4] Aktualisiere Startskript...

:: Sicherstellen, dass das Skript existiert, sonst erstellen
if not exist "%SCRIPT_PATH%" (
    echo @echo off > "%SCRIPT_PATH%"
    echo :: Lösung für UNC-Pfad Problem >> "%SCRIPT_PATH%"
    echo pushd "%%~dp0" ^|^| ( echo Fehler: Konnte Verzeichnis nicht wechseln ^& pause ^& exit /b 1 ) >> "%SCRIPT_PATH%"
    echo. >> "%SCRIPT_PATH%"
    echo :: 1. Virtuelle Umgebung aktivieren >> "%SCRIPT_PATH%"
    echo echo [1/3] Aktiviere virtuelle Umgebung... >> "%SCRIPT_PATH%"
    echo if not exist "venv\Scripts\activate.bat" ( >> "%SCRIPT_PATH%"
    echo     echo FEHLER: Virtuelle Umgebung nicht gefunden in %%CD%%\venv >> "%SCRIPT_PATH%"
    echo     echo Bitte führen Sie zuerst SetupService.bat aus >> "%SCRIPT_PATH%"
    echo     pause >> "%SCRIPT_PATH%"
    echo     exit /b 1 >> "%SCRIPT_PATH%"
    echo ) >> "%SCRIPT_PATH%"
    echo call "venv\Scripts\activate.bat" ^|^| ( >> "%SCRIPT_PATH%"
    echo     echo FEHLER: Aktivierung fehlgeschlagen >> "%SCRIPT_PATH%"
    echo     pause >> "%SCRIPT_PATH%"
    echo     exit /b 1 >> "%SCRIPT_PATH%"
    echo ) >> "%SCRIPT_PATH%"
    echo. >> "%SCRIPT_PATH%"
    echo :: 2. Flask-Konfiguration >> "%SCRIPT_PATH%"
    echo echo [2/3] Setze Flask-Umgebungsvariablen... >> "%SCRIPT_PATH%"
    echo set FLASK_APP=app.py >> "%SCRIPT_PATH%"
    echo set FLASK_ENV=production >> "%SCRIPT_PATH%"
    echo set FLASK_RUN_HOST=0.0.0.0 >> "%SCRIPT_PATH%"
    echo set FLASK_RUN_PORT=%PORT% >> "%SCRIPT_PATH%"
    echo. >> "%SCRIPT_PATH%"
    echo :: 3. Anwendung starten >> "%SCRIPT_PATH%"
    echo echo [3/3] Starte Anwendung... >> "%SCRIPT_PATH%"
    echo python -m waitress --host=%%FLASK_RUN_HOST%% --port=%%FLASK_RUN_PORT%% app:app >> "%SCRIPT_PATH%"
    echo. >> "%SCRIPT_PATH%"
    echo :: Aufräumen >> "%SCRIPT_PATH%"
    echo popd >> "%SCRIPT_PATH%"
)

:: Dienst starten
echo [4/4] Starte den Dienst...
sc start "%DIENST_NAME%" >nul 2>&1

echo.
echo Warte 5 Sekunden auf den Dienststart...
timeout /t 5 >nul

:: Prüfe, ob der Dienst läuft
sc query "%DIENST_NAME%" | find "RUNNING" >nul
if %errorlevel% equ 0 (
    echo.
    echo =======================================================
    echo    Dienst wurde erfolgreich installiert und gestartet!
    echo =======================================================
    echo.
    echo Der Dienst "%DIENST_NAME%" läuft jetzt und startet automatisch beim Systemstart.
    echo.
    echo Die Anwendung ist unter http://localhost:%PORT% erreichbar.
    echo.
    echo Starten oder Neustarten mit: StartoderNeustart.bat
    echo Dienst stoppen mit: sc stop %DIENST_NAME%
    echo Dienst deinstallieren mit: sc delete %DIENST_NAME%
    
    :: Öffne den Browser mit der Anwendung
    choice /C JN /M "Möchten Sie die Anwendung im Browser öffnen (J/N)?"
    if errorlevel 1 if not errorlevel 2 (
        start "" "http://localhost:%PORT%"
    )
) else (
    echo.
    echo WARNUNG: Der Dienst wurde installiert, läuft aber nicht.
    echo Bitte überprüfen Sie die Windows-Ereignisanzeige auf mögliche Fehler.
    echo Sie können die Anwendung auch mit StartoderNeustart.bat im Test-Modus starten.
)

:Ende
popd
pause