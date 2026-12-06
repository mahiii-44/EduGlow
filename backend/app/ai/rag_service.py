
from app.ai.textbook_retriever import retrieve_textbook_chunks
from app.ai.gemini_service import ask_gemini


def ask_textbook_question(
    question: str,
    class_id: int,
    subject: str,
    language: str = "Tamil",
    conversation_history: list = None,
    chapter_number: int | None = None
):
    # --------------------------------------------------
    # VALIDATE INPUT
    # --------------------------------------------------

    language = (
        language if language in ["Tamil", "English"]
        else "Tamil"
    )

    conversation_history = conversation_history or []

    if chapter_number is not None:
        if chapter_number < 1 or chapter_number > 8:
            if language == "English":
                return "Invalid chapter number. Please select a chapter from 1 to 8."

            return "தவறான பாடப்பிரிவு எண். 1 முதல் 8 வரை தேர்ந்தெடுக்கவும்."

    # --------------------------------------------------
    # BUILD RETRIEVAL QUESTION
    # --------------------------------------------------

    retrieval_question = question

    if conversation_history:

        previous_question = conversation_history[-1].get(
            "question", ""
        )

        if previous_question:
            retrieval_question = (
                f"{previous_question} {question}"
            )

    # --------------------------------------------------
    # FIRST SEARCH: SELECTED LANGUAGE MEDIUM
    # --------------------------------------------------

    chunks = retrieve_textbook_chunks(
        question=retrieval_question,
        class_id=class_id,
        subject_name=subject,
        medium=language,
        chapter_number=chapter_number,
        top_k=10
    )

    context_medium = language

    # --------------------------------------------------
    # FALLBACK: OTHER AVAILABLE MEDIUM
    # --------------------------------------------------

    if not chunks:

        fallback_medium = (
            "Tamil" if language == "English" else "English"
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

    # --------------------------------------------------
    # NO TEXTBOOK INFORMATION FOUND
    # --------------------------------------------------

    if not chunks:

        if language == "English":
            return (
                "Sorry, the required textbook information "
                "could not be found. Please try another "
                "question or select a different chapter."
            )

        return (
            "மன்னிக்கவும். இந்தக் கேள்விக்குத் தேவையான "
            "பாடப்புத்தகத் தகவல் கிடைக்கவில்லை. "
            "வேறு கேள்வியை முயற்சிக்கவும்."
        )

    # --------------------------------------------------
    # PREPARE TEXTBOOK CONTEXT
    # --------------------------------------------------

    context_parts = []

    for chunk in chunks:

        printed_page = chunk.get("printed_page_number")

        chapter_title = chunk.get(
            "chapter_title",
            ""
        )

        chunk_chapter = chunk.get(
            "chapter_number"
        )

        if printed_page is not None:
            page_label = (
                f"Textbook printed page: {printed_page}"
            )
        else:
            page_label = (
                f"PDF page: {chunk.get('page_number', 'Unknown')}"
            )

        chapter_label = ""

        if chunk_chapter is not None:
            chapter_label = (
                f"Chapter: {chunk_chapter} - {chapter_title}"
            )

        context_parts.append(
            f"""
[{chapter_label}]
[{page_label}]

{chunk.get('text', '')}
"""
        )

    context = "\n\n".join(context_parts)

    # --------------------------------------------------
    # PREPARE CONVERSATION HISTORY
    # --------------------------------------------------

    history_parts = []

    for item in conversation_history[-5:]:

        history_parts.append(
            f"""
Student: {item.get('question', '')}
EduGlow: {item.get('answer', '')}
"""
        )

    history_context = (
        "\n".join(history_parts)
        if history_parts
        else "No previous conversation."
    )

    # --------------------------------------------------
    # CHAPTER INFORMATION
    # --------------------------------------------------

    if chapter_number is not None:

        chapter_instruction = f"""
Selected Chapter: {chapter_number}

IMPORTANT:
Answer using only the supplied textbook context
from Chapter {chapter_number}.
Do not introduce concepts from other chapters.
"""

    else:

        chapter_instruction = """
No specific chapter has been selected.

Use only the relevant information present in the
retrieved textbook context.
"""

    # --------------------------------------------------
    # GEMINI PROMPT
    # --------------------------------------------------

    prompt = f"""
You are EduGlow, an accurate AI tutor for
Tamil Nadu State Board students.

STUDENT DETAILS:
Class: {class_id}
Subject: {subject}
Preferred Answer Language: {language}

TEXTBOOK CONTEXT LANGUAGE:
{context_medium}

{chapter_instruction}

IMPORTANT LANGUAGE INSTRUCTION:

The textbook context may be written in Tamil or English.

Regardless of the textbook context language, answer
completely in the student's preferred language: {language}.

If the preferred language is English, translate and
explain the textbook concepts in clear English.

If the preferred language is Tamil, explain in Tamil.

PREVIOUS CONVERSATION:
{history_context}

CURRENT STUDENT QUESTION:
{question}

TEXTBOOK CONTEXT:
{context}

CONVERSATION RULES:

1. Understand the current question using previous
   conversation when necessary.

2. Answer the latest question directly.

3. Do not repeat the entire previous answer unnecessarily.

4. Use previous conversation only to understand context.

STRICT TEXTBOOK RULES:

5. Use supplied textbook content for textbook-related facts.

6. Do not invent textbook definitions, formulas,
   theorems or examples.

7. If the supplied context is insufficient,
   clearly say so in {language}.

8. Explain in simple language suitable for Class {class_id}.

9. Do not start with greetings.

10. Mention page numbers only when explicitly available.

11. Never guess or invent page numbers.

12. Preserve mathematical symbols, formulas,
    variable names and numerical values.

13. Follow the selected chapter restriction when
    a chapter has been selected.

EXAMPLE RULES:

14. Prefer examples explicitly available in the textbook.

15. Additional examples may be provided separately
    and clearly labelled as AI-created.

LANGUAGE RULES:

16. Answer completely in {language}.

17. Never answer in Tamil when English is requested.

18. Translate textbook explanations into the requested
    language without changing their mathematical meaning.

OUTPUT:

Answer the current question directly.

Use clear headings and readable mathematical notation.

Mention source page numbers only when available.

Now answer the current student question.
"""

    # --------------------------------------------------
    # GENERATE ANSWER
    # --------------------------------------------------

    answer = ask_gemini(
        question=prompt,
        class_id=class_id,
        subject=subject,
        language=language
    )

    if not answer:

        if language == "English":
            return (
                "Sorry, I could not generate an answer right now. "
                "Please try again."
            )

        return (
            "மன்னிக்கவும். இப்போது பதிலை உருவாக்க முடியவில்லை. "
            "சிறிது நேரம் கழித்து மீண்டும் முயற்சிக்கவும்."
        )

    return answer.strip()