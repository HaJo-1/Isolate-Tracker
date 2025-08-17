import sqlite3
import csv

DB_NAME = "isolates.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("CREATE TABLE IF NOT EXISTS statuses (id INTEGER PRIMARY KEY, name TEXT UNIQUE)")
        c.execute("CREATE TABLE IF NOT EXISTS isolates (id INTEGER PRIMARY KEY, isolate_name TEXT, date_of_streak TEXT, status_id INTEGER, media_type TEXT, notes TEXT, FOREIGN KEY(status_id) REFERENCES statuses(id))")
        c.execute("CREATE TABLE IF NOT EXISTS isolate_catalog (id INTEGER PRIMARY KEY, isolate_name TEXT UNIQUE, media_type TEXT)")
        conn.commit()

def get_statuses():
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT id, name FROM statuses").fetchall()

def add_status(name):
    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute("INSERT INTO statuses (name) VALUES (?)", (name,))
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def add_isolate(data):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("INSERT INTO isolates (isolate_name, date_of_streak, status_id, media_type, notes) VALUES (?, ?, ?, ?, ?)", data)
        conn.commit()

def filter_isolates_by_date(date):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT * FROM isolates WHERE date_of_streak = ? ORDER BY date_of_streak DESC", (date,)).fetchall()

def filter_isolates_by_range(start, end):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT * FROM isolates WHERE date_of_streak BETWEEN ? AND ? ORDER BY date_of_streak DESC", (start, end)).fetchall()

def get_all_isolates(order="DESC"):
    """Gets all isolates, ordered by date."""
    if order.upper() not in ["ASC", "DESC"]:
        # Fallback to default to prevent injection
        order = "DESC"
    with sqlite3.connect(DB_NAME) as conn:
        # Using an f-string is safe here because we've validated the 'order' variable.
        return conn.execute(f"SELECT * FROM isolates ORDER BY date_of_streak {order}").fetchall()

def get_history_for_isolate(name):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT * FROM isolates WHERE isolate_name = ? ORDER BY date_of_streak DESC", (name,)).fetchall()

def import_isolate_list(file_path=None, view_only=False):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        if view_only:
            return cur.execute("SELECT isolate_name, media_type FROM isolate_catalog ORDER BY isolate_name").fetchall()

        try:
            with open(file_path, newline='') as csvfile:
                reader = csv.reader(csvfile)
                count = 0
                for row in reader:
                    if len(row) >= 2:
                        # Using INSERT OR IGNORE to prevent duplicates from crashing the import
                        cur.execute("INSERT OR IGNORE INTO isolate_catalog (isolate_name, media_type) VALUES (?, ?)", (row[0], row[1]))
                        if cur.rowcount > 0:
                            count += 1
                conn.commit()
                return (True, count)
        except FileNotFoundError:
            return (False, f"Error: File not found at {file_path}")
        except Exception as e:
            return (False, f"An error occurred: {e}")

def delete_isolate_from_catalog(isolate_name):
    """Deletes an isolate from the catalog and all its associated records."""
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM isolates WHERE isolate_name = ?", (isolate_name,))
        c.execute("DELETE FROM isolate_catalog WHERE isolate_name = ?", (isolate_name,))
        conn.commit()

def delete_isolate_record(record_id):
    """Deletes a single isolate record by its ID."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM isolates WHERE id = ?", (record_id,))
        conn.commit()

def update_isolate_record(record_id, data):
    """Updates a single isolate record."""
    with sqlite3.connect(DB_NAME) as conn:
        query = """UPDATE isolates
                   SET isolate_name = ?, date_of_streak = ?, status_id = ?, media_type = ?, notes = ?
                   WHERE id = ?"""
        conn.execute(query, data + (record_id,))
        conn.commit()

def search_isolates(search_term):
    """Searches for a term in isolate_name, media_type, and notes."""
    with sqlite3.connect(DB_NAME) as conn:
        term = f"%{search_term}%"
        query = """SELECT * FROM isolates
                   WHERE isolate_name LIKE ? OR media_type LIKE ? OR notes LIKE ?
                   ORDER BY date_of_streak DESC"""
        return conn.execute(query, (term, term, term)).fetchall()