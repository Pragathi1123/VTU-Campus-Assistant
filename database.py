
import sqlite3
import hashlib
import secrets
import hmac
import uuid
import os

DB_NAME = "app_data.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200000
    ).hex()


def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            user_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            activity_type TEXT NOT NULL,
            title TEXT,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()

    # Create the admin account from .env if it does not exist
    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "")
    admin_name = os.getenv("ADMIN_NAME", "Administrator")

    if admin_email and admin_password:
        cursor.execute(
            "SELECT user_id FROM students WHERE email = ?",
            (admin_email,)
        )

        if cursor.fetchone() is None:
            salt = secrets.token_hex(16)
            password_hash = hash_password(admin_password, salt)

            cursor.execute("""
                INSERT INTO students
                (user_id, name, email, password_hash, salt, role)
                VALUES (?, ?, ?, ?, ?, 'admin')
            """, (
                str(uuid.uuid4()),
                admin_name,
                admin_email,
                password_hash,
                salt
            ))

            conn.commit()

    conn.close()


def register_student(name, email, password):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        user_id = str(uuid.uuid4())
        salt = secrets.token_hex(16)
        password_hash = hash_password(password, salt)

        cursor.execute("""
            INSERT INTO students
            (user_id, name, email, password_hash, salt, role)
            VALUES (?, ?, ?, ?, ?, 'student')
        """, (
            user_id,
            name.strip(),
            email.strip().lower(),
            password_hash,
            salt
        ))

        conn.commit()
        return True, "Student account created successfully!"

    except sqlite3.IntegrityError:
        return False, "This email is already registered."

    except Exception as e:
        return False, str(e)

    finally:
        conn.close()


def login_student(email, password):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT user_id, name, email, password_hash, salt, role
        FROM students
        WHERE email = ?
    """, (email.strip().lower(),))

    student = cursor.fetchone()
    conn.close()

    if student is None:
        return None

    user_id, name, email, stored_hash, salt, role = student
    entered_hash = hash_password(password, salt)

    if hmac.compare_digest(stored_hash, entered_hash):
        return {
            "user_id": user_id,
            "name": name,
            "email": email,
            "role": role
        }

    return None


def save_activity(user_id, activity_type, title, content):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO activity_history
        (user_id, activity_type, title, content)
        VALUES (?, ?, ?, ?)
    """, (user_id, activity_type, title, content))

    conn.commit()
    conn.close()


def get_student_history(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT activity_type, title, content, created_at
        FROM activity_history
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (user_id,))

    history = cursor.fetchall()
    conn.close()

    return history
