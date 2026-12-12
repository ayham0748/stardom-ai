
import sqlite3
import json
import re
from pathlib import Path

from sentence_transformers import SentenceTransformer, util


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Data" / "university.db"
MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

# Load the model only once.
_model = None


def load_embedding_model():
    global _model

    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)

    return _model


def normalize_text(text):
    """Normalize Arabic and English text for keyword matching."""

    text = str(text).lower()

    # Remove Arabic diacritics and tatweel.
    text = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)

    # Normalize Arabic letter variations.
    text = re.sub(r"[إأآٱ]", "ا", text)
    text = text.replace("ى", "ي")

    # Keep Arabic and English letters and numbers.
    text = re.sub(r"[^\w\s]", " ", text)

    # Normalize extra whitespace.
    text = re.sub(r"\s+", " ", text).strip()

    return text



def detect_section(question):
    """Detect the likely university information section."""

    text = normalize_text(question)

    # Check scholarships first to avoid confusion with admissions.
    section_keywords = {
        "scholarships": [
            # English
            "scholarship",
            "scholarships",
            "financial aid",
            "funding",
            "scholarship eligibility",
            "scholarship criteria",

            # Arabic
            "المنح",
            "منحة",
            "منح",
            "المنحة",
            "منحة دراسية",
            "المنح الدراسية",
            "المساعدات المالية",
            "الدعم المالي",
            "شروط المنح",
            "شروط الاستفادة من المنح",
            "معايير الأهلية للمنح",
            "الاستفادة من المنحة",
            "تخفيضات المنح"
        ],

        "admissions": [
            # English
            "admission",
            "admissions",
            "admission requirement",
            "admission requirements",
            "apply",
            "application",
            "enrollment",
            "acceptance",
            "registration",
            "required documents",

            # Arabic
            "القبول",
            "شروط القبول",
            "متطلبات القبول",
            "التسجيل",
            "التقديم",
            "وثائق التسجيل",
            "وثائق القبول",
            "المستندات المطلوبة",
            "أوراق التسجيل",
            "أوراق القبول"
            "الوثائق",
            "الوثائق المطلوبة",
            "المطلوبة للتسجيل",
            "مستندات التسجيل",
            "التسجيل في الجامعة",
        ],

        "tuition_fees": [
            # English
            "tuition",
            "fee",
            "fees",
            "cost",
            "price",
            "payment",

            # Arabic
            "رسوم",
            "الرسوم",
            "تكاليف",
            "التكاليف",
            "تكلفة",
            "التكلفة",
            "ثمن",
            "السعر",
            "الدفع"
        ],

        "academic_programs": [
            # English
            "program",
            "programs",
            "degree",
            "major",
            "specialization",
            "bachelor",
            "undergraduate",

            # Arabic
            "تخصص",
            "التخصص",
            "التخصصات",
            "تخصصات",
            "برنامج",
            "البرنامج",
            "البرامج",
            "بكالوريوس",
            "التخصص الدراسي"
        ],

        "academic_calendar": [
            # English
            "calendar",
            "semester",
            "academic year",
            "schedule",
            "dates",

            # Arabic
            "التقويم",
            "التقويم الدراسي",
            "الفصل الدراسي",
            "الفصول",
            "المواعيد",
            "السنة الدراسية",
            "موعد الدراسة"
        ],

        "contact": [
            # English
            "contact",
            "email",
            "phone",
            "address",

            # Arabic
            "اتصال",
            "التواصل",
            "البريد",
            "الهاتف",
            "العنوان",
            "رقم الهاتف",
            "البريد الالكتروني",
            "البريد الإلكتروني"
        ]
    }

    for section, keywords in section_keywords.items():
        if any(keyword in text for keyword in keywords):
            return section

    return None


def keyword_similarity(question, content):
    """Calculate simple keyword overlap."""

    question_words = set(normalize_text(question).split())
    content_words = set(normalize_text(content).split())

    if not question_words or not content_words:
        return 0.0

    # Ignore very short words.
    question_words = {
        word for word in question_words if len(word) > 1
    }

    if not question_words:
        return 0.0

    matches = question_words.intersection(content_words)

    return len(matches) / len(question_words)


def search_documents(question, top_k=3):
    """Search documents using semantic and keyword matching."""

    if not question or not question.strip():
        return []

    model = load_embedding_model()

    question_embedding = model.encode(
        question,
        convert_to_tensor=True,
        normalize_embeddings=True
    )

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                documents.chunk_id,
                documents.section,
                documents.content,
                documents.source,
                document_embeddings.embedding
            FROM documents
            JOIN document_embeddings
            ON documents.chunk_id = document_embeddings.chunk_id
        """)

        rows = cursor.fetchall()

    finally:
        connection.close()

    if not rows:
        return []

    target_section = detect_section(question)

    results = []

    for row in rows:

        stored_embedding = json.loads(row[4])

        stored_tensor = question_embedding.new_tensor(
            stored_embedding
        )

        semantic_score = util.cos_sim(
            question_embedding,
            stored_tensor
        ).item()

        lexical_score = keyword_similarity(
            question,
            row[2]
        )

        section_boost = 0.0

        if target_section and row[1] == target_section:
            section_boost = 0.10

        final_score = (
            0.80 * semantic_score
            + 0.15 * lexical_score
            + section_boost
        )

        results.append({
            "chunk_id": row[0],
            "section": row[1],
            "content": row[2],
            "source": json.loads(row[3]),
            "similarity": semantic_score,
            "keyword_score": lexical_score,
            "score": final_score
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]
