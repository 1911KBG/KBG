from flask import Flask, render_template, request, jsonify, session
import sqlite3
import datetime
import os
import logging
from flask_cors import CORS
from logging.handlers import RotatingFileHandler
# Admin-Modul importieren
from admin import admin_bp, init_settings_db, get_settings, get_blocked_categories, is_date_validation_enabled

# Pfade für Logs und Datenbanken
current_dir = os.path.dirname(os.path.abspath(__file__))
db_path_1 = os.path.join(current_dir, "numbers.db")
db_path_2 = os.path.join(current_dir, "numbers2.db")
log_dir = os.path.join(current_dir, "logs")

# Erstelle Log-Verzeichnis falls es nicht existiert
if not os.path.exists(log_dir):
    os.makedirs(log_dir)

# App erstellen und Logger konfigurieren
def create_app():
    app = Flask(__name__)
    CORS(app)  # CORS für API-Aufrufe aktivieren
    
    # Secret Key für Session-Management setzen (notwendig für Admin-Login)
    app.secret_key = 'vita_classica_therme_2025'
    
    # Admin-Blueprint registrieren
    app.register_blueprint(admin_bp)
    
    # Admin-Datenbank initialisieren
    init_settings_db()

    # Logger konfigurieren
    handler = RotatingFileHandler(
        os.path.join(log_dir, 'gaestekarte.log'), 
        maxBytes=1024*1024,  # 1MB
        backupCount=5
    )
    handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s', 
        '%Y-%m-%d %H:%M:%S'
    ))
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)
    
    # Initialisiere die Datenbanken
    init_db()
    
    # Routen registrieren
    register_routes(app)
    
    return app

# Rest der Datei bleibt unverändert

def is_date_in_stay_period(arrival_date, duration_days):
    """
    Prüft, ob das heutige Datum im Aufenthaltszeitraum liegt
    
    Args:
    - arrival_date (datetime): Anreisedatum
    - duration_days (int): Aufenthaltsdauer in Tagen
    
    Returns:
    - bool: True wenn heute im Aufenthaltszeitraum, sonst False
    """
    today = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    departure_date = arrival_date + datetime.timedelta(days=duration_days)
    
    # Prüfen ob heute zwischen Anreise und Abreise (inklusive beider Tage) liegt
    return arrival_date <= today <= departure_date

