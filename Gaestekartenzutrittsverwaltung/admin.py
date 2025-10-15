import json
import sqlite3
import os
import pandas as pd
import datetime
import logging
import hashlib
import secrets
from functools import wraps
from flask import request, render_template, redirect, url_for, flash, session, Blueprint, send_file, Response

# Logger konfigurieren
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Datenbank für Einstellungen
def init_settings_db():
    """Initialisierung der Einstellungsdatenbank mit verbesserter Fehlerbehandlung"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    settings_db_path = os.path.join(current_dir, "settings.db")
    
    try:
        with sqlite3.connect(settings_db_path) as conn:
            cursor = conn.cursor()
            # Einstellungstabelle erstellen falls nicht vorhanden
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE,
                    value TEXT,
                    description TEXT,
                    type TEXT
                )
            """)
            
            # Standardeinstellungen einfügen, falls noch nicht vorhanden
            default_settings = [
                # Mindestaufenthaltsdauer für verschiedene Kategorien (erster Eintritt)
                ("min_duration_60_db1", "3", "Mindestaufenthalt für Wohnmobil (Kategorie 60) - Erster Eintritt", "number"),
                ("min_duration_20_db1", "4", "Mindestaufenthalt für Behinderte (Kategorie 20) - Erster Eintritt", "number"),
                ("min_duration_40_db1", "4", "Mindestaufenthalt für Begleitperson (Kategorie 40) - Erster Eintritt", "number"),
                ("min_duration_10_db1", "4", "Mindestaufenthalt für Erwachsene (Kategorie 10) - Erster Eintritt", "number"),
                
                # Mindestaufenthaltsdauer für verschiedene Kategorien (zweiter Eintritt)
                ("min_duration_60_db2", "12", "Mindestaufenthalt für Wohnmobil (Kategorie 60) - Zweiter Eintritt", "number"),
                
                # Gesperrte Kategorien
                ("blocked_categories", "30,90,00", "Gesperrte Kategoriecodes (durch Komma getrennt)", "text"),
                
                # Admin-Zugangsdaten - Hash statt Klartext
                ("admin_username", "admin", "Benutzername für Adminbereich", "text"),
                ("admin_password", "vita2025", "Passwort für Adminbereich", "password"),
                
                # Erlaubte Kategorien für zweiten Eintritt
                ("allowed_categories_db2", "60", "Erlaubte Kategorien für zweiten Eintritt", "text"),
                
                # Backup-Einstellungen
                ("backup_interval_days", "7", "Automatisches Backup-Intervall in Tagen", "number"),
                ("last_backup_date", "", "Datum des letzten automatischen Backups", "text"),
                ("backup_enabled", "true", "Automatisches Backup aktivieren", "checkbox"),
                
                # Allgemeine Einstellungen
                ("enable_date_validation", "true", "Validierung des Aufenthaltszeitraums aktivieren", "checkbox"),
                ("show_statistics", "true", "Statistiken auf der Hauptseite anzeigen", "checkbox"),
                
                # Neue Einstellungen für erweiterte Funktionen
                ("log_level", "INFO", "Protokollierungsstufe (DEBUG, INFO, WARNING, ERROR, CRITICAL)", "text"),
                ("max_export_records", "10000", "Maximale Anzahl von Datensätzen pro Export", "number")
            ]
            
            for key, value, description, type_ in default_settings:
                # Nur einfügen wenn noch nicht vorhanden
                cursor.execute("SELECT id FROM settings WHERE key = ?", (key,))
                if not cursor.fetchone():
                    cursor.execute(
                        "INSERT INTO settings (key, value, description, type) VALUES (?, ?, ?, ?)",
                        (key, value, description, type_)
                    )
                    
            conn.commit()
        logger.info(f"Einstellungsdatenbank initialisiert: {settings_db_path}")
        return settings_db_path
    except Exception as e:
        logger.error(f"Fehler bei Initialisierung der Einstellungsdatenbank: {str(e)}")
        return None

