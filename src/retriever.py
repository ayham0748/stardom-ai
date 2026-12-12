
import re
from knowledge_base import load_knowledge_base


def normalize_text(text):
    """Convert text to lowercase and remove unnecessary symbols."""
    text = str(text).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return text


def search_knowledge_base(question, top_k=3):
    """Search university information using keyword matching."""

    data = load_knowledge_base()

    if not data:
        return []

    question = normalize_text(question)
    keywords = set(question.split())

    results = []

    searchable_sections = [
        "university_overview",
        "academic_programs",
        "program_durations",
        "admissions",
        "tuition_fees",
        "scholarships",
        "faq_facts",
        "contact",
        "academic_calendar"
    ]

    for section in searchable_sections:
        content = data.get(section)

        if not content:
            continue

        text = normalize_text(str(content))
        score = sum(1 for word in keywords if word in text)

        if score > 0:
            results.append({
                "section": section,
                "content": content,
                "score": score
            })

    results.sort(key=lambda item: item["score"], reverse=True)

    return results[:top_k]