def validate_barcode(barcode, db_stage=1):
    """
    Validiert den Barcode und gibt Informationen zurück
    
    Args:
    - barcode (str): Vollständiger Barcode
    - db_stage (int): Stadium der Datenbankvalidierung (1 oder 2)
    
    Returns:
    - tuple: (is_valid, parsed_details, error_message)
    """
    try:
        # Trimmen und auf None/leeren String prüfen
        if not barcode:
            return False, None, "Barcode darf nicht leer sein"
        
        barcode = barcode.strip()
        
        # Validierung der Barcodelänge
        if len(barcode) != 22:
            return False, None, f"Ungültige Barcodelänge. Erwartet: 22, Tatsächlich: {len(barcode)}"
        
        # Prüfen, ob Barcode nur Ziffern enthält
        if not barcode.isdigit():
            return False, None, "Barcode darf nur Ziffern enthalten"
        
        # Kategorien, die nicht erlaubt sind
        blocked_categories = ["30", "90", "00"]
        category_code = barcode[20:22]
        if category_code in blocked_categories:
            return False, None, f"Keine Berechtigung für diese Kategorie bitte Meldeschein prüfen {category_code}"
        
        # Anreisedatum-Berechnung
        day_offset = int(barcode[0:3])
        year_start = datetime.datetime(2025, 1, 1)
        arrival_date = year_start - datetime.timedelta(days=1) + datetime.timedelta(days=day_offset)
        
        # Aufenthaltsdauer-Berechnung
        # Die Ziffern 3-4 repräsentieren Aufenthaltsdauer - 1
        duration_code = barcode[3:5]
        duration_days = int(duration_code) - 1
        
        # NEUE PRÜFUNG: Ist heutiges Datum im Aufenthaltszeitraum?
        if not is_date_in_stay_period(arrival_date, duration_days):
            departure_date = arrival_date + datetime.timedelta(days=duration_days)
            return False, None, f"Gästekarte ist nicht gültig für heute. Gültigkeit: {arrival_date.strftime('%d.%m.%Y')} bis {departure_date.strftime('%d.%m.%Y')}"
        
        # Prüfen der konstanten Ziffern 230 an Positionen 8-10 (KORRIGIERT)
        if db_stage == 1 and barcode[7:10] != "230":
            return False, None, f"Falsche Ortskennung. Es können nur Gästekarten aus Bad Krozingen genutzt werden."
        
        # Kategorieberechnung
        category_mapping = {
            "60": "Wohnmobil (W)",
            "20": "Behinderte ab 50% (B)",
            "40": "Begleitperson (BP)",
            "10": "Erwachsene (E)"
        }
        
        # Prüfen, ob Kategorie existiert
        if category_code not in category_mapping:
            return False, None, f"Ungültige Kategorie: {category_code}"
        
        category = category_mapping[category_code]
        
        # Prüfen der Mindestaufenthaltsdauer
        if db_stage == 1:
            # Für erste Datenbank
            min_duration = 3 if category_code == "60" else 4
        else:
            # Für zweite Datenbank
            min_duration = 12 if category_code == "60" else 4
        
        if duration_days < min_duration:
            return False, None, f"Mindestaufenthalt nicht erfüllt ({duration_days} Tage, benötigt: {min_duration})"
        
        # Konstanten Teil extrahieren (ohne die ersten 7 Ziffern)
        constant_part = barcode[7:]
        
        # Detaillierte Informationen sammeln
        parsed_details = {
            'full_barcode': barcode,
            'constant_part': constant_part,
            'day_offset': day_offset,
            'arrival_date': arrival_date.isoformat(),
            'duration_code': duration_code,
            'duration_days': duration_days,
            'category_code': category_code,
            'category': category
        }
        
        return True, parsed_details, None
    
    except Exception as e:
        return False, None, f"Fehler bei Barcode-Validierung: {str(e)}"

def init_db():
    """Datenbanken initialisieren, falls sie nicht existieren"""
    try:
        with sqlite3.connect(db_path_1) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS numbers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    number TEXT UNIQUE,
                    timestamp TEXT
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_number ON numbers (number)")
        
        with sqlite3.connect(db_path_2) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS numbers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    number TEXT UNIQUE,
                    timestamp TEXT
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_number ON numbers (number)")
    except Exception as e:
        print(f"Fehler bei Datenbankinitialisierung: {str(e)}")

def get_last_entries():
    """Holt die letzten Einträge aus beiden Datenbanken"""
    try:
        with sqlite3.connect(db_path_1) as conn1, sqlite3.connect(db_path_2) as conn2:
            cursor1 = conn1.cursor()
            cursor2 = conn2.cursor()

            cursor1.execute("SELECT number, timestamp FROM numbers ORDER BY timestamp DESC LIMIT 5")
            day_entries = cursor1.fetchall()
            cursor2.execute("SELECT number, timestamp FROM numbers ORDER BY timestamp DESC LIMIT 5")
            second_day_entries = cursor2.fetchall()
            
            return day_entries, second_day_entries
    except Exception as e:
        print(f"Fehler beim Abrufen der Einträge: {str(e)}")
        return [], []

