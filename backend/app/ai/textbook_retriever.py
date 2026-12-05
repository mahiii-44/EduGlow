
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.database.connection import db


def tokenize(text: str) -> list:
    """
    Extract Tamil and English words without damaging Tamil characters.
    """
    text = text.lower()

    words = re.findall(
        r"[a-zA-Z0-9]+|[\u0B80-\u0BFF]+",
        text
    )

    return [word for word in words if len(word) > 1]


def retrieve_textbook_chunks(
    question: str,
    class_id=10,
    subject_name="Mathematics",
    medium="Tamil",
    chapter_number=1,
    top_k=10
):
    collection = db["textbook_chunks"]

    query = {
        "class_id": class_id,
        "subject_name": subject_name,
        "medium": medium,
        "chapter_number": chapter_number,
        "status": "active"
    }

    chunks = list(
        collection.find(query).sort(
            [("page_number", 1), ("chunk_index", 1)]
        )
    )

    if not chunks or not question.strip():
        return []

    documents = [chunk["text"] for chunk in chunks]

    try:
        vectorizer = TfidfVectorizer(
            tokenizer=tokenize,
            token_pattern=None,
            lowercase=False,
            sublinear_tf=True
        )

        document_vectors = vectorizer.fit_transform(documents)

        question_vector = vectorizer.transform([question])

        scores = cosine_similarity(
            question_vector,
            document_vectors
        ).flatten()

    except ValueError:
        return []

    scored_chunks = []

    # Identify definition-related questions
    definition_question = any(
        word in question.lower()
        for word in [
            "என்றால் என்ன",
            "வரையறை",
            "விளக்குக",
            "define",
            "definition",
            "what is"
        ]
    )

    for index, score in enumerate(scores):

        chunk = chunks[index]
        chunk_text = chunk["text"]

        adjusted_score = float(score)

        if definition_question:

            # Boost chunks containing definition language
            if "ஒரே ஒரு" in chunk_text and "சார்பு" in chunk_text:
                adjusted_score += 0.20

            if "ஒவ்வொரு" in chunk_text and "சார்பு" in chunk_text:
                adjusted_score += 0.10

            # Prefer the original definition section
            if "1.5 சார்புகள்" in chunk_text:
                adjusted_score += 0.15

        if adjusted_score > 0:

            scored_chunks.append({
                "page_number": chunk["page_number"],
                "printed_page_number": chunk.get(
                    "printed_page_number"
                ),
                "chunk_index": chunk["chunk_index"],
                "text": chunk_text,
                "score": round(adjusted_score, 4)
            })

    # Sort by adjusted similarity score
    scored_chunks.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return scored_chunks[:top_k]
