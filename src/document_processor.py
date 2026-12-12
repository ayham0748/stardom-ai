
import re
from knowledge_base import load_knowledge_base


# Official sources for each section
SOURCE_MAPPING = {
    "university_overview":
        "https://stardomuniversity.edu.eu/faqs/",

    "academic_programs":
        "https://stardomuniversity.edu.eu/undergraduate-programs/",

    "program_durations":
        "https://stardomuniversity.edu.eu/undergraduate-programs/",

    "admissions": [
        "https://stardomuniversity.edu.eu/how-to-apply/",
        "https://stardomuniversity.edu.eu/admission-requirements/"
    ],

    "tuition_fees":
        "https://stardomuniversity.edu.eu/tuition-fees/",

    "scholarships":
        "https://stardomuniversity.edu.eu/scholarships-financial-aid/",

    "faq_facts":
        "https://stardomuniversity.edu.eu/faqs/",

    "contact":
        "https://stardomuniversity.edu.eu/contact/",

    "academic_calendar":
        "https://stardomuniversity.edu.eu/home/academic-calendar/"
}


def split_text(text, chunk_size=500, overlap=80):
    """
    Split text into sentence-aware chunks.

    Keeps sentences together whenever possible and uses
    a small overlap to preserve context between chunks.
    """

    if not isinstance(text, str) or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size.")

    # Split at sentence endings or line breaks.
    segments = re.split(r"(?<=[.!?؟۔])\s+|\n+", text.strip())

    # Clean empty segments.
    segments = [segment.strip() for segment in segments if segment.strip()]

    # Split unusually long segments at word boundaries.
    small_segments = []

    for segment in segments:
        if len(segment) <= chunk_size:
            small_segments.append(segment)
            continue

        words = segment.split()
        current = ""

        for word in words:
            candidate = f"{current} {word}".strip()

            if len(candidate) <= chunk_size:
                current = candidate
            else:
                if current:
                    small_segments.append(current)

                # Handle a single word longer than chunk_size.
                if len(word) > chunk_size:
                    for start in range(0, len(word), chunk_size):
                        small_segments.append(word[start:start + chunk_size])
                    current = ""
                else:
                    current = word

        if current:
            small_segments.append(current)

    # Combine segments into chunks without cutting sentences.
    chunks = []
    current_parts = []
    current_length = 0

    for segment in small_segments:
        added_length = len(segment) + (1 if current_parts else 0)

        if current_parts and current_length + added_length > chunk_size:
            chunks.append(" ".join(current_parts))

            # Keep the last parts as context for the next chunk.
            overlap_parts = []
            overlap_length = 0

            for part in reversed(current_parts):
                part_length = len(part) + (1 if overlap_parts else 0)

                if overlap_length + part_length > overlap:
                    break

                overlap_parts.insert(0, part)
                overlap_length += part_length

            current_parts = overlap_parts
            current_length = sum(len(part) for part in current_parts)
            if current_parts:
                current_length += len(current_parts) - 1

        if current_parts:
            current_parts.append(segment)
            current_length += len(segment) + 1
        else:
            current_parts = [segment]
            current_length = len(segment)

    if current_parts:
        chunks.append(" ".join(current_parts))

    return chunks


def content_to_text(content):
    """Convert nested JSON data into readable text."""

    if content is None:
        return ""

    if isinstance(content, dict):
        lines = []

        for key, value in content.items():

            # Source is stored separately as metadata.
            if key == "source_url":
                continue

            label = key.replace("_", " ").title()

            if isinstance(value, (dict, list)):
                nested_text = content_to_text(value)

                if nested_text:
                    lines.append(f"{label}:\n{nested_text}")

            else:
                lines.append(f"{label}: {value}")

        return "\n".join(lines)

    elif isinstance(content, list):
        return "\n".join(
            content_to_text(item)
            for item in content
            if item is not None
        )

    else:
        return str(content)


def process_documents(chunk_size=500, overlap=80):
    """Convert university information into chunks with metadata."""

    data = load_knowledge_base()

    if not data:
        print("No university data found.")
        return []

    documents = []

    # Process each university section.
    for section, content in data.items():

        # Skip metadata and source_pages.
        if section in ["metadata", "source_pages"]:
            continue

        # Get official source URLs.
        source = SOURCE_MAPPING.get(section)

        if source is None and isinstance(content, dict):
            source = content.get("source_url")

        if isinstance(source, str):
            sources = [source]
        elif isinstance(source, list):
            sources = source
        else:
            sources = []

        # Convert JSON content into readable text.
        text = content_to_text(content)

        if not text:
            continue

        # Create sentence-aware chunks.
        text_chunks = split_text(
            text,
            chunk_size=chunk_size,
            overlap=overlap
        )

        # Add metadata to every chunk.
        for index, chunk in enumerate(text_chunks, start=1):

            document = {
                "chunk_id": f"{section}_{index:03d}",
                "section": section,
                "content": chunk,
                "source": sources
            }

            documents.append(document)

    return documents
