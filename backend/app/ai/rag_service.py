
from app.ai.textbook_retriever import retrieve_textbook_chunks
from app.ai.gemini_service import ask_gemini


SUPPORTED_LANGUAGES = ["Tamil", "English", "Tanglish"]


def ask_textbook_question(
    question: str,
    class_id: int,
    subject: str,
    language: str = "Tamil",
    conversation_history: list = None,
    chapter_number: int | None = None
):

    if not question or not question.strip():
        return "Please enter a valid question."

    if language not in SUPPORTED_LANGUAGES:
        language = "Tamil"

    conversation_history = conversation_history or []

    if chapter_number is not None and chapter_number < 1:
        return "Invalid chapter number."

    retrieval_question = question

    if conversation_history:
        previous_question = conversation_history[-1].get("question", "")

        if previous_question:
            retrieval_question = f"{previous_question} {question}"

    preferred_medium = (
        "Tamil" if language == "Tanglish" else language
    )

    chunks = retrieve_textbook_chunks(
        question=retrieval_question,
        class_id=class_id,
        subject_name=subject,
        medium=preferred_medium,
        chapter_number=chapter_number,
        top_k=10
    )

    context_medium = preferred_medium

    if not chunks:
        fallback_medium = (
            "English" if preferred_medium == "Tamil" else "Tamil"
        )

        chunks = retrieve_textbook_chunks(
            question=retrieval_question,
            class_id=class_id,
            subject_name=subject,
            medium=fallback_medium,
            chapter_number=chapter_number,
            top_k=10
        )

        if chunks:
            context_medium = fallback_medium

    if not chunks:
        messages = {
            "Tamil": "மன்னிக்கவும். இந்தக் கேள்விக்குத் தேவையான பாடப்புத்தகத் தகவல் கிடைக்கவில்லை.",
            "English": "Sorry, the required textbook information could not be found.",
            "Tanglish": "Sorry, indha question-ku thevaiyana textbook information kidaikkala."
        }
        return messages[language]

    context_parts = []

    for chunk in chunks:
        printed_page = chunk.get("printed_page_number")

        page_label = (
            f"Printed page: {printed_page}"
            if printed_page is not None
            else f"PDF page: {chunk.get('page_number', 'Unknown')}"
        )

        context_parts.append(
            f"""
Chapter: {chunk.get('chapter_number')} - {chunk.get('chapter_title', '')}
{page_label}

{chunk.get('text', '')}
"""
        )

    context = "\n\n".join(context_parts)

    history_context = "\n".join(
        f"Student: {item.get('question', '')}\n"
        f"EduGlow: {item.get('answer', '')}"
        for item in conversation_history[-5:]
    )

    chapter_instruction = (
        f"Use only Chapter {chapter_number} context."
        if chapter_number is not None
        else "Use the relevant retrieved textbook context."
    )

    language_instructions = {
        "Tamil": "Answer completely in simple natural Tamil.",
        "English": "Answer completely in clear simple English.",
        "Tanglish": (
            "Answer completely in natural Tanglish using Tamil "
            "words written in English letters. Do not use Tamil script."
        )
    }

    prompt = f"""
You are EduGlow, a Tamil Nadu State Board AI tutor.

STUDENT:
Class: {class_id}
Subject: {subject}
Answer language: {language}

LANGUAGE INSTRUCTION:
{language_instructions[language]}

{chapter_instruction}

PREVIOUS CONVERSATION:
{history_context}

CURRENT QUESTION:
{question}

TEXTBOOK CONTEXT LANGUAGE:
{context_medium}

TEXTBOOK CONTEXT:
{context}

RULES:
1. Answer the latest question directly.
2. Use textbook context for textbook facts.
3. Never invent textbook definitions, formulas or page numbers.
4. If context is insufficient, clearly say so.
5. Explain at Class {class_id} level.
6. Preserve formulas and mathematical symbols.
7. Label AI-created examples clearly.
8. Follow the requested answer language.
9. Do not repeat previous answers unnecessarily.

Give a clear student-friendly answer.
"""

    try:
        answer = ask_gemini(
            question=prompt,
            class_id=class_id,
            subject=subject,
            language=language
        )

        if answer and isinstance(answer, str):
            return answer.strip()

    except Exception:
        pass

    return {
        "Tamil": "மன்னிக்கவும். இப்போது AI பதிலை உருவாக்க முடியவில்லை.",
        "English": "Sorry, the AI could not generate an answer right now.",
        "Tanglish": "Sorry, ippo AI answer generate panna mudiyala."
    }[language]
