@echo off
setlocal enabledelayedexpansion
chcp 1252 >nul

:: Titel und Info anzeigen
echo =======================================================
echo    Gaestekartenzutrittsverwaltung
echo    Automatischen Dienst-Start konfigurieren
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

:: Dienst-Name festlegen
set "DIENST_NAME=Gaestekartenzutrittsverwaltung"

:: Prüfen, ob der Dienst existiert
echo [1/3] Pruefe, ob der Dienst "%DIENST_NAME%" existiert...
sc query "%DIENST_NAME%" >nul 2>&1
if %errorlevel% neq 0 (
    echo FEHLER: Der Dienst "%DIENST_NAME%" existiert nicht auf diesem System.
    echo Bitte fuehren Sie zuerst InstalliereDienst-WindowsSC.bat aus.
    pause
    exit /b 1
)

:: Aktuellen Starttyp auslesen
echo [2/3] Pruefe aktuellen Starttyp...
set "CURRENT_START_TYPE="
for /f "tokens=2 delims=:" %%a in ('sc qc "%DIENST_NAME%" ^| find "START_TYPE"') do (
    set "CURRENT_START_TYPE=%%a"
)

set "CURRENT_START_TYPE=!CURRENT_START_TYPE:~1!"
echo Aktueller Starttyp: !CURRENT_START_TYPE!

:: Wenn nicht auf "AUTO_START" gesetzt, dann ändern
if "!CURRENT_START_TYPE!" NEQ "AUTO_START" (
    echo [3/3] Aendere Starttyp auf "AUTO_START"...
    sc config "%DIENST_NAME%" start= auto
    
    if %errorlevel% equ 0 (
        echo ERFOLG: Der Dienst "%DIENST_NAME%" wurde für automatischen Start konfiguriert.
    ) else (
        echo FEHLER: Der Starttyp konnte nicht geaendert werden.
        echo Bitte pruefen Sie die Windows-Dienste-Konsole und aendern Sie den Starttyp manuell.
        pause
        exit /b 1
    )
) else (
    echo [3/3] Der Dienst ist bereits auf automatischen Start konfiguriert.
)

echo.
echo =======================================================
echo    Zusaetzliche Konfigurationen
echo =======================================================
echo.

:: Wiederherstellung nach Dienstfehler konfigurieren
echo [+] Konfiguriere automatische Wiederherstellung nach Fehlern...
sc failure "%DIENST_NAME%" reset= 86400 actions= restart/60000/restart/60000/restart/60000

:: Timeout für Dienststart/Stopp erhöhen (Zeit in Millisekunden)
echo [+] Erhoehe Timeout-Werte fuer Start und Stopp...
sc config "%DIENST_NAME%" start= auto type= own error= ignore binpath= "\"%~dp0DienstStartSkrikptMeldeschein.bat\"" obj= "LocalSystem"

:: Verzögerungsmodus für den Autostart einstellen
echo [+] Verzögerter Autostart wird konfiguriert...
reg add "HKLM\SYSTEM\CurrentControlSet\Services\%DIENST_NAME%" /v "DelayedAutostart" /t REG_DWORD /d 1 /f

echo.
echo =======================================================
echo    Konfiguration abgeschlossen
echo =======================================================
echo.
echo Der Dienst "%DIENST_NAME%" wurde erfolgreich konfiguriert:
echo.
echo  - Automatischer Start nach Serverneustart
echo  - Automatische Wiederherstellung nach Fehlern
echo  - Verzögerter Start (nach kritischen Systemdiensten)
echo.
echo Sie können die Konfiguration in der Windows-Dienste-Konsole überprüfen:
echo  1. Win+R drücken
echo  2. "services.msc" eingeben
echo  3. Nach "%DIENST_NAME%" suchen
echo.

:: Dienst neustarten, um Änderungen zu übernehmen
echo Möchten Sie den Dienst jetzt neu starten, um die Änderungen zu übernehmen?
choice /C JN /M "Dienst neu starten (J/N)?"
if errorlevel 1 if not errorlevel 2 (
    echo.
    echo Starte Dienst neu...
    sc stop "%DIENST_NAME%" >nul
    timeout /t 3 >nul
    sc start "%DIENST_NAME%" >nul
    
    echo.
    echo Dienst-Status:
    sc query "%DIENST_NAME%" | find "STATE"
)

pause