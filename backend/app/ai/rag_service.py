
from app.ai.textbook_retriever import retrieve_textbook_chunks
from app.ai.gemini_service import ask_gemini


def ask_textbook_question(
    question: str,
    class_id: int,
    subject: str,
    language: str = "Tamil",
    conversation_history: list = None
):
    medium = (
        language if language in ["Tamil", "English"]
        else "Tamil"
    )

    conversation_history = conversation_history or []

    # Combine recent context with the current question
    retrieval_question = question

    if conversation_history:
        previous_question = conversation_history[-1].get(
            "question", ""
        )

        if previous_question:
            retrieval_question = (
                f"{previous_question} {question}"
            )

    chunks = retrieve_textbook_chunks(
        question=retrieval_question,
        class_id=class_id,
        subject_name=subject,
        medium=medium,
        chapter_number=1,
        top_k=10
    )

    if not chunks:
        return (
            "மன்னிக்கவும். இந்தக் கேள்விக்குத் தேவையான "
            "பாடப்புத்தகத் தகவல் கிடைக்கவில்லை."
        )

    context_parts = []

    for chunk in chunks:
        printed_page = chunk.get("printed_page_number")

        if printed_page is not None:
            page_label = (
                f"Textbook printed page: {printed_page}"
            )
        else:
            page_label = f"PDF page: {chunk['page_number']}"

        context_parts.append(
            f"""
[{page_label}]
{chunk['text']}
"""
        )

    context = "\n\n".join(context_parts)

    # Prepare previous conversation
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

    prompt = f"""
You are EduGlow, an accurate AI tutor for
Tamil Nadu State Board students.

STUDENT DETAILS:
Class: {class_id}
Subject: {subject}
Preferred Language: {language}

PREVIOUS CONVERSATION:
{history_context}

CURRENT STUDENT QUESTION:
{question}

TEXTBOOK CONTEXT:
{context}

CONVERSATION RULES:

1. Understand the current question using the previous
   conversation when necessary.

2. If the student asks a follow-up such as
   "அதற்கு உதாரணம் சொல்லு",
   identify what "அதற்கு" refers to from the previous
   conversation.

3. Do not repeat the entire previous answer unnecessarily.

4. Answer the latest question directly.

5. Use previous conversation only to understand context.
   Use supplied textbook content for textbook-related facts.

STRICT TEXTBOOK RULES:

6. Do not invent textbook definitions, formulas,
   theorems or examples.

7. If the supplied context is insufficient,
   clearly say so.

8. Explain in simple language suitable for Class {class_id}.

9. Do not start with greetings such as
   "வணக்கம்", "Hello" or "Hi".

10. Do not add unnecessary introductions.

11. Mention page numbers only when explicitly available
    in the supplied context.

12. Never guess or invent page numbers.

13. Preserve mathematical symbols, formulas,
    English variable names and numerical values exactly.

14. Never replace Latin mathematical variables
    with Tamil letters.

15. Do not reconstruct unclear mathematical formulas.

16. Do not introduce information from another chapter.

EXAMPLE RULES:

17. Prefer examples explicitly available in the textbook.

18. Additional examples may be provided separately under:
    "கூடுதல் விளக்க உதாரணம் (AI உருவாக்கியது)".

19. Never present an AI-created example as a textbook example.

LANGUAGE RULES:

20. Answer completely in {language}.

21. Use clear, student-friendly language.

22. Keep mathematical notation readable.

OUTPUT:

- Answer the current question directly.
- Use previous conversation to understand follow-ups.
- Separate textbook examples from AI-created examples.
- Mention source page numbers only when available.

Now answer the current student question.
"""

    answer = ask_gemini(
        question=prompt,
        class_id=class_id,
        subject=subject,
        language=language
    )

    if not answer:
        return (
            "மன்னிக்கவும். இப்போது பதிலை உருவாக்க முடியவில்லை. "
            "சிறிது நேரம் கழித்து மீண்டும் முயற்சிக்கவும்."
        )

    return answer.strip()
