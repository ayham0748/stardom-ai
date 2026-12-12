
import sqlite3
import json
from pathlib import Path


# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database file path
DB_PATH = BASE_DIR / "Data" / "university.db"


def get_connection():
    """Create a connection to the SQLite database."""

    return sqlite3.connect(DB_PATH)


def create_tables():
    """Create the documents table."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            chunk_id TEXT PRIMARY KEY,
            section TEXT NOT NULL,
            content TEXT NOT NULL,
            source TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def save_documents(documents):
    """Save document chunks into SQLite."""

    connection = get_connection()

    cursor = connection.cursor()

    for document in documents:

        cursor.execute("""
            INSERT OR REPLACE INTO documents
            (chunk_id, section, content, source)
            VALUES (?, ?, ?, ?)
        """, (
            document["chunk_id"],
            document["section"],
            document["content"],
            json.dumps(document["source"])
        ))

    connection.commit()
    connection.close()


def get_all_documents():
    """Retrieve all documents from the database."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT chunk_id, section, content, source
        FROM documents
    """)

    rows = cursor.fetchall()

    connection.close()

    documents = []

    for row in rows:

        documents.append({
            "chunk_id": row[0],
            "section": row[1],
            "content": row[2],
            "source": json.loads(row[3])
        })

    return documents
