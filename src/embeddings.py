
import sqlite3
import json
from pathlib import Path

from sentence_transformers import SentenceTransformer


# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database path
DB_PATH = BASE_DIR / "Data" / "university.db"

# Multilingual embedding model
MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


def load_embedding_model():
    """Load the multilingual embedding model."""

    model = SentenceTransformer(MODEL_NAME)

    return model


def generate_embeddings():
    """Generate embeddings for all university documents."""

    # Load documents from SQLite
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT chunk_id, content
        FROM documents
    """)

    documents = cursor.fetchall()

    connection.close()

    if not documents:
        print("No documents found in database.")
        return []

    # Load model
    model = load_embedding_model()

    # Extract text
    texts = [document[1] for document in documents]

    # Generate vectors
    vectors = model.encode(
        texts,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    # Combine IDs and vectors
    results = []

    for document, vector in zip(documents, vectors):

        results.append({
            "chunk_id": document[0],
            "embedding": vector.tolist()
        })

    return results


def save_embeddings(embeddings):
    """Save embeddings into SQLite."""

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS document_embeddings (
            chunk_id TEXT PRIMARY KEY,
            embedding TEXT NOT NULL
        )
    """)

    for item in embeddings:

        cursor.execute("""
            INSERT OR REPLACE INTO document_embeddings
            (chunk_id, embedding)
            VALUES (?, ?)
        """, (
            item["chunk_id"],
            json.dumps(item["embedding"])
        ))

    connection.commit()
    connection.close()
