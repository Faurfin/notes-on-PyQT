import sqlite3
import os
from datetime import datetime

DB_FILENAME = 'notes_app.db'

def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

def get_connection():
    conn = sqlite3.connect(DB_FILENAME)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('PRAGMA foreign_keys = ON')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    ''')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        content TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    ''')
    conn.commit()
    conn.close()

def create_user(username, password):
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cur.execute('INSERT INTO users (username, password, created_at) VALUES (?, ?, ?)', (username, password, now))
        conn.commit()
        user_id = cur.lastrowid
    except sqlite3.IntegrityError:
        user_id = None
    conn.close()
    return user_id

def validate_user(username, password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT id FROM users WHERE username = ? AND password = ?', (username, password))
    row = cur.fetchone()
    conn.close()
    if row:
        return row['id']
    return None

def get_user_by_id(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, username, created_at FROM users WHERE id = ?', (user_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def add_note(user_id, title, content):
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    cur.execute('INSERT INTO notes (user_id, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)', (user_id, title, content, now, now))
    conn.commit()
    note_id = cur.lastrowid
    conn.close()
    return note_id

def update_note(note_id, title, content):
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    cur.execute('UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ?', (title, content, now, note_id))
    conn.commit()
    changes = conn.total_changes
    conn.close()
    return changes

def delete_note(note_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('DELETE FROM notes WHERE id = ?', (note_id,))
    conn.commit()
    changes = conn.total_changes
    conn.close()
    return changes

def get_notes_for_user(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, title, content, created_at, updated_at FROM notes WHERE user_id = ? ORDER BY updated_at DESC', (user_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_note_by_id(note_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, user_id, title, content, created_at, updated_at FROM notes WHERE id = ?', (note_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def export_notes_to_csv(user_id, filename):
    import csv
    notes = get_notes_for_user(user_id)
    with open(filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['id', 'title', 'content', 'created_at', 'updated_at'])
        for n in notes:
            writer.writerow([n['id'], n['title'], n['content'], n['created_at'], n['updated_at']])
    return os.path.exists(filename)

def import_notes_from_csv(user_id, filename):
    import csv
    created = 0
    if not os.path.exists(filename):
        return created
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = row.get('title') or 'Без названия'
            content = row.get('content') or ''
            add_note(user_id, title, content)
            created += 1
    return created
