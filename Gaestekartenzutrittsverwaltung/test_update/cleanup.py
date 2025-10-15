import sqlite3
import datetime

db_paths = ["numbers.db", "numbers2.db"]
cutoff_time = datetime.datetime.now() - datetime.timedelta(hours=7)
cutoff_str = cutoff_time.isoformat()

for db_path in db_paths:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM numbers WHERE timestamp < ?", (cutoff_str,))
        deleted = cursor.rowcount
        conn.commit()
        print(f"{deleted} Einträge aus {db_path} gelöscht, die älter als 7 Stunden sind.")
