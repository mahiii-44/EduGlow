
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.database.connection import db


def tokenize(text: str) -> list:
    if not text:
        return []

    words = re.findall(
        r"[a-zA-Z0-9]+|[\u0B80-\u0BFF]+",
        text.lower()
    )

    return [word for word in words if len(word) > 1]


def is_definition_question(question: str) -> bool:
    keywords = [
        "என்றால் என்ன", "வரையறை", "வரையறு",
        "விளக்குக", "define", "definition",
        "what is", "meaning of"
    ]

    question_lower = question.lower()

    return any(k in question_lower for k in keywords)


def retrieve_textbook_chunks(
    question: str,
    class_id: int = 10,
    subject_name: str = "Mathematics",
    medium: str = "Tamil",
    chapter_number: int | None = None,
    top_k: int = 10
):
    if not isinstance(question, str) or not question.strip():
        return []

    if not isinstance(class_id, int) or not 1 <= class_id <= 12:
        return []

    if not isinstance(subject_name, str) or not subject_name.strip():
        return []

    if medium not in ["Tamil", "English"]:
        return []

    if chapter_number is not None:
        if not isinstance(chapter_number, int) or chapter_number < 1:
            return []

    if not isinstance(top_k, int) or top_k < 1:
        return []

    top_k = min(top_k, 20)

    query = {
        "class_id": class_id,
        "subject_name": subject_name,
        "medium": medium,
        "status": "active"
    }

    if chapter_number is not None:
        query["chapter_number"] = chapter_number

    chunks = list(
        db["textbook_chunks"].find(query).sort([
            ("chapter_number", 1),
            ("page_number", 1),
            ("chunk_index", 1)
        ])
    )

    chunks = [
        c for c in chunks
        if isinstance(c.get("text"), str) and c["text"].strip()
    ]

    if not chunks:
        return []

    documents = [c["text"] for c in chunks]

    try:
        vectorizer = TfidfVectorizer(
            tokenizer=tokenize,
            token_pattern=None,
            lowercase=False,
            sublinear_tf=True,
            ngram_range=(1, 2)
        )

        document_vectors = vectorizer.fit_transform(documents)
        question_vector = vectorizer.transform([question])

        scores = cosine_similarity(
            question_vector,
            document_vectors
        ).flatten()

    except ValueError:
        return []

    definition_question = is_definition_question(question)

    definition_indicators = [
        "வரையறை", "என்கிறோம்", "எனப்படும்",
        "என வரையறுக்க", "என்று அழைக்க",
        "defined as", "is called", "is defined as"
    ]

    results = []

    for index, score in enumerate(scores):
        chunk = chunks[index]
        adjusted_score = float(score)

        if definition_question:
            if any(
                word in chunk["text"].lower()
                for word in definition_indicators
            ):
                adjusted_score += 0.08

        if adjusted_score > 0:
            results.append({
                "chapter_number": chunk.get("chapter_number"),
                "chapter_title": chunk.get("chapter_title"),
                "page_number": chunk.get("page_number"),
                "printed_page_number": chunk.get("printed_page_number"),
                "chunk_index": chunk.get("chunk_index"),
                "text": chunk["text"],
                "score": round(adjusted_score, 4)
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]
