
import json
import re
import sqlite3
import urllib.request
import urllib.error
from pathlib import Path

from semantic_search import search_documents, detect_section
from unanswered_questions import log_question


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "university.db"

# Ollama configuration
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

MIN_SIMILARITY = 0.30


def detect_language(question):
    if re.search(r"[\u0600-\u06FF]", question):
        return "Arabic"
    return "English"


def get_all_section_documents(section):
    """Retrieve all documents from a specific section."""

    connection = sqlite3.connect(DB_PATH)

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT chunk_id, section, content, source
            FROM documents
            WHERE section = ?
            ORDER BY chunk_id
        """, (section,))

        rows = cursor.fetchall()

    finally:
        connection.close()

    documents = []

    for row in rows:
        documents.append({
            "chunk_id": row[0],
            "section": row[1],
            "content": row[2],
            "source": json.loads(row[3]),
            "similarity": 0.0,
            "score": 0.0
        })

    return documents


def extract_urls(source):
    """Extract URLs from stored source information."""

    urls = []

    if isinstance(source, str):
        if source.startswith(("http://", "https://")):
            urls.append(source)
        else:
            try:
                parsed = json.loads(source)
                urls.extend(extract_urls(parsed))
            except (json.JSONDecodeError, TypeError):
                pass

    elif isinstance(source, dict):
        for value in source.values():
            urls.extend(extract_urls(value))

    elif isinstance(source, list):
        for item in source:
            urls.extend(extract_urls(item))

    return list(dict.fromkeys(urls))


def build_context(results):
    context_parts = []
    all_sources = []

    for index, result in enumerate(results, start=1):
        context_parts.append(
            f"[Information {index}]\n{result['content']}"
        )

        all_sources.extend(
            extract_urls(result.get("source", []))
        )

    sources = list(dict.fromkeys(all_sources))

    return "\n\n".join(context_parts), sources


def generate_answer(question, context):
    """Generate grounded answers using Ollama."""

    language = detect_language(question)

    if language == "Arabic":
        language_instruction = (
            "Answer in clear Modern Standard Arabic."
        )
    else:
        language_instruction = (
            "Answer in clear English."
        )

    prompt = f"""
You are Stardom University Assistant.

Answer the question using ONLY the university information
provided in the context.

Rules:
1. {language_instruction}
2. Never invent facts, dates, prices, or requirements.
3. Do not add information from general knowledge.
4. Preserve official names and numbers exactly.
5. Do not change the meaning of the source information.
6. If information is missing, say it is not available.
7. Do not invent source URLs.
8. Do not claim that an optional requirement is mandatory.

University information:
{context}

User question:
{question}

