# Umzugsanleitung: Gaestekartenzutrittsverwaltung

Diese Anleitung beschreibt, wie Sie die Gaestekartenzutrittsverwaltung auf einen neuen Server umziehen und installieren können.

## Schritt 1: Alle Dateien übertragen

Übertragen Sie die folgenden Dateien und Ordner auf den neuen Server:

- Alle Python-Dateien (`.py`)
- Alle Templates (`.html`)
- Alle Batch-Dateien (`.bat`)
- Die `requirements.txt` Datei
- Den `static` Ordner mit den Bildern
- Die Datenbanken: `numbers.db`, `numbers2.db` und `settings.db`
- Den `logs` Ordner (falls vorhanden)

**Wichtig**: Stellen Sie sicher, dass alle Dateien in einem gemeinsamen Hauptverzeichnis liegen.

## Schritt 2: Python und Werkzeuge installieren

1. Führen Sie die mitgelieferte **Installation-Python-und-Tools.bat** Datei mit **Administratorrechten** aus.
2. Folgen Sie den Anweisungen auf dem Bildschirm, um die Python-Installation abzuschließen.

Dieses Skript wird:
- Python 3.11 herunterladen und installieren
- Den Python-Pfad in der `SetupService.bat` automatisch aktualisieren
- Pip aktualisieren

## Schritt 3: Virtuelle Umgebung einrichten

1. Führen Sie **SetupService.bat** mit **Administratorrechten** aus, um die virtuelle Python-Umgebung zu erstellen und alle Abhängigkeiten zu installieren.
2. Warten Sie, bis der Prozess abgeschlossen ist.

## Schritt 4: Windows-Dienst installieren

1. Führen Sie **InstalliereDienst.bat** mit **Administratorrechten** aus, um den Windows-Dienst zu installieren.
2. Dieses Skript wird:
   - Den NSSM Service Manager herunterladen (falls nicht vorhanden)
   - Einen vorhandenen Dienst mit dem gleichen Namen entfernen (nach Bestätigung)
   - Den neuen Dienst installieren und starten
   - Die Anwendung im Browser öffnen

## Schritt 5: Testen

1. Öffnen Sie einen Webbrowser und navigieren Sie zu: **http://localhost:5000**
2. Testen Sie die Anwendung, indem Sie einen Barcode scannen oder eingeben.

## Nützliche Befehle

- **Dienst starten oder neustarten**: Verwenden Sie `StartoderNeustart.bat`
- **Dienst stoppen**: Führen Sie `sc stop Gaestekartenzutrittsverwaltung` aus
- **Dienst deinstallieren**: Führen Sie `sc delete Gaestekartenzutrittsverwaltung` aus

## Fehlerbehebung

Falls Probleme auftreten, können Sie die Anwendung im Testmodus starten:

1. Führen Sie `StartoderNeustart.bat` aus. Die Anwendung wird automatisch im manuellen Modus gestartet, wenn der Dienst nicht gefunden wird.
2. Überprüfen Sie den `logs` Ordner auf Fehlerprotokolle.

## Datenbankpfade

Die Anwendung verwendet diese Datenbankdateien:

- `numbers.db` - Thermendatenbank (DB1)
- `numbers2.db` - Zweiteintrittsdatenbank (DB2)
- `settings.db` - Einstellungsdatenbank