def get_settings():
    """Alle Einstellungen aus der Datenbank laden mit verbesserter Fehlerbehandlung"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    settings_db_path = os.path.join(current_dir, "settings.db")
    
    settings = {}
    try:
        with sqlite3.connect(settings_db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT key, value, type FROM settings")
            rows = cursor.fetchall()
            
            for row in rows:
                key = row['key']
                value = row['value']
                type_ = row['type']
                
                # Verbesserte Typ-Konvertierung
                if type_ == 'number':
                    try:
                        settings[key] = int(value)
                    except (ValueError, TypeError):
                        settings[key] = 0
                        logger.warning(f"Ungültiger numerischer Wert für Einstellung '{key}': {value}")
                elif type_ == 'checkbox':
                    settings[key] = value.lower() == 'true'
                elif type_ == 'json':
                    try:
                        settings[key] = json.loads(value)
                    except json.JSONDecodeError:
                        settings[key] = {}
                        logger.warning(f"Ungültiger JSON-Wert für Einstellung '{key}': {value}")
                else:
                    settings[key] = value
        
        return settings
    except Exception as e:
        logger.error(f"Fehler beim Laden der Einstellungen: {str(e)}")
        return {}

def update_setting(key, value):
    """Eine bestimmte Einstellung aktualisieren mit verbesserter Fehlerbehandlung"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    settings_db_path = os.path.join(current_dir, "settings.db")
    
    try:
        with sqlite3.connect(settings_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE settings SET value = ? WHERE key = ?", (value, key))
            rows_affected = cursor.rowcount
            conn.commit()
            
            if rows_affected == 0:
                logger.warning(f"Einstellung '{key}' nicht gefunden")
                return False
            return True
    except Exception as e:
        logger.error(f"Fehler beim Aktualisieren der Einstellung '{key}': {str(e)}")
        return False

def hash_password(password):
    """
    Erzeugt einen sicheren Hash für das angegebene Passwort
    """
    salt = secrets.token_hex(16)
    pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), 
                                  salt.encode('utf-8'), 100000)
    pwdhash_hex = pwdhash.hex()
    return f"{salt}${pwdhash_hex}"

def verify_password(stored_password, provided_password):
    """
    Überprüft, ob das eingegebene Passwort mit dem gespeicherten Hash übereinstimmt
    
    Falls das gespeicherte Passwort noch kein Hash ist (Legacy-Modus),
    wird eine einfache String-Gleichheit überprüft
    """
    # Überprüfen, ob es sich um einen Hash handelt
    if '$' in stored_password:
        salt, stored_hash = stored_password.split('$', 1)
        pwdhash = hashlib.pbkdf2_hmac('sha256', provided_password.encode('utf-8'), 
                                     salt.encode('utf-8'), 100000)
        pwdhash_hex = pwdhash.hex()
        return pwdhash_hex == stored_hash
    else:
        # Legacy-Modus: Direkter Vergleich (unsicher, aber für Kompatibilität)
        return stored_password == provided_password

# Blueprint für Admin-Routen
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# Login-Überprüfungsfunktion
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in', False):
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        settings = get_settings()
        username = request.form.get('username')
        password = request.form.get('password')
        
        stored_username = settings.get('admin_username')
        stored_password = settings.get('admin_password')
        
        if username == stored_username and verify_password(stored_password, password):
            session['admin_logged_in'] = True
            
            # Migration auf sicheren Hash, falls noch kein Hash verwendet wird
            if '$' not in stored_password:
                hashed_password = hash_password(password)
                update_setting('admin_password', hashed_password)
                logger.info(f"Passwort für Benutzer '{username}' auf sicheren Hash aktualisiert")
                
            logger.info(f"Erfolgreiche Anmeldung: {username}")
            return redirect(url_for('admin.dashboard'))
        else:
            error = "Ungültige Zugangsdaten"
            logger.warning(f"Fehlgeschlagene Anmeldung: {username}")
    
    return render_template('admin/login.html', error=error)

@admin_bp.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin.login'))