Answer:
"""

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False,
        "options": {
            "temperature": 0.1
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        data = json.loads(
            response.read().decode("utf-8")
        )

    return data["message"]["content"].strip()


def build_tuition_answer(documents, language):
    """
    Build tuition answers directly from stored facts.
    The LLM does not calculate or rewrite fee amounts.
    """

    text = " ".join(
        document["content"] for document in documents
    )

    currency = "USD"

    semester_match = re.search(
        r"Tuition Per Semester:\s*(\d+(?:\.\d+)?)",
        text,
        re.IGNORECASE
    )

    application_match = re.search(
        r"Application Fee\s+One Time\s+Non Refundable:\s*(\d+(?:\.\d+)?)",
        text,
        re.IGNORECASE
    )

    levels = re.findall(
        r"Level:\s*(.*?)\s+Semesters:\s*(\d+)\s+Estimated Total:\s*(\d+(?:\.\d+)?)",
        text,
        re.IGNORECASE
    )

    lines = []

    if language == "Arabic":
        lines.append("الرسوم الدراسية في جامعة ستاردوم:")

        if semester_match:
            lines.append(
                f"- الرسوم لكل فصل دراسي: "
                f"{semester_match.group(1)} {currency}."
            )

        if application_match:
            lines.append(
                f"- رسوم تقديم الطلب: "
                f"{application_match.group(1)} {currency} "
                "(مرة واحدة وغير قابلة للاسترداد)."
            )

        for level, semesters, total in levels:
            lines.append(
                f"- {level}: {semesters} فصول دراسية، "
                f"المجموع التقديري: {total} {currency}."
            )

        lines.append(
            "ملاحظة: قد تُراجع الرسوم أو تُحدّث في السنوات "
            "الدراسية القادمة، وقد تُضاف رسوم إدارية أو خدمات "
            "لبعض البرامج أو الخدمات الاختيارية."
        )

    else:
        lines.append("Stardom University tuition fees:")

        if semester_match:
            lines.append(
                f"- Tuition per semester: "
                f"{semester_match.group(1)} {currency}."
            )

        if application_match:
            lines.append(
                f"- One-time non-refundable application fee: "
                f"{application_match.group(1)} {currency}."
            )

        for level, semesters, total in levels:
            lines.append(
                f"- {level}: {semesters} semesters, "
                f"estimated total: {total} {currency}."
            )

        lines.append(
            "Note: Fees may be reviewed or updated for future "
            "academic years. Additional administrative or service "
            "fees may apply to some programs or optional services."
        )

    if not semester_match and not levels and not application_match:
        return None

    return "\n".join(lines)


def extract_programs(documents):
    """
    Extract official program names and faculties from the
    stored academic_programs chunks.
    """

    text = " ".join(
        document["content"] for document in documents
    )

    # Remove source notes before extracting names.
    text = re.sub(
        r"Source Note:.*",
        "",
        text,
        flags=re.IGNORECASE
    )

    markers = list(
        re.finditer(r"(Faculty|Name):\s*", text)
    )

    programs = []
    current_faculty = "Faculty not specified"

    for index, marker in enumerate(markers):
        start = marker.end()

        if index + 1 < len(markers):
            end = markers[index + 1].start()
        else:
            end = len(text)

        value = text[start:end].strip()

        if marker.group(1) == "Faculty":
            current_faculty = value

        elif marker.group(1) == "Name":
            if value:
                programs.append({
                    "faculty": current_faculty,
                    "name": value
                })

    # Remove duplicate names caused by chunk overlap.
    unique_programs = []
    seen = set()

    for program in programs:
        key = program["name"].casefold()

        if key not in seen:
            seen.add(key)
            unique_programs.append(program)

    return unique_programs


def build_programs_answer(documents, language):
    """Return official program names without LLM rewriting."""

    programs = extract_programs(documents)

    if not programs:
        return None

    grouped = {}

    for program in programs:
        faculty = program["faculty"]
        grouped.setdefault(faculty, []).append(
            program["name"]
        )

    if language == "Arabic":
        lines = [
            "هذه أسماء التخصصات كما وردت في بيانات الجامعة الرسمية:"
        ]
    else:
        lines = [
            "The following are the program names found "
            "in the university data:"
        ]

    for faculty, names in grouped.items():
        lines.append("")
        lines.append(faculty + ":")

        for name in names:
            lines.append(f"- {name}")

    return "\n".join(lines)


def answer_question(question, top_k=3):
    """Main Hybrid RAG pipeline."""

    if not question or not question.strip():
        return {
            "answer": "Please enter a question.",
            "sources": [],
            "retrieved_documents": []
        }

    question = question.strip()
    language = detect_language(question)

    # Identify the relevant university section.
    target_section = detect_section(question)

    # Tuition: use direct extraction instead of LLM generation.
    if target_section == "tuition_fees":
        results = get_all_section_documents("tuition_fees")

        answer = build_tuition_answer(results, language)

        if answer:
            _, sources = build_context(results)

            return {
                "answer": answer,
                "sources": sources,
                "retrieved_documents": results
            }

    # Programs: return official names directly.
    if target_section == "academic_programs":
        results = get_all_section_documents(
            "academic_programs"
        )

        answer = build_programs_answer(results, language)

        if answer:
            _, sources = build_context(results)

            return {
                "answer": answer,
                "sources": sources,
                "retrieved_documents": results
            }

    # Other questions: use semantic retrieval.
    results = search_documents(
        question,
        top_k=top_k
    )

    relevant_results = [
        result for result in results
        if result["similarity"] >= MIN_SIMILARITY
    ]

    if not relevant_results:
        log_question(question)

        if language == "Arabic":
            answer = (
                "عذراً، لا تتوفر لدي معلومات كافية "
                "للإجابة عن هذا السؤال."
            )
        else:
            answer = (
                "Sorry, I do not have enough information "
                "to answer this question."
            )

        return {
            "answer": answer,
            "sources": [],
            "retrieved_documents": []
        }

    context, sources = build_context(relevant_results)

    try:
        answer = generate_answer(question, context)

    except (
        urllib.error.URLError,
        urllib.error.HTTPError,
        TimeoutError,
        KeyError,
        json.JSONDecodeError
    ) as error:

        if language == "Arabic":
            message = (
                "تعذر توليد الإجابة. تأكدي من تشغيل Ollama. "
                f"التفاصيل: {error}"
            )
        else:
            message = (
                "Could not generate an answer. "
                "Please check that Ollama is running. "
                f"Details: {error}"
            )

        answer = message

    return {
        "answer": answer,
        "sources": sources,
        "retrieved_documents": relevant_results
    }
