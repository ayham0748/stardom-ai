
import json
import re
import sqlite3
import urllib.request
import urllib.error
from pathlib import Path

from semantic_search import search_documents, detect_section
from unanswered_questions import log_question
from knowledge_base import load_knowledge_base


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Data" / "university.db"

# Ollama configuration
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

MIN_SIMILARITY = 0.30


def detect_language(question):
    if re.search(r"[\u0600-\u06FF]", question):
        return "Arabic"
    return "English"


def get_knowledge_data():
    """Load the original structured university information."""
    return load_knowledge_base()




def get_section_sources(data, section):
    """Return the official source URL for a section."""

    source_keys = {
        "academic_programs": ("academic_programs", "source_url"),
        "admissions": ("admissions", None),
        "scholarships": ("scholarships", "source_url"),
        "contact": ("contact", "source_url")
    }

    if section not in source_keys:
        return []

    data_key, url_key = source_keys[section]
    section_data = data.get(data_key, {})

    if section == "admissions":
        urls = section_data.get("source_urls", [])
        return urls

    url = section_data.get(url_key)
    return [url] if url else []


def get_all_section_documents(section):
    """Retrieve all documents from a specific database section."""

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
        try:
            source = json.loads(row[3])
        except (json.JSONDecodeError, TypeError):
            source = row[3]

        documents.append({
            "chunk_id": row[0],
            "section": row[1],
            "content": row[2],
            "source": source,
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
    

def build_scholarships_answer(data, language):
    scholarship_data = data.get("scholarships", {})

    if not scholarship_data:
        return None

    initiative_types = scholarship_data.get("initiative_types", [])
    eligibility_criteria = scholarship_data.get(
        "possible_eligibility_criteria", []
    )

    availability_note = scholarship_data.get("availability_note", "")

    crisis_support = scholarship_data.get(
        "support_for_crisis_affected_countries", {}
    )

    discount = crisis_support.get("discount_up_to_percent")
    conditions = crisis_support.get("conditions", "")

    if language == "Arabic":
        lines = [
            "معلومات المنح والمساعدات المالية في جامعة ستاردوم:"
        ]

        if initiative_types:
            lines += ["", "أنواع المنح والمبادرات:"]
            for initiative in initiative_types:
                lines.append(f"- {initiative}")

        if eligibility_criteria:
            lines += ["", "معايير الأهلية المحتملة:"]
            for criterion in eligibility_criteria:
                lines.append(f"- {criterion}")

        if discount is not None:
            lines += [
                "",
                "دعم البلدان المتأثرة بالأزمات:",
                f"- تخفيض يصل إلى {discount}%.",
                f"- الشروط: {conditions}"
            ]

        if availability_note:
            lines += [
                "",
                "ملاحظة حول توفر المنح:",
                availability_note
            ]

    else:
        lines = [
            "Scholarships and financial aid at Stardom University:"
        ]

        if initiative_types:
            lines += ["", "Scholarship and initiative types:"]
            for initiative in initiative_types:
                lines.append(f"- {initiative}")

        if eligibility_criteria:
            lines += ["", "Possible eligibility criteria:"]
            for criterion in eligibility_criteria:
                lines.append(f"- {criterion}")

        if discount is not None:
            lines += [
                "",
                "Support for crisis-affected countries:",
                f"- Discount of up to {discount}%.",
                f"- Conditions: {conditions}"
            ]

        if availability_note:
            lines += [
                "",
                "Scholarship availability:",
                availability_note
            ]

    return "\n".join(lines)


def build_contact_answer(data, language):
    """Build a contact answer directly from structured university data."""

    contact = data.get("contact", {})

    if not contact:
        return None

    general_email = contact.get("general_email", "")
    departments = contact.get("departments", {})
    branches = contact.get("branches", [])

    if language == "Arabic":
        lines = [
            "معلومات التواصل مع جامعة ستاردوم:"
        ]

        if general_email:
            lines += [
                "",
                "البريد الإلكتروني العام:",
                general_email
            ]

        department_names_ar = {
            "Admission and Registration": "القبول والتسجيل",
            "Student Affairs": "شؤون الطلاب",
            "Finance Department": "الإدارة المالية",
            "Human Resources": "الموارد البشرية",
            "Information Technology": "تكنولوجيا المعلومات",
            "Public Relations": "العلاقات العامة"
        }

        if departments:
            lines += ["", "عناوين البريد الإلكتروني للأقسام:"]

            for department, email in departments.items():
                arabic_name = department_names_ar.get(
                    department, department
                )
                lines.append(f"- {arabic_name}: {email}")

        country_names_ar = {
            "Turkey": "تركيا",
            "United States": "الولايات المتحدة",
            "United Kingdom": "المملكة المتحدة",
            "Egypt": "مصر"
        }

        if branches:
            lines += ["", "الفروع ومعلومات التواصل:"]

            for branch in branches:
                country = branch.get("country", "Unknown")
                country_ar = country_names_ar.get(country, country)

                lines += ["", f"{country_ar}:"]

                address = branch.get("address")
                if address:
                    lines.append(f"- العنوان: {address}")

                phones = branch.get("phone", [])
                if phones:
                    lines.append("- أرقام الهاتف:")
                    for phone in phones:
                        lines.append(f"  - {phone}")

    else:
        lines = [
            "Stardom University contact information:"
        ]

        if general_email:
            lines += [
                "",
                "General email:",
                general_email
            ]

        if departments:
            lines += ["", "Department email addresses:"]

            for department, email in departments.items():
                lines.append(f"- {department}: {email}")

        if branches:
            lines += ["", "Branches and contact information:"]

            for branch in branches:
                country = branch.get("country", "Unknown")
                lines += ["", f"{country}:"]

                address = branch.get("address")
                if address:
                    lines.append(f"- Address: {address}")

                phones = branch.get("phone", [])
                if phones:
                    lines.append("- Phone numbers:")
                    for phone in phones:
                        lines.append(f"  - {phone}")

    return "\n".join(lines)

def build_programs_answer(data, language):
    """
    Build the program list directly from the structured JSON.
    This preserves the official faculty and program names.
    """

    academic_data = data.get("academic_programs", {})
    programs = academic_data.get("bachelor_programs", [])

    if not programs:
        return None

    grouped = {}

    for program in programs:
        faculty = program.get("faculty", "Faculty not specified")
        name = program.get("name")

        if not name:
            continue

        grouped.setdefault(faculty, []).append(program)

    if language == "Arabic":
        lines = [
            "هذه أسماء برامج البكالوريوس كما وردت في بيانات الجامعة:"
        ]
    else:
        lines = [
            "These are the Bachelor programs listed in the university data:"
        ]

    for faculty, faculty_programs in grouped.items():
        lines.append("")
        lines.append(faculty + ":")

        for program in faculty_programs:
            lines.append(f"- {program['name']}")

            verification_note = program.get("verification_note")

            if verification_note:
                if language == "Arabic":
                    lines.append(
                        "  ملاحظة تحقق: تشير ملاحظة المصدر إلى أن "
                        "تنسيق الصفحة يجمع هذا الاسم مع Accounting؛ "
                        "لذلك ينبغي تأكيد الفصل بين الاسمين مع الجامعة."
                    )
                else:
                    lines.append(
                        "  Verification note: The source page formatting "
                        "combines this title with Accounting. Confirm "
                        "the separation with the university."
                    )

    return "\n".join(lines)


def build_admissions_answer(data, language, question):
    """
    Build admission answers directly from structured JSON.
    Requirements are kept separate for each academic level.
    """

    admissions = data.get("admissions", {})

    documents_by_level = admissions.get("documents_by_level", {})
    general_process = admissions.get("general_process", [])
    document_examples = admissions.get(
        "application_document_examples", []
    )

    question_lower = question.casefold()

    document_keywords = [
        "document", "documents", "requirement", "requirements",
        "required", "certificate", "transcript", "passport",
        "وثائق", "الوثائق", "المستندات", "المتطلبات",
        "شروط", "شهادة", "القبول"
    ]

    process_keywords = [
        "apply", "application", "process", "steps",
        "register", "registration", "enroll", "enrollment",
        "التقديم", "التسجيل", "خطوات", "طريقة", "كيف",
        "إجراءات"
    ]

    asks_documents = any(
        keyword in question_lower for keyword in document_keywords
    )

    asks_process = any(
        keyword in question_lower for keyword in process_keywords
    )

    # If the question is broad, provide both documents and process.
    show_documents = asks_documents or not asks_process
    show_process = asks_process or not asks_documents

    lines = []

    if language == "Arabic":
        lines.append("معلومات القبول في جامعة ستاردوم:")
    else:
        lines.append("Stardom University admission information:")


    level_labels = {
        "undergraduate": "البكالوريوس" if language == "Arabic" else "Undergraduate",
        "masters": "الماجستير" if language == "Arabic" else "Master's",
        "doctoral": "الدكتوراه" if language == "Arabic" else "Doctoral",
    }

    if show_documents:
        if language == "Arabic":
            lines.append("")
            lines.append("الوثائق المطلوبة حسب المستوى الدراسي:")
        else:
            lines.append("")
            lines.append("Required documents by academic level:")

        requested_level = None

        level_keywords = {
            "undergraduate": [
                "undergraduate", "bachelor", "bachelor's",
                "البكالوريوس", "الإجازة"
            ],
            "masters": [
                "master", "master's", "masters",
                "الماجستير", "الماستر"
            ],
            "doctoral": [
                "doctoral", "doctorate", "phd",
                "دكتوراه", "الدكتوراه"
            ]
        }

        for level, keywords in level_keywords.items():
            if any(keyword in question_lower for keyword in keywords):
                requested_level = level
                break

        for level, documents in documents_by_level.items():

            if requested_level and level != requested_level:
                continue

            label = level_labels.get(level, level)

            lines.append("")
            lines.append(label + ":")

            for document in documents:
                lines.append(f"- {document}")

        if document_examples and requested_level is None:
            if language == "Arabic":
                lines.append("")
                lines.append(
                    "أمثلة إضافية على وثائق التقديم المذكورة في المصدر:"
                )
                lines.append(
                    "هذه أمثلة عامة، ولا تعني أن جميعها مطلوبة "
                    "لكل مستوى دراسي."
                )
            else:
                lines.append("")
                lines.append("Additional application document examples:")
                lines.append(
                    "These are general examples and are not stated "
                    "as mandatory for every academic level."
                )

            for document in document_examples:
                lines.append(f"- {document}")

    if show_process and general_process:
        if language == "Arabic":
            lines.append("")
            lines.append("مراحل التقديم والتسجيل:")
        else:
            lines.append("")
            lines.append("Application and enrollment process:")

        for index, step in enumerate(general_process, start=1):
            lines.append(f"{index}. {step}")

    return "\n".join(lines) if len(lines) > 1 else None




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

    # Load structured university data for deterministic answers.
    knowledge_data = None

    if target_section in (
        "academic_programs",
        "admissions",
        "scholarships",
        "contact"
    ):
        knowledge_data = get_knowledge_data()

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

    # Programs: read directly from the original JSON.
    if target_section == "academic_programs":
        results = get_all_section_documents("academic_programs")

        answer = build_programs_answer(
            knowledge_data,
            language
        )

        if answer:
            sources = get_section_sources(
                knowledge_data,
                "academic_programs"
            )

            return {
                "answer": answer,
                "sources": sources,
                "retrieved_documents": results
            }

    # Admissions: use exact structured requirements and process.
    if target_section == "admissions":
        results = get_all_section_documents("admissions")

        answer = build_admissions_answer(
            knowledge_data,
            language,
            question
        )

        if answer:
            sources = get_section_sources(
                knowledge_data,
                "admissions"
            )

            return {
                "answer": answer,
                "sources": sources,
                "retrieved_documents": results
            }

    # Scholarships: use exact structured information.
    if target_section == "scholarships":
        results = get_all_section_documents("scholarships")

        answer = build_scholarships_answer(
            knowledge_data,
            language
        )

        if answer:
            sources = get_section_sources(
                knowledge_data,
                "scholarships"
            )

            return {
                "answer": answer,
                "sources": sources,
                "retrieved_documents": results
            }

    # Contact: use exact structured information from JSON.
    if target_section == "contact":
        results = get_all_section_documents("contact")

        answer = build_contact_answer(
            knowledge_data,
            language
        )

        if answer:
            sources = get_section_sources(
                knowledge_data,
                "contact"
            )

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

    # Keep only results with sufficient semantic similarity.
    relevant_results = [
        result for result in results
        if result["similarity"] >= MIN_SIMILARITY
    ]

    # No relevant information found.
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

    # Build context and retrieve source URLs.
    context, sources = build_context(relevant_results)

    # Generate the answer.
    try:
        answer = generate_answer(question, context)

    except (
        urllib.error.URLError,
        urllib.error.HTTPError,
        TimeoutError,
        KeyError,
        json.JSONDecodeError
    ) as error:

        fallback_chunks = []
    if "results" in locals() and results:
        for item in results[:3]:
            if isinstance(item, dict):
                txt = item.get("text") or item.get("content") or item.get("chunk") or ""
            else:
                txt = str(item)
            if txt.strip():
                fallback_chunks.append(txt.strip())

    if fallback_chunks:
        joined = "\n\n---\n\n".join(fallback_chunks)
        if language == "Arabic":
            answer = f"(وضع الاسترجاع المباشر - خدمة Ollama غير متوفرة حالياً)\n\n{joined}"
        else:
            answer = f"(Direct Retrieval Fallback - Ollama is unavailable)\n\n{joined}"
        sources = []
    else:
        answer = (
            "عذراً، لم يتم العثور على معلومات مطابقة لسؤالك في قاعدة بيانات الجامعة حالياً."
            if language == "Arabic"
            else "Sorry, no matching information was found in the university knowledge base."
        )
        sources = []
        relevant_results = []

    # Remove sources if the answer says the information is unavailable.
    unavailable_markers = [
        "not available",
        "not provided",
        "do not have enough information",
        "don't have enough information",
        "غير متاح",
        "غير متوفرة",
        "غير متوفر",
        "لا تتوفر",
        "لا تتوفر لدي معلومات كافية",
        "لا توجد معلومات كافية"
    ]

    answer_lower = answer.casefold()

    if any(
        marker.casefold() in answer_lower
        for marker in unavailable_markers
    ):
        sources = []
        relevant_results = []

    return {
        "answer": answer,
        "sources": sources,
        "retrieved_documents": relevant_results
    }