@admin_bp.route('/')
@login_required
def dashboard():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    settings_db_path = os.path.join(current_dir, "settings.db")
    
    try:
        with sqlite3.connect(settings_db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT id, key, value, description, type FROM settings WHERE key != 'admin_password' ORDER BY id")
            settings = cursor.fetchall()
            
            # Passwort-Einstellung separat holen (aber nicht den Wert)
            cursor.execute("SELECT id, key, description, type FROM settings WHERE key = 'admin_password'")
            password_setting = cursor.fetchone()
            
            # Systemstatistiken hinzufügen
            db_stats = get_db_statistics()
    except Exception as e:
        settings = []
        password_setting = None
        db_stats = {}
        flash(f"Fehler beim Laden der Einstellungen: {str(e)}", "danger")
        logger.error(f"Fehler beim Laden der Dashboard-Daten: {str(e)}")
    
    return render_template('admin/dashboard.html', 
                          settings=settings, 
                          password_setting=password_setting,
                          db_stats=db_stats)

@admin_bp.route('/settings/update', methods=['POST'])
@login_required
def update_settings():
    try:
        for key, value in request.form.items():
            if key.startswith('setting_'):
                setting_key = key[8:]  # Remove 'setting_' prefix
                update_setting(setting_key, value)
        
        # Checkbox-Einstellungen gesondert behandeln (sind nur im Request, wenn sie checked sind)
        current_dir = os.path.dirname(os.path.abspath(__file__))
        settings_db_path = os.path.join(current_dir, "settings.db")
        
        with sqlite3.connect(settings_db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT key FROM settings WHERE type = 'checkbox'")
            checkbox_settings = [row['key'] for row in cursor.fetchall()]
            
            for key in checkbox_settings:
                checkbox_value = 'true' if f'setting_{key}' in request.form else 'false'
                update_setting(key, checkbox_value)
                
        flash("Einstellungen erfolgreich aktualisiert", "success")
        logger.info("Einstellungen wurden aktualisiert")
    except Exception as e:
        flash(f"Fehler beim Aktualisieren der Einstellungen: {str(e)}", "danger")
        logger.error(f"Fehler beim Aktualisieren der Einstellungen: {str(e)}")
    
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/password/update', methods=['POST'])
@login_required
def update_password():
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    settings = get_settings()
    stored_password = settings.get('admin_password')
    
    if not verify_password(stored_password, current_password):
        flash("Aktuelles Passwort ist nicht korrekt", "danger")
    elif new_password != confirm_password:
        flash("Neue Passwörter stimmen nicht überein", "danger")
    elif not new_password:
        flash("Neues Passwort darf nicht leer sein", "danger")
    else:
        # Hash für neues Passwort erzeugen
        hashed_password = hash_password(new_password)
        if update_setting('admin_password', hashed_password):
            flash("Passwort erfolgreich aktualisiert", "success")
            logger.info("Admin-Passwort wurde aktualisiert")
        else:
            flash("Fehler beim Aktualisieren des Passworts", "danger")
            logger.error("Fehler beim Aktualisieren des Admin-Passworts")
    
    return redirect(url_for('admin.dashboard'))

# Funktionen um die Einstellungen in die Hauptanwendung zu integrieren

def get_min_duration(category_code, db_stage):
    """Mindestaufenthaltsdauer für eine Kategorie abrufen"""
    settings = get_settings()
    setting_key = f"min_duration_{category_code}_db{db_stage}"
    
    # Fallback-Werte falls Einstellung nicht gefunden wird
    if db_stage == 1:
        default_value = 3 if category_code == "60" else 4
    else:  # db_stage == 2
        default_value = 12 if category_code == "60" else 4
    
    return settings.get(setting_key, default_value)

def get_blocked_categories():
    """Liste der gesperrten Kategorien abrufen"""
    settings = get_settings()
    blocked_categories_str = settings.get("blocked_categories", "30,90,00")
    return [cat.strip() for cat in blocked_categories_str.split(",") if cat.strip()]

def get_allowed_categories_db2():
    """Liste der erlaubten Kategorien für zweiten Eintritt abrufen"""
    settings = get_settings()
    allowed_cats_str = settings.get("allowed_categories_db2", "60")
    return [cat.strip() for cat in allowed_cats_str.split(",") if cat.strip()]

def is_date_validation_enabled():
    """Prüfen ob Datumsvalidierung aktiviert ist"""
    settings = get_settings()
    return settings.get("enable_date_validation", True)

# VERBESSERTE EXPORTFUNKTION
def export_db_to_excel(db_path, output_file=None, filter_options=None):
    """
    Exportiert Datenbankeinträge nach Excel mit zusätzlichen Filteroptionen
    
    Args:
        db_path (str): Pfad zur SQLite-Datenbank
        output_file (str, optional): Pfad zur Ausgabedatei
        filter_options (dict, optional): Filteroptionen für den Export
            - date_from: Startdatum (YYYY-MM-DD)
            - date_to: Enddatum (YYYY-MM-DD)
            - limit: Maximale Anzahl von Datensätzen
            - order_by: Sortierkriterium ('id', 'timestamp', 'number')
            - order_dir: Sortierrichtung ('ASC', 'DESC')
    
    Returns:
        str: Pfad zur erstellten Excel-Datei
    """
    try:
        # Default-Filteroptionen
        if filter_options is None:
            filter_options = {}
        
        date_from = filter_options.get('date_from')
        date_to = filter_options.get('date_to')
        limit = filter_options.get('limit')
        order_by = filter_options.get('order_by', 'timestamp')
        order_dir = filter_options.get('order_dir', 'DESC')
        
        # Sortierfeld validieren
        valid_order_fields = ['id', 'number', 'timestamp']
        if order_by not in valid_order_fields:
            order_by = 'timestamp'
        
        # Sortierrichtung validieren
        if order_dir not in ['ASC', 'DESC']:
            order_dir = 'DESC'
        
        # SQL-Abfrage aufbauen
        query = "SELECT id, number, timestamp FROM numbers"
        params = []
        
        # Datumsfilter hinzufügen
        where_clauses = []
        if date_from:
            where_clauses.append("timestamp >= ?")
            params.append(date_from)
        if date_to:
            where_clauses.append("timestamp <= ?")
            params.append(date_to)
        
        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)
        
        # Sortierung hinzufügen
        query += f" ORDER BY {order_by} {order_dir}"
        
        # Limit hinzufügen
        if limit:
            query += " LIMIT ?"
            params.append(int(limit))
        
        # Verbindung zur Datenbank herstellen
        with sqlite3.connect(db_path) as conn:
            # SQL-Abfrage ausführen
            df = pd.read_sql_query(query, conn, params=params)
            
            # Zeitstempel formatieren
            df['timestamp'] = df['timestamp'].apply(
                lambda x: x.replace('T', ' ').split('.')[0] if isinstance(x, str) and 'T' in x else x
            )
            
            # Wenn keine Ausgabedatei angegeben wurde, einen Namen generieren
            if not output_file:
                db_name = os.path.basename(db_path).split('.')[0]
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"{db_name}_export_{timestamp}.xlsx"
            
            # Nach Excel exportieren
            writer = pd.ExcelWriter(output_file, engine='openpyxl')
            df.to_excel(writer, sheet_name='Datenbankeinträge', index=False)
            
            # Excel-Datei formatieren
            workbook = writer.book
            worksheet = writer.sheets['Datenbankeinträge']
            
            # Spaltenbreiten anpassen
            for idx, col in enumerate(['A', 'B', 'C']):  # ID, Nummer, Zeitstempel
                if idx == 0:
                    worksheet.column_dimensions[col].width = 10  # ID
                elif idx == 1:
                    worksheet.column_dimensions[col].width = 25  # Nummer
                else:
                    worksheet.column_dimensions[col].width = 20  # Zeitstempel
            
            # Überschrift formatieren (fett)
            for cell in worksheet[1]:
                cell.font = cell.font.copy(bold=True)
            
            # Excel-Datei speichern
            writer.close()
            
            logger.info(f"Datenbank nach Excel exportiert: {output_file} ({len(df)} Datensätze)")
            return output_file
            
    except Exception as e:
        logger.error(f"Fehler beim Exportieren der Datenbank: {str(e)}")
        return None

def count_db_entries(db_path, date_from=None, date_to=None):
    """
    Zählt die Anzahl der Einträge in einer SQLite-Datenbank mit optionalem Datumsfilter
    
    Args:
        db_path (str): Pfad zur SQLite-Datenbank
        date_from (str, optional): Startdatum (ISO-Format)
        date_to (str, optional): Enddatum (ISO-Format)
        
    Returns:
        int: Anzahl der Einträge in der Tabelle 'numbers'
    """
    try:
        query = "SELECT COUNT(*) FROM numbers"
        params = []
        
        # Datumsfilter hinzufügen
        where_clauses = []
        if date_from:
            where_clauses.append("timestamp >= ?")
            params.append(date_from)
        if date_to:
            where_clauses.append("timestamp <= ?")
            params.append(date_to)
        
        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)
        
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            count = cursor.fetchone()[0]
            return count
    except Exception as e:
        logger.error(f"Fehler beim Zählen der Datenbankeinträge: {str(e)}")
        return -1

