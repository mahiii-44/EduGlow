
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.database.connection import db


# --------------------------------------------------
# TOKENIZATION
# --------------------------------------------------

def tokenize(text: str) -> list:
    """
    Extract Tamil and English words without damaging
    Tamil Unicode characters.
    """

    if not text:
        return []

    text = text.lower()

    words = re.findall(
        r"[a-zA-Z0-9]+|[\u0B80-\u0BFF]+",
        text
    )

    return [
        word
        for word in words
        if len(word) > 1
    ]


# --------------------------------------------------
# QUESTION TYPE DETECTION
# --------------------------------------------------

def is_definition_question(question: str) -> bool:

    definition_keywords = [
        "என்றால் என்ன",
        "வரையறை",
        "வரையறு",
        "விளக்குக",
        "define",
        "definition",
        "what is",
        "meaning of"
    ]

    question_lower = question.lower()

    return any(
        keyword in question_lower
        for keyword in definition_keywords
    )


# --------------------------------------------------
# RETRIEVE TEXTBOOK CHUNKS
# --------------------------------------------------

def retrieve_textbook_chunks(
    question: str,
    class_id: int = 10,
    subject_name: str = "Mathematics",
    medium: str = "Tamil",
    chapter_number: int | None = None,
    top_k: int = 10
):
    """
    Retrieve relevant textbook chunks using TF-IDF.

    chapter_number:
        1 to 8 = Search only the selected chapter.
        None   = Search across all available chapters.
    """

    if not isinstance(question, str) or not question.strip():
        return []

    if chapter_number is not None:

        if chapter_number < 1 or chapter_number > 8:
            return []

    if top_k < 1:
        return []

    collection = db["textbook_chunks"]

    # Base database filter
    query = {
        "class_id": class_id,
        "subject_name": subject_name,
        "medium": medium,
        "status": "active"
    }

    # Apply chapter filter only when selected
    if chapter_number is not None:
        query["chapter_number"] = chapter_number

    # Fetch matching chunks
    chunks = list(
        collection.find(query).sort(
            [
                ("chapter_number", 1),
                ("page_number", 1),
                ("chunk_index", 1)
            ]
        )
    )

    if not chunks:
        return []

    # Ignore empty text chunks
    chunks = [
        chunk
        for chunk in chunks
        if isinstance(chunk.get("text"), str)
        and chunk["text"].strip()
    ]

    if not chunks:
        return []

    documents = [
        chunk["text"]
        for chunk in chunks
    ]

    # --------------------------------------------------
    # TF-IDF SIMILARITY
    # --------------------------------------------------

    try:

        vectorizer = TfidfVectorizer(
            tokenizer=tokenize,
            token_pattern=None,
            lowercase=False,
            sublinear_tf=True
        )

        document_vectors = vectorizer.fit_transform(
            documents
        )

        question_vector = vectorizer.transform([
            question
        ])

        scores = cosine_similarity(
            question_vector,
            document_vectors
        ).flatten()

    except ValueError:

        return []

    # --------------------------------------------------
    # RELEVANCE SCORING
    # --------------------------------------------------

    definition_question = is_definition_question(
        question
    )

    scored_chunks = []

    for index, score in enumerate(scores):

        chunk = chunks[index]

        chunk_text = chunk["text"]

        adjusted_score = float(score)

        # General definition-related relevance boost
        if definition_question:

            definition_indicators = [
                "வரையறை",
                "என்கிறோம்",
                "எனப்படும்",
                "என வரையறுக்க",
                "என்று அழைக்க",
                "defined as",
                "is called",
                "is defined as"
            ]

            if any(
                indicator in chunk_text.lower()
                for indicator in definition_indicators
            ):
                adjusted_score += 0.08

        if adjusted_score > 0:

            scored_chunks.append({

                "chapter_number": chunk.get(
                    "chapter_number"
                ),

                "chapter_title": chunk.get(
                    "chapter_title"
                ),

                "page_number": chunk.get(
                    "page_number"
                ),

                "printed_page_number": chunk.get(
                    "printed_page_number"
                ),

                "chunk_index": chunk.get(
                    "chunk_index"
                ),

                "text": chunk_text,

                "score": round(
                    adjusted_score,
                    4
                )

            })

    # --------------------------------------------------
    # SORT RESULTS
    # --------------------------------------------------

    scored_chunks.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return scored_chunks[:top_k]