@echo off
setlocal enabledelayedexpansion
chcp 1252 >nul

:: Titel und Info anzeigen
echo =======================================================
echo    Gaestekartenzutrittsverwaltung - Starten oder Neustarten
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

:: Aktuelles Verzeichnis sichern (für UNC-Pfade)
pushd "%~dp0" || ( 
    echo Fehler: Konnte Verzeichnis nicht wechseln 
    pause 
    exit /b 1 
)

:: Dienst-Name und Port-Konfiguration
set "DIENST_NAME=Gaestekartenzutrittsverwaltung"
set "PORT=5000"

:: Hilfsvariablen
set "DIENST_LAEUFT=0"
set "PORT_BELEGT=0"
set "MAX_WAIT_SECONDS=30"

:: 1. Prüfen ob der Dienst existiert und läuft
echo [1/4] Pruefe Dienst-Status...
sc query "%DIENST_NAME%" >nul 2>&1
if %errorlevel% neq 0 (
    echo INFO: Der Dienst "%DIENST_NAME%" existiert nicht oder ist nicht richtig konfiguriert.
    echo INFO: Versuche mit manueller Methode.
    goto checkPort
)

:: Prüfen ob der Dienst läuft - verbesserte Methode
set "TEMP_FILE=%TEMP%\service_status.txt"
sc query "%DIENST_NAME%" > "%TEMP_FILE%"
type "%TEMP_FILE%" | findstr /C:"RUNNING" >nul
if %errorlevel% equ 0 (
    echo INFO: Der Dienst "%DIENST_NAME%" laeuft bereits.
    set "DIENST_LAEUFT=1"
) else (
    echo INFO: Der Dienst "%DIENST_NAME%" laeuft nicht.
)
del "%TEMP_FILE%" >nul 2>&1

:checkPort
:: 2. Prüfen ob der Port bereits belegt ist
echo [2/4] Pruefe ob Port %PORT% belegt ist...
netstat -ano | findstr ":%PORT% " >nul
if %errorlevel% equ 0 (
    echo INFO: Port %PORT% ist bereits belegt.
    set "PORT_BELEGT=1"
) else (
    echo INFO: Port %PORT% ist frei.
)

:: 3. Je nach Status entsprechend handeln
echo [3/4] Starte Aktion basierend auf Status...

if "%DIENST_LAEUFT%"=="1" (
    echo INFO: Stoppe laufenden Dienst...
    sc stop "%DIENST_NAME%" >nul
    
    :: Warten bis der Dienst vollständig gestoppt ist mit Timeout
    echo INFO: Warte auf vollstaendige Beendigung des Dienstes (max. %MAX_WAIT_SECONDS% Sekunden)...
    
    set "WAIT_COUNT=0"
    
    :waitLoop
    :: Kurz warten
    timeout /t 2 >nul
    set /a "WAIT_COUNT+=2"
    
    :: Status prüfen
    set "TEMP_FILE=%TEMP%\service_status.txt"
    sc query "%DIENST_NAME%" > "%TEMP_FILE%"
    
    type "%TEMP_FILE%" | findstr /C:"STOP_PENDING" >nul
    if %errorlevel% equ 0 (
        echo INFO: Dienst ist noch beim Beenden... (%WAIT_COUNT% Sekunden gewartet)
        
        if !WAIT_COUNT! lss %MAX_WAIT_SECONDS% (
            goto waitLoop
        ) else (
            echo WARNUNG: Dienst konnte nicht rechtzeitig beendet werden.
            echo Versuche trotzdem neu zu starten...
        )
    ) else (
        type "%TEMP_FILE%" | findstr /C:"STOPPED" >nul
        if %errorlevel% equ 0 (
            echo INFO: Dienst wurde erfolgreich beendet nach %WAIT_COUNT% Sekunden.
        ) else (
            echo INFO: Dienst hat einen unerwarteten Status.
        )
    )
    del "%TEMP_FILE%" >nul 2>&1
    
    :: Extra Wartezeit für Portfreigabe
    echo INFO: Warte weitere 3 Sekunden für Portfreigabe...
    timeout /t 3 >nul
    
    echo INFO: Starte Dienst neu...
    sc start "%DIENST_NAME%" >nul
    if %errorlevel% neq 0 (
        echo WARNUNG: Dienst konnte nicht gestartet werden. Versuche manuelle Methode...
        goto manualStart
    ) else (
        echo INFO: Dienst wurde erfolgreich neu gestartet.
        goto waitForStartup
    )
) else if "%PORT_BELEGT%"=="1" (
    echo INFO: Beende Prozess, der Port %PORT% verwendet...
    
    :: PID des Prozesses ermitteln, der den Port verwendet
    for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":%PORT% "') do (
        set "PID=%%p"
        goto killProcess
    )
    
    :killProcess
    echo INFO: Beende Prozess mit PID !PID!...
    taskkill /F /PID !PID! >nul 2>&1
    if %errorlevel% neq 0 (
        echo WARNUNG: Konnte Prozess nicht beenden. Versuche dennoch zu starten...
    ) else (
        echo INFO: Prozess wurde beendet.
    )
    
    :: Kurz warten
    timeout /t 3 >nul
    
    :: Prüfen, ob der Dienst existiert und versuchen ihn zu starten
    sc query "%DIENST_NAME%" >nul 2>&1
    if %errorlevel% equ 0 (
        echo INFO: Starte Dienst...
        sc start "%DIENST_NAME%" >nul
        if %errorlevel% neq 0 (
            echo WARNUNG: Dienst konnte nicht gestartet werden. Versuche manuelle Methode...
            goto manualStart
        ) else (
            echo INFO: Dienst wurde erfolgreich gestartet.
            goto waitForStartup
        )
    ) else (
        :: Wenn kein Dienst existiert, direkt zum manuellen Start
        goto manualStart
    )
) else (
    :: Weder Dienst noch Port belegt - versuche den Dienst zu starten
    sc query "%DIENST_NAME%" >nul 2>&1
    if %errorlevel% equ 0 (
        echo INFO: Starte Dienst...
        sc start "%DIENST_NAME%" >nul
        if %errorlevel% neq 0 (
            echo WARNUNG: Dienst konnte nicht gestartet werden. Versuche manuelle Methode...
            goto manualStart
        ) else (
            echo INFO: Dienst wurde erfolgreich gestartet.
            goto waitForStartup
        )
    ) else (
        :: Wenn kein Dienst existiert, direkt zum manuellen Start
        goto manualStart
    )
)

