
import sqlite3
import re
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Data" / "university.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def detect_language(question):
    """Detect Arabic or English questions."""

    if re.search(r"[\u0600-\u06FF]", question):
        return "Arabic"

    return "English"


def create_unanswered_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS unanswered_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            language TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending'
        )
    """)

    connection.commit()
    connection.close()


def log_question(question, language=None):
    """Save an unanswered question."""

    if not question or not question.strip():
        return False

    if language is None:
        language = detect_language(question)

    create_unanswered_table()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO unanswered_questions
        (question, language, created_at, status)
        VALUES (?, ?, ?, ?)
    """, (
        question.strip(),
        language,
        datetime.now(timezone.utc).isoformat(),
        "pending"
    ))

    connection.commit()
    connection.close()

    return True


def get_unanswered_questions():
    """Return all pending questions."""

    create_unanswered_table()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, question, language, created_at, status
        FROM unanswered_questions
        WHERE status = 'pending'
        ORDER BY created_at DESC
    """)

    results = cursor.fetchall()
    connection.close()

    return results


def mark_question_answered(question_id):
    """Mark a question as answered."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE unanswered_questions
        SET status = 'answered'
        WHERE id = ?
    """, (question_id,))

    updated = cursor.rowcount

    connection.commit()
    connection.close()

    return updated > 0