def count_excel_entries(excel_path):
    """
    Zählt die Anzahl der Einträge in einer Excel-Datei
    
    Args:
        excel_path (str): Pfad zur Excel-Datei
        
    Returns:
        int: Anzahl der Einträge in der Excel-Datei (ohne Kopfzeile)
    """
    try:
        df = pd.read_excel(excel_path)
        return len(df)
    except Exception as e:
        logger.error(f"Fehler beim Zählen der Excel-Einträge: {str(e)}")
        return -1

def cleanup_database(db_path, older_than=None):
    """
    Löscht Einträge aus einer SQLite-Datenbank, optional nur ältere als ein bestimmtes Datum
    
    Args:
        db_path (str): Pfad zur SQLite-Datenbank
        older_than (str, optional): ISO-Datum, ältere Einträge werden gelöscht
        
    Returns:
        int: Anzahl der gelöschten Einträge
    """
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            if older_than:
                # Sicherheitsabfrage vor dem Löschen
                cursor.execute("SELECT COUNT(*) FROM numbers WHERE timestamp < ?", (older_than,))
                count = cursor.fetchone()[0]
                
                # Nur ältere Einträge löschen
                cursor.execute("DELETE FROM numbers WHERE timestamp < ?", (older_than,))
            else:
                # Sicherheitsabfrage vor dem Löschen
                cursor.execute("SELECT COUNT(*) FROM numbers")
                count = cursor.fetchone()[0]
                
                # Alle Einträge löschen
                cursor.execute("DELETE FROM numbers")
            
            # Commit der Transaktion
            conn.commit()
            
            logger.info(f"Datenbank bereinigt: {os.path.basename(db_path)}, {count} Einträge gelöscht")
            return count
    except Exception as e:
        logger.error(f"Fehler beim Löschen aus {os.path.basename(db_path)}: {str(e)}")
        return -1

def backup_database(db_path, backup_dir=None):
    """
    Erstellt ein Backup einer SQLite-Datenbank
    
    Args:
        db_path (str): Pfad zur SQLite-Datenbank
        backup_dir (str, optional): Verzeichnis für das Backup
        
    Returns:
        str: Pfad zur Backup-Datei oder None bei Fehler
    """
    try:
        if not os.path.exists(db_path):
            logger.error(f"Datenbank nicht gefunden: {db_path}")
            return None
        
        # Backup-Verzeichnis festlegen
        if not backup_dir:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            backup_dir = os.path.join(current_dir, "backups")
        
        # Backup-Verzeichnis erstellen, falls es nicht existiert
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        
        # Backup-Dateinamen generieren
        db_name = os.path.basename(db_path)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(backup_dir, f"{db_name}_{timestamp}.bak")
        
        # Datei kopieren
        with sqlite3.connect(db_path) as src_conn:
            src_conn.backup(sqlite3.connect(backup_file))
        
        logger.info(f"Datenbank-Backup erstellt: {backup_file}")
        return backup_file
    
    except Exception as e:
        logger.error(f"Fehler beim Erstellen des Backups: {str(e)}")
        return None

def get_db_statistics():
    """
    Sammelt Statistiken über die Datenbanken
    
    Returns:
        dict: Statistiken über die Datenbanken
    """
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        db_path_1 = os.path.join(current_dir, "numbers.db")
        db_path_2 = os.path.join(current_dir, "numbers2.db")
        
        stats = {}
        
        # Gesamtzahlen
        stats['total_db1'] = count_db_entries(db_path_1)
        stats['total_db2'] = count_db_entries(db_path_2)
        
        # Heutige Einträge
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        tomorrow = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        stats['today_db1'] = count_db_entries(db_path_1, today, tomorrow)
        stats['today_db2'] = count_db_entries(db_path_2, today, tomorrow)
        
        # Einträge der letzten 7 Tage
        last_week = (datetime.datetime.now() - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
        stats['week_db1'] = count_db_entries(db_path_1, last_week)
        stats['week_db2'] = count_db_entries(db_path_2, last_week)
        
        # Einträge der letzten 30 Tage
        last_month = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
        stats['month_db1'] = count_db_entries(db_path_1, last_month)
        stats['month_db2'] = count_db_entries(db_path_2, last_month)
        
        # Kategorieverteilung (wäre hier möglich, erfordert aber weitere Implementierung)
        
        return stats
    except Exception as e:
        logger.error(f"Fehler beim Sammeln der Datenbankstatistiken: {str(e)}")
        return {}

# NEUE ADMIN-ROUTEN

@admin_bp.route('/database')
@login_required
def database_management():
    """Seite zur Datenbankverwaltung"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    db_path_1 = os.path.join(current_dir, "numbers.db")
    db_path_2 = os.path.join(current_dir, "numbers2.db")
    
    # Aktuelle Anzahl der Einträge abrufen
    db1_count = count_db_entries(db_path_1)
    db2_count = count_db_entries(db_path_2)
    
    # Statistiken abrufen
    db_stats = get_db_statistics()
    
    # Liste der vorhandenen Excel-Exporte abrufen (nur die neuesten 5)
    exports_dir = current_dir
    excel_files = []
    
    for file in os.listdir(exports_dir):
        if file.endswith('.xlsx') and ('export' in file.lower()):
            file_path = os.path.join(exports_dir, file)
            mod_time = os.path.getmtime(file_path)
            excel_files.append((file, mod_time))
    
    # Nach Änderungszeit sortieren (neueste zuerst)
    excel_files.sort(key=lambda x: x[1], reverse=True)
    excel_files = [file for file, _ in excel_files[:5]]  # Nur die neuesten 5 behalten
    
    # Liste der Backups abrufen (falls vorhanden)
    backup_dir = os.path.join(current_dir, "backups")
    backups = []
    
    if os.path.exists(backup_dir):
        for file in os.listdir(backup_dir):
            if file.endswith('.bak'):
                file_path = os.path.join(backup_dir, file)
                mod_time = os.path.getmtime(file_path)
                creation_date = datetime.datetime.fromtimestamp(mod_time).strftime("%d.%m.%Y %H:%M:%S")
                size = os.path.getsize(file_path) / (1024 * 1024)  # Größe in MB
                backups.append((file, creation_date, f"{size:.2f} MB"))
        
        # Nach Änderungszeit sortieren (neueste zuerst)
        backups.sort(key=lambda x: x[0], reverse=True)
        backups = backups[:5]  # Nur die neuesten 5 anzeigen
    
    return render_template('admin/database.html', 
                          db1_count=db1_count,
                          db2_count=db2_count,
                          db_stats=db_stats,
                          excel_files=excel_files,
                          backups=backups)

@admin_bp.route('/export_excel', methods=['POST'])
@login_required
def export_excel():
    """Excel-Export mit Filteroptionen"""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        db_choice = request.form.get('db_choice', 'both')
        
        # Filteroptionen aus dem Formular abrufen
        filter_options = {
            'date_from': request.form.get('date_from'),
            'date_to': request.form.get('date_to'),
            'limit': request.form.get('limit'),
            'order_by': request.form.get('order_by', 'timestamp'),
            'order_dir': request.form.get('order_dir', 'DESC')
        }
        
        # Dateinamen für Export generieren
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if db_choice == '1' or db_choice == 'both':
            db_path_1 = os.path.join(current_dir, "numbers.db")
            export_file_1 = os.path.join(current_dir, f"thermen_export_{timestamp}.xlsx")
            export_db_to_excel(db_path_1, export_file_1, filter_options)
            
        if db_choice == '2' or db_choice == 'both':
            db_path_2 = os.path.join(current_dir, "numbers2.db")
            export_file_2 = os.path.join(current_dir, f"zweiteintritt_export_{timestamp}.xlsx")
            export_db_to_excel(db_path_2, export_file_2, filter_options)
        
        flash(f"Excel-Export erfolgreich erstellt. Die Datei(en) finden Sie in der Liste unten.", "success")
        logger.info(f"Excel-Export erstellt: Datenbank(en): {db_choice}")
    except Exception as e:
        flash(f"Fehler beim Exportieren: {str(e)}", "danger")
        logger.error(f"Fehler beim Excel-Export: {str(e)}")
    
    return redirect(url_for('admin.database_management'))

@admin_bp.route('/download_excel/<filename>')
@login_required
def download_excel(filename):
    """Excel-Datei herunterladen"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(current_dir, filename)
    
    if os.path.exists(file_path) and filename.endswith('.xlsx'):
        return send_file(file_path, as_attachment=True)
    else:
        flash("Die angeforderte Excel-Datei konnte nicht gefunden werden.", "danger")
        return redirect(url_for('admin.database_management'))

@admin_bp.route('/backup_db', methods=['POST'])
@login_required
def backup_db_route():
    """Datenbank-Backup erstellen"""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        backup_choice = request.form.get('backup_db_choice', 'both')
        
        if backup_choice == '1' or backup_choice == 'both':
            db_path_1 = os.path.join(current_dir, "numbers.db")
            backup_file_1 = backup_database(db_path_1)
            if backup_file_1:
                flash(f"Backup für Thermendatenbank erstellt: {os.path.basename(backup_file_1)}", "success")
            
        if backup_choice == '2' or backup_choice == 'both':
            db_path_2 = os.path.join(current_dir, "numbers2.db")
            backup_file_2 = backup_database(db_path_2)
            if backup_file_2:
                flash(f"Backup für Zweiteintrittsdatenbank erstellt: {os.path.basename(backup_file_2)}", "success")
        
        logger.info(f"Manuelle Backups erstellt: Datenbank(en): {backup_choice}")
    except Exception as e:
        flash(f"Fehler beim Erstellen des Backups: {str(e)}", "danger")
        logger.error(f"Fehler beim Datenbank-Backup: {str(e)}")
    
    return redirect(url_for('admin.database_management'))

@admin_bp.route('/download_backup/<filename>')
@login_required
def download_backup(filename):
    """Backup-Datei herunterladen"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    backup_dir = os.path.join(current_dir, "backups")
    file_path = os.path.join(backup_dir, filename)
    
    if os.path.exists(file_path) and filename.endswith('.bak'):
        return send_file(file_path, as_attachment=True)
    else:
        flash("Die angeforderte Backup-Datei konnte nicht gefunden werden.", "danger")
        return redirect(url_for('admin.database_management'))

@admin_bp.route('/restore_backup', methods=['POST'])
@login_required
def restore_backup():
    """Backup wiederherstellen"""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        backup_dir = os.path.join(current_dir, "backups")
        
        backup_file = request.form.get('backup_file')
        db_target = request.form.get('db_target')
        confirm_restore = request.form.get('confirm_restore') == 'on'
        
        if not backup_file or not db_target or not confirm_restore:
            flash("Bitte wählen Sie eine Backup-Datei und bestätigen Sie die Wiederherstellung.", "danger")
            return redirect(url_for('admin.database_management'))
        
        # Pfade für Backup-Datei und Zieldatenbank
        backup_path = os.path.join(backup_dir, backup_file)
        
        if db_target == '1':
            target_path = os.path.join(current_dir, "numbers.db")
            db_name = "Thermendatenbank (DB1)"
        else:  # db_target == '2'
            target_path = os.path.join(current_dir, "numbers2.db")
            db_name = "Zweiteintrittsdatenbank (DB2)"
        
        # Überprüfen, ob die Backup-Datei existiert
        if not os.path.exists(backup_path):
            flash(f"Die ausgewählte Backup-Datei existiert nicht: {backup_file}", "danger")
            return redirect(url_for('admin.database_management'))
        
        # Ein vorübergehendes Backup der aktuellen Datenbank erstellen
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_backup = os.path.join(backup_dir, f"pre_restore_{os.path.basename(target_path)}_{timestamp}.bak")
        
        with sqlite3.connect(target_path) as src_conn:
            src_conn.backup(sqlite3.connect(temp_backup))
        
        # Die Backup-Datei in die Zieldatenbank kopieren
        with sqlite3.connect(backup_path) as src_conn:
            src_conn.backup(sqlite3.connect(target_path))
        
        flash(f"Backup erfolgreich wiederhergestellt: {backup_file} → {db_name}", "success")
        logger.info(f"Backup wiederhergestellt: {backup_file} → {db_name}")
    except Exception as e:
        flash(f"Fehler bei der Wiederherstellung des Backups: {str(e)}", "danger")
        logger.error(f"Fehler bei Backup-Wiederherstellung: {str(e)}")
    
    return redirect(url_for('admin.database_management'))

@admin_bp.route('/cleanup_db', methods=['POST'])
@login_required
def cleanup_db_route():
    """Datenbank bereinigen"""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        cleanup_choice = request.form.get('cleanup_db_choice', 'both')
        older_than = request.form.get('older_than')
        confirm_cleanup = request.form.get('confirm_cleanup') == 'on'
        
        if not confirm_cleanup:
            flash("Bitte bestätigen Sie die Löschung.", "danger")
            return redirect(url_for('admin.database_management'))
        
        deleted_count_1 = 0
        deleted_count_2 = 0
        
        if cleanup_choice == '1' or cleanup_choice == 'both':
            db_path_1 = os.path.join(current_dir, "numbers.db")
            # Automatisches Backup vor dem Löschen
            backup_database(db_path_1)
            deleted_count_1 = cleanup_database(db_path_1, older_than)
            
        if cleanup_choice == '2' or cleanup_choice == 'both':
            db_path_2 = os.path.join(current_dir, "numbers2.db")
            # Automatisches Backup vor dem Löschen
            backup_database(db_path_2)
            deleted_count_2 = cleanup_database(db_path_2, older_than)
        
        if older_than:
            message = f"Datensätze vor {older_than} gelöscht: "
        else:
            message = f"Alle Datensätze gelöscht: "
            
        if cleanup_choice == '1':
            message += f"Thermendatenbank: {deleted_count_1} Einträge"
        elif cleanup_choice == '2':
            message += f"Zweiteintrittsdatenbank: {deleted_count_2} Einträge"
        else:
            message += f"Thermendatenbank: {deleted_count_1} Einträge, Zweiteintrittsdatenbank: {deleted_count_2} Einträge"
            
        flash(message, "success")
        logger.info(f"Datenbank-Bereinigung durchgeführt: {message}")
    except Exception as e:
        flash(f"Fehler bei der Datenbankbereinigung: {str(e)}", "danger")
        logger.error(f"Fehler bei Datenbank-Bereinigung: {str(e)}")
    
    return redirect(url_for('admin.database_management'))

@admin_bp.route('/compare_counts', methods=['POST'])
@login_required
def compare_counts():
    """Vergleich der Anzahl der Einträge in DB und Excel"""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        excel_file_1 = request.form.get('excel_file_1')
        excel_file_2 = request.form.get('excel_file_2')
        
        db_path_1 = os.path.join(current_dir, "numbers.db")
        db_path_2 = os.path.join(current_dir, "numbers2.db")
        
        results = []
        
        if excel_file_1:
            excel_path_1 = os.path.join(current_dir, excel_file_1)
            db_count_1 = count_db_entries(db_path_1)
            excel_count_1 = count_excel_entries(excel_path_1)
            
            match = db_count_1 == excel_count_1
            status = "Übereinstimmung" if match else f"Unterschied: {abs(db_count_1 - excel_count_1)} Einträge Differenz"
            
            results.append({
                'name': 'Thermendatenbank (DB1)',
                'db_count': db_count_1,
                'excel_count': excel_count_1,
                'excel_file': excel_file_1,
                'match': match,
                'status': status
            })
        
        if excel_file_2:
            excel_path_2 = os.path.join(current_dir, excel_file_2)
            db_count_2 = count_db_entries(db_path_2)
            excel_count_2 = count_excel_entries(excel_path_2)
            
            match = db_count_2 == excel_count_2
            status = "Übereinstimmung" if match else f"Unterschied: {abs(db_count_2 - excel_count_2)} Einträge Differenz"
            
            results.append({
                'name': 'Zweiteintrittsdatenbank (DB2)',
                'db_count': db_count_2,
                'excel_count': excel_count_2,
                'excel_file': excel_file_2,
                'match': match,
                'status': status
            })
        
        return render_template('admin/compare_results.html', results=results)
    except Exception as e:
        flash(f"Fehler beim Vergleich der Datenbanken: {str(e)}", "danger")
        logger.error(f"Fehler beim Datenbank-Vergleich: {str(e)}")
        return redirect(url_for('admin.database_management'))

@admin_bp.route('/search')
@login_required
def search_entries():
    """Datenbanksuche anzeigen"""
    return render_template('admin/search.html')

@admin_bp.route('/search', methods=['POST'])
@login_required
def search_results():
    """Suchergebnisse anzeigen"""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        search_term = request.form.get('search_term', '').strip()
        search_db_choice = request.form.get('search_db_choice', 'both')
        
        if not search_term:
            flash("Bitte geben Sie einen Suchbegriff ein.", "danger")
            return redirect(url_for('admin.search_entries'))
        
        # Wildcards für die LIKE-Suche
        search_pattern = f"%{search_term}%"
        
        results = []
        count = 0
        
        # Suche in DB1
        if search_db_choice == '1' or search_db_choice == 'both':
            db_path_1 = os.path.join(current_dir, "numbers.db")
            with sqlite3.connect(db_path_1) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, number, timestamp FROM numbers WHERE number LIKE ? ORDER BY timestamp DESC LIMIT 50",
                    (search_pattern,)
                )
                for row in cursor.fetchall():
                    results.append({
                        'id': row['id'],
                        'number': row['number'],
                        'timestamp': row['timestamp'].replace('T', ' ').split('.')[0],
                        'db_name': 'Thermendatenbank (DB1)'
                    })
        
        # Suche in DB2
        if search_db_choice == '2' or search_db_choice == 'both':
            db_path_2 = os.path.join(current_dir, "numbers2.db")
            with sqlite3.connect(db_path_2) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, number, timestamp FROM numbers WHERE number LIKE ? ORDER BY timestamp DESC LIMIT 50",
                    (search_pattern,)
                )
                for row in cursor.fetchall():
                    results.append({
                        'id': row['id'],
                        'number': row['number'],
                        'timestamp': row['timestamp'].replace('T', ' ').split('.')[0],
                        'db_name': 'Zweiteintrittsdatenbank (DB2)'
                    })
        
        # Nach Zeitstempel sortieren (neueste zuerst)
        results.sort(key=lambda x: x['timestamp'], reverse=True)
        
        # Anzahl der Ergebnisse
        count = len(results)
        
        return render_template('admin/search_results.html', 
                              results=results, 
                              count=count, 
                              search_term=search_term)
    except Exception as e:
        flash(f"Fehler bei der Datenbanksuche: {str(e)}", "danger")
        logger.error(f"Fehler bei Datenbanksuche: {str(e)}")
        return redirect(url_for('admin.search_entries'))

@admin_bp.route('/statistics')
@login_required
def show_statistics():
    """Detaillierte Statistiken anzeigen"""
    try:
        # Allgemeine Statistiken abrufen
        basic_stats = get_db_statistics()
        stats = {}
        
        current_dir = os.path.dirname(os.path.abspath(__file__))
        db_path_1 = os.path.join(current_dir, "numbers.db")
        db_path_2 = os.path.join(current_dir, "numbers2.db")
        
        # Statistiken aus basic_stats übernehmen
        stats.update(basic_stats)
        
        # Gesamtzahlen
        stats['total_db1'] = count_db_entries(db_path_1)
        stats['total_db2'] = count_db_entries(db_path_2)
        
        # Aktuelle und Vortags-Daten
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        tomorrow = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        day_before_yesterday = (datetime.datetime.now() - datetime.timedelta(days=2)).strftime("%Y-%m-%d")
        
        stats['today_db1'] = count_db_entries(db_path_1, today, tomorrow)
        stats['today_db2'] = count_db_entries(db_path_2, today, tomorrow)
        
        stats['yesterday_db1'] = count_db_entries(db_path_1, yesterday, today)
        stats['yesterday_db2'] = count_db_entries(db_path_2, yesterday, today)
        
        day_before_db1 = count_db_entries(db_path_1, day_before_yesterday, yesterday)
        day_before_db2 = count_db_entries(db_path_2, day_before_yesterday, yesterday)
        
        # Wachstumsrate berechnen
        if day_before_db1 > 0:
            stats['growth_db1'] = ((stats['yesterday_db1'] - day_before_db1) / day_before_db1) * 100
        else:
            stats['growth_db1'] = 0
            
        if day_before_db2 > 0:
            stats['growth_db2'] = ((stats['yesterday_db2'] - day_before_db2) / day_before_db2) * 100
        else:
            stats['growth_db2'] = 0
        
        # Wochenstatistiken
        week_start = (datetime.datetime.now() - datetime.timedelta(days=datetime.datetime.now().weekday())).strftime("%Y-%m-%d")
        stats['week_db1'] = count_db_entries(db_path_1, week_start)
        stats['week_db2'] = count_db_entries(db_path_2, week_start)
        
        # Monatsstatistiken
        month_start = datetime.datetime.now().replace(day=1).strftime("%Y-%m-%d")
        stats['month_db1'] = count_db_entries(db_path_1, month_start)
        stats['month_db2'] = count_db_entries(db_path_2, month_start)
        
        # Zeitraumstatistiken
        last30_date = (datetime.datetime.now() - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
        last90_date = (datetime.datetime.now() - datetime.timedelta(days=90)).strftime("%Y-%m-%d")
        last365_date = (datetime.datetime.now() - datetime.timedelta(days=365)).strftime("%Y-%m-%d")
        
        stats['last30_db1'] = count_db_entries(db_path_1, last30_date)
        stats['last30_db2'] = count_db_entries(db_path_2, last30_date)
        
        stats['last90_db1'] = count_db_entries(db_path_1, last90_date)
        stats['last90_db2'] = count_db_entries(db_path_2, last90_date)
        
        stats['last365_db1'] = count_db_entries(db_path_1, last365_date)
        stats['last365_db2'] = count_db_entries(db_path_2, last365_date)
        
        return render_template('admin/statistics.html', stats=stats)
    except Exception as e:
        flash(f"Fehler beim Laden der Statistiken: {str(e)}", "danger")
        logger.error(f"Fehler beim Laden der Statistiken: {str(e)}")
        return redirect(url_for('admin.dashboard'))