:waitForStartup
:: Warten bis der Dienst vollständig gestartet ist mit Timeout
echo INFO: Warte auf vollstaendiges Starten des Dienstes (max. 20 Sekunden)...

set "WAIT_COUNT=0"

:startupLoop
:: Kurz warten
timeout /t 2 >nul
set /a "WAIT_COUNT+=2"

:: Status prüfen
set "TEMP_FILE=%TEMP%\service_status.txt"
sc query "%DIENST_NAME%" > "%TEMP_FILE%"

type "%TEMP_FILE%" | findstr /C:"START_PENDING" >nul
if %errorlevel% equ 0 (
    echo INFO: Dienst startet noch... (%WAIT_COUNT% Sekunden gewartet)
    
    if !WAIT_COUNT! lss 20 (
        goto startupLoop
    ) else (
        echo WARNUNG: Dienst konnte nicht rechtzeitig starten.
        echo Versuche manuelle Methode...
        goto manualStart
    )
) else (
    type "%TEMP_FILE%" | findstr /C:"RUNNING" >nul
    if %errorlevel% equ 0 (
        echo INFO: Dienst laeuft jetzt nach %WAIT_COUNT% Sekunden.
        goto openBrowser
    ) else (
        echo WARNUNG: Dienst hat einen unerwarteten Status.
        type "%TEMP_FILE%"
        goto manualStart
    )
)
del "%TEMP_FILE%" >nul 2>&1

:manualStart
:: 4. Manueller Start der Anwendung wenn der Dienst nicht verwendet werden kann
echo [4/4] Starte Anwendung manuell...
echo.
echo HINWEIS: Sie koennen die Anwendung mit STRG+C beenden.
echo.

:: 1. Virtuelle Umgebung aktivieren
echo INFO: Aktiviere virtuelle Umgebung...
if not exist "venv\Scripts\activate.bat" (
    echo FEHLER: Virtuelle Umgebung nicht gefunden in %CD%\venv
    echo Bitte fuehren Sie zuerst das Setup-Skript aus
    popd
    pause
    exit /b 1
)

call "venv\Scripts\activate.bat" || (
    echo FEHLER: Aktivierung der virtuellen Umgebung fehlgeschlagen
    popd
    pause
    exit /b 1
)

:: 2. Flask-Konfiguration
echo INFO: Setze Flask-Umgebungsvariablen...
set FLASK_APP=app.py
set FLASK_ENV=production
set FLASK_RUN_HOST=0.0.0.0
set FLASK_RUN_PORT=%PORT%

:: 3. Anwendung im Browser öffnen
echo INFO: Oeffne Anwendung im Browser...
start "" "http://localhost:%PORT%"
ping -n 3 127.0.0.1 >nul

:: 4. Anwendung starten
echo INFO: Starte Anwendung...
echo.
echo Die Anwendung wird jetzt im Vordergrund gestartet.
echo Dies ist ein Testmodus - fuer den produktiven Einsatz 
echo sollte der Windows-Dienst verwendet werden.
echo.
python -m waitress --host=%FLASK_RUN_HOST% --port=%FLASK_RUN_PORT% app:app
goto end

:openBrowser
:: Öffne die Webanwendung im Browser
echo [4/4] Oeffne Webanwendung...
echo.
echo ERFOLG: Der Dienst "%DIENST_NAME%" laeuft jetzt korrekt.
echo.
echo INFO: Oeffne die Webanwendung im Browser...
start "" "http://localhost:%PORT%"

:end
echo.
echo =======================================================
echo    Vorgang abgeschlossen
echo =======================================================
echo.
popd
pause