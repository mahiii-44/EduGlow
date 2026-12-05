
from app.ai.gemini_service import ask_gemini
from app.database.connection import db


NOTE_FORMATS = {
    "Simple Notes": """
Explain every topic in simple language.
Include definitions, explanations, formulas and textbook examples.
Cover the topics in the same order as the textbook.
""",

    "Detailed Notes": """
Prepare comprehensive, exam-oriented notes.
Explain every available concept, definition, formula,
property and example in detail.
Cover all topics in textbook order.
""",

    "Important Definitions": """
Extract important definitions from the textbook.
Give each definition clearly and accurately.
Do not invent definitions.
""",

    "2 Mark Answers": """
Prepare concise and accurate 2-mark answers
based strictly on the textbook context.
""",

    "5 Mark Answers": """
Prepare structured 5-mark answers with headings,
explanations and textbook examples where available.
""",

    "10 Mark Answers": """
Prepare detailed 10-mark answers with suitable headings,
definitions, explanations, formulas and examples
available in the textbook.
""",

    "Revision Notes": """
Prepare concise revision notes covering all important
concepts, definitions and formulas in the chapter.
"""
}


def generate_study_notes(
    class_id: int,
    subject: str,
    chapter: str,
    language: str = "Tamil",
    note_type: str = "Simple Notes",
    chapter_number: int = 1
):

    if note_type not in NOTE_FORMATS:
        return "Invalid note format selected."

    medium = (
        language if language in ["Tamil", "English"]
        else "Tamil"
    )

    # Fetch every indexed chunk belonging to this chapter
    collection = db["textbook_chunks"]

    query = {
        "class_id": class_id,
        "subject_name": subject,
        "medium": medium,
        "chapter_number": chapter_number,
        "status": "active"
    }

    chunks = list(
        collection.find(query).sort(
            [
                ("page_number", 1),
                ("chunk_index", 1)
            ]
        )
    )

    if not chunks:
        return (
            "இந்தப் பாடத்திற்கான பாடநூல் உள்ளடக்கம் "
            "தற்போது கிடைக்கவில்லை."
        )

    # Build complete chapter context in page order
    context_parts = []

    for chunk in chunks:
        context_parts.append(
            f"""
[TEXTBOOK PAGE: {chunk['page_number']}]
[CHUNK: {chunk['chunk_index']}]

{chunk['text']}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are EduGlow, an accurate educational assistant
for Tamil Nadu State Board students.

STUDENT DETAILS:
Class: {class_id}
Subject: {subject}
Chapter: {chapter}
Chapter Number: {chapter_number}
Output Language: {language}
Requested Format: {note_type}

TASK:
{NOTE_FORMATS[note_type]}

IMPORTANT TEXTBOOK RULES:

1. Use only the supplied textbook content.
2. Read all supplied chunks before preparing the notes.
3. Cover the available topics in their original textbook order.
4. Do not skip a topic that is clearly present in the context.
5. Never invent definitions, formulas, examples or theorems.
6. Preserve mathematical symbols and variable names.
7. Do not change mathematical expressions.
8. Do not introduce content from another chapter.
9. Do not use outside knowledge to fill missing information.
10. Use simple language appropriate for Class {class_id}.
11. Avoid duplicate explanations.
12. Do not create imaginary textbook sections.
13. Mention a page number only when the relevant content
    is explicitly present under that page label.
14. Never guess page numbers.
15. If a topic is unclear because of PDF extraction errors,
    mention that the textbook text is unclear instead of guessing.
16. Write naturally and correctly in {language}.
17. Do not add greetings or unnecessary introductions.

OUTPUT STRUCTURE:

# Class {class_id} - {subject}
## Chapter {chapter_number}: {chapter}

Organize the notes using textbook topic headings.

For each available topic include:
- Topic heading
- Definition, if available
- Simple explanation
- Formula, if available
- Textbook example, if available
- Actual textbook page number, if identifiable

COVERAGE REQUIREMENT:

The supplied context contains {len(chunks)} chunks
from this chapter.

Use the available content across the entire supplied chapter.
Do not focus only on the last or most repeated topics.

If a topic is not available in the supplied context,
do not invent it.

TEXTBOOK CONTEXT:

{context}

Generate the requested notes now.
"""

    answer = ask_gemini(
        question=prompt,
        class_id=class_id,
        subject=subject,
        language=language
    )

    if not answer or answer.startswith("Sorry"):
        return (
            "Notes உருவாக்க முடியவில்லை. "
            "சிறிது நேரம் கழித்து மீண்டும் முயற்சிக்கவும்."
        )

    return answer.strip()