def register_routes(app):
    @app.route("/", methods=["GET", "POST"])
    def index():
        message = ""
        color = ""

        if request.method == "POST":
            try:
                number = request.form.get("number", "").strip()
                number2 = request.form.get("number2", "").strip()
                action = request.form.get("action")

                # Zusätzliche generische Validierung vor der Barcode-Spezifischen Prüfung
                def validate_input(input_number):
                    if not input_number:
                        return False, "Nummer darf nicht leer sein"
                    if len(input_number) != 22:
                        return False, f"Ungültige Länge. Erwartet: 22, Tatsächlich: {len(input_number)}"
                    if not input_number.isdigit():
                        return False, "Nummer darf nur Ziffern enthalten"
                    return True, None

                if number and action == "save1":
                    # Generische Validierung
                    is_generic_valid, generic_error = validate_input(number)
                    if not is_generic_valid:
                        message = generic_error
                        color = "red"
                        app.logger.warning(f"Ungültige Eingabe: {number} - {generic_error}")
                        
                        # Holen der letzten Einträge vor dem Rendern
                        day_entries, second_day_entries = get_last_entries()
                        
                        return render_template(
                            "index.html",
                            message=message,
                            color=color,
                            day_entries=day_entries,
                            second_day_entries=second_day_entries
                        )
                    
                    # Barcode validieren für Datenbank 1
                    is_valid, parsed_details, validation_message = validate_barcode(number, db_stage=1)
                    
                    if not is_valid:
                        message = validation_message
                        color = "red"
                        app.logger.warning(f"Ungültiger Barcode: {number} - {validation_message}")
                        
                        # Holen der letzten Einträge vor dem Rendern
                        day_entries, second_day_entries = get_last_entries()
                        
                        return render_template(
                            "index.html",
                            message=message,
                            color=color,
                            day_entries=day_entries,
                            second_day_entries=second_day_entries
                        )
                    
                    # Handle first form (Database 1) with validated constant part
                    constant_part = parsed_details['constant_part']
                    with sqlite3.connect(db_path_1) as conn1:
                        cursor1 = conn1.cursor()
                        cursor1.execute("SELECT timestamp FROM numbers WHERE number = ?", (constant_part,))
                        entry1 = cursor1.fetchone()

                        if not entry1:
                            cursor1.execute("INSERT INTO numbers (number, timestamp) VALUES (?, ?)", 
                                          (constant_part, datetime.datetime.now().isoformat()))
                            conn1.commit()
                            message = "Nummer erfolgreich gespeichert (Thermeneintritt)!"
                            color = "green"
                            app.logger.info(f"Neue Nummer in DB1 gespeichert: {constant_part} (Original: {number})")
                        else:
                            # Format timestamp: replace 'T' with space
                            timestamp1 = entry1[0].split('.')[0].replace('T', ' ')
                            message = f"Nummer bereits am {timestamp1} gespeichert! Kein Zutritt möglich."
                            color = "red"
                            app.logger.warning(f"Duplikat in DB1 versucht: {constant_part} (Original: {number})")
                
                elif number2 and action == "save2":
                    # Generische Validierung
                    is_generic_valid, generic_error = validate_input(number2)
                    if not is_generic_valid:
                        message = generic_error
                        color = "red"
                        app.logger.warning(f"Ungültige Eingabe: {number2} - {generic_error}")
                        
                        # Holen der letzten Einträge vor dem Rendern
                        day_entries, second_day_entries = get_last_entries()
                        
                        return render_template(
                            "index.html",
                            message=message,
                            color=color,
                            day_entries=day_entries,
                            second_day_entries=second_day_entries
                        )
                    
                    # Barcode validieren für Datenbank 2
                    is_valid, parsed_details, validation_message = validate_barcode(number2, db_stage=2)
                    
                    if not is_valid:
                        message = validation_message
                        color = "red"
                        app.logger.warning(f"Ungültiger Barcode: {number2} - {validation_message}")
                        
                        # Holen der letzten Einträge vor dem Rendern
                        day_entries, second_day_entries = get_last_entries()
                        
                        return render_template(
                            "index.html",
                            message=message,
                            color=color,
                            day_entries=day_entries,
                            second_day_entries=second_day_entries
                        )
                    
                    # NEUE PRÜFUNG: Nur Kategorie 60 (Wohnmobil) darf in DB2 gespeichert werden
                    if parsed_details['category_code'] != "60":
                        message = f"Nur Wohnmobilisten (Kategorie 60) dürfen hier gespeichert werden. Aktuelle Kategorie: {parsed_details['category_code']} ({parsed_details['category']})"
                        color = "red"
                        app.logger.warning(f"Ungültige Kategorie für DB2: {parsed_details['category_code']} (Original: {number2})")
                        
                        # Holen der letzten Einträge vor dem Rendern
                        day_entries, second_day_entries = get_last_entries()
                        
                        return render_template(
                            "index.html",
                            message=message,
                            color=color,
                            day_entries=day_entries,
                            second_day_entries=second_day_entries
                        )
                    
                    # Handle second form (check DB1 and save to DB2)
                    constant_part = parsed_details['constant_part']
                    with sqlite3.connect(db_path_1) as conn1, sqlite3.connect(db_path_2) as conn2:
                        cursor1 = conn1.cursor()
                        cursor2 = conn2.cursor()
                        
                        cursor1.execute("SELECT timestamp FROM numbers WHERE number = ?", (constant_part,))
                        entry1 = cursor1.fetchone()
                        cursor2.execute("SELECT timestamp FROM numbers WHERE number = ?", (constant_part,))
                        entry2 = cursor2.fetchone()

                        if not entry1:
                            message = "Nummer muss erst im ersten Eingabefeld gespeichert werden!"
                            color = "red"
                            app.logger.warning(f"Nummer für DB2 nicht in DB1 gefunden: {constant_part} (Original: {number2})")
                        elif entry1 and not entry2:
                            cursor2.execute("INSERT INTO numbers (number, timestamp) VALUES (?, ?)", 
                                           (constant_part, datetime.datetime.now().isoformat()))
                            conn2.commit()
                            message = "Nummer erfolgreich gespeichert (Zweiter Eintritt nach 12 Nächten)!"
                            color = "green"
                            app.logger.info(f"Neue Nummer in DB2 gespeichert: {constant_part} (Original: {number2})")
                        elif entry1 and entry2:
                            # Format timestamps: replace 'T' with space
                            timestamp1 = entry1[0].split('.')[0].replace('T', ' ')
                            timestamp2 = entry2[0].split('.')[0].replace('T', ' ')
                            message = f"Bereits genutzt: Erst-Eintritt am {timestamp1}, Zweiter Eintritt am {timestamp2}."
                            color = "red"
                            app.logger.warning(f"Duplikat in DB2 versucht: {constant_part} (Original: {number2})")
            except Exception as e:
                message = f"Fehler bei der Verarbeitung: {str(e)}"
                color = "red"
                app.logger.error(f"Fehler bei POST-Anfrage: {str(e)}")

        # Letzte Einträge abrufen (außerhalb der POST-Verarbeitung)
        day_entries, second_day_entries = get_last_entries()

        return render_template(
            "index.html",
            message=message,
            color=color,
            day_entries=day_entries,
            second_day_entries=second_day_entries
        )

    @app.route("/api/check_number", methods=["POST"])
    def api_check_number():
        try:
            number = request.json.get("number", "").strip()
            if not number:
                return jsonify({"error": "Nummer fehlt"}), 400
            
            # Barcode validieren (ohne Unterscheidung der Datenbank-Stage)
            is_valid, parsed_details, validation_message = validate_barcode(number)
            
            if not is_valid:
                return jsonify({
                    "valid": False,
                    "message": validation_message
                })
            
            constant_part = parsed_details['constant_part']
            
            with sqlite3.connect(db_path_1) as conn1, sqlite3.connect(db_path_2) as conn2:
                cursor1 = conn1.cursor()
                cursor2 = conn2.cursor()

                cursor1.execute("SELECT timestamp FROM numbers WHERE number = ?", (constant_part,))
                entry1 = cursor1.fetchone()
                cursor2.execute("SELECT timestamp FROM numbers WHERE number = ?", (constant_part,))
                entry2 = cursor2.fetchone()

            return jsonify({
                "valid": True,
                "constant_part": constant_part,
                "exists_in_db1": bool(entry1),
                "exists_in_db2": bool(entry2),
                "timestamp_db1": entry1[0] if entry1 else None,
                "timestamp_db2": entry2[0] if entry2 else None,
                **parsed_details
            })
        except Exception as e:
            app.logger.error(f"API-Fehler: {str(e)}")
            return jsonify({"error": str(e)}), 500

    @app.route("/health", methods=["GET"])
    def health_check():
        """Endpunkt zur Überprüfung, ob der Dienst läuft"""
        return jsonify({"status": "ok", "timestamp": datetime.datetime.now().isoformat()})

# Dies ist für direkte Ausführung des Skripts
app = create_app()

if __name__ == "__main__":
    app.run(debug=False, host='0.0.0.0', port=5000